"""Autoscaler horizontal dos workers Celery.

demanda   = mensagens na fila (Redis) + tasks ativas + tasks reservadas
desejado  = teto(demanda / concorrência), limitado a [MIN, MAX]

Sobe imediatamente. Desce um worker por vez, após o cooldown, e somente depois
de drená-lo: cancel_consumer -> espera esvaziar -> SIGTERM (warm shutdown).
"""
from __future__ import annotations

import logging
import math
import os
import subprocess
import time

import docker
import redis
from celery import Celery

BROKER = os.environ["BROKER_URL"]
MIN = int(os.environ["MIN_WORKERS"])
MAX = int(os.environ["MAX_WORKERS"])
CONCURRENCY = int(os.environ["WORKER_CONCURRENCY"])
POLL = int(os.environ["POLL_SECONDS"])
COOLDOWN = int(os.environ["COOLDOWN_SECONDS"])
QUEUE = "default"
SERVICE = "airflow-worker"
PROJECT = "calango"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger("autoscaler")
broker = redis.Redis.from_url(BROKER)
celery = Celery(broker=BROKER)
engine = docker.from_env(timeout=330)


def desired_workers(demand: int) -> int:
    return max(MIN, min(MAX, math.ceil(demand / CONCURRENCY)))


def worker_name(container) -> str:
    return f"celery@{container.id[:12]}"


def containers(all_states: bool = False) -> list:
    return engine.containers.list(all=all_states, filters={"label": [
        f"com.docker.compose.project={PROJECT}",
        f"com.docker.compose.service={SERVICE}",
        "com.docker.compose.oneoff=False",
    ]})


def worker_load() -> dict[str, int]:
    """Tasks ativas + reservadas, só dos workers que responderam às duas consultas."""
    inspect = celery.control.inspect(timeout=2)
    active, reserved = inspect.active() or {}, inspect.reserved() or {}
    return {
        name: len({t["id"] for t in active[name] + reserved[name]})
        for name in active.keys() & reserved.keys()
    }


def scale_up(total: int) -> None:
    subprocess.run(
        ["docker", "compose", "-p", PROJECT,
         "-f", "/project/docker-compose.base.yml",
         "-f", "/project/docker-compose.dinamico.yml",
         "up", "-d", "--no-deps", "--no-recreate", "--no-build",
         "--scale", f"{SERVICE}={total}", SERVICE],
        check=True, capture_output=True, text=True,
    )


class Autoscaler:
    def __init__(self) -> None:
        self.draining: str | None = None  # id do container em drenagem
        self.empty_checks = 0
        self.low_since: float | None = None

    def drain_step(self, running: dict, load: dict[str, int]) -> None:
        container = running.get(self.draining)
        if container is None:
            self.draining = None
            return
        name = worker_name(container)
        # Reenviado a cada ciclo: cobre perda da mensagem ou reinício do worker.
        celery.control.cancel_consumer(QUEUE, destination=[name])
        # Sem resposta não significa vazio: só conta zero explícito.
        self.empty_checks = self.empty_checks + 1 if load.get(name) == 0 else 0
        if self.empty_checks < 2:
            log.info("DRENANDO %s tasks_restantes=%s", container.name, load.get(name, "?"))
            return
        log.info("PARANDO %s (vazio; SIGTERM / warm shutdown)", container.name)
        container.stop(timeout=300)
        container.remove()
        log.info("REMOVIDO %s", container.name)
        self.draining = None
        self.low_since = time.monotonic()  # novo cooldown antes da próxima redução

    def step(self) -> None:
        # Containers parados ocupam lugar na contagem do Compose: remove antes.
        for container in containers(all_states=True):
            if container.status in ("exited", "dead"):
                container.remove()
        running = {c.id: c for c in containers()}
        total = len(running)
        load = worker_load()
        queued = broker.llen(QUEUE)
        busy = sum(load.values())
        demand = queued + busy
        desired = desired_workers(demand)
        log.info("fila=%d ocupadas=%d demanda=%d workers=%d desejado=%d%s",
                 queued, busy, demand, total, desired,
                 " (1 drenando)" if self.draining else "")

        serving = total - (1 if self.draining in running else 0)
        if desired > serving:
            self.low_since = None
            # O worker em drenagem também conta para o teto de containers.
            target = min(MAX, total + desired - serving)
            if target > total:
                log.info("ESCALANDO PARA CIMA %d -> %d", total, target)
                scale_up(target)
                return
        if self.draining:
            self.drain_step(running, load)
            return
        if desired >= serving:
            self.low_since = None
            return

        # Só reduz com visão completa: todos os workers precisam ter respondido.
        if any(worker_name(c) not in load for c in running.values()):
            log.info("Há worker sem resposta; redução adiada")
            self.low_since = None
            return
        now = time.monotonic()
        if self.low_since is None:
            self.low_since = now
        if now - self.low_since >= COOLDOWN:
            victim = min(running.values(), key=lambda c: load[worker_name(c)])
            self.draining, self.empty_checks = victim.id, 0
            log.info("ESCALANDO PARA BAIXO %d -> %d (alvo: %s)", total, total - 1, victim.name)
            # A contagem de vazio começa no próximo ciclo, após o cancel_consumer.
            celery.control.cancel_consumer(QUEUE, destination=[worker_name(victim)])


def main() -> None:
    log.info("Autoscaler iniciado: min=%d max=%d concorrencia=%d poll=%ds cooldown=%ds",
             MIN, MAX, CONCURRENCY, POLL, COOLDOWN)
    scaler = Autoscaler()
    while True:
        try:
            scaler.step()
        except subprocess.CalledProcessError as error:
            log.error("Falha no docker compose: %s", error.stderr)
        except Exception:
            log.exception("Falha no ciclo; nova tentativa em %ds", POLL)
        time.sleep(POLL)


if __name__ == "__main__":
    main()
