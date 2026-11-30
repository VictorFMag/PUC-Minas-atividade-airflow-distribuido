"""Captura paralela da FakeStore API para o PostgreSQL do marketplace."""
from __future__ import annotations

import logging
import socket
import time
from datetime import timedelta

import pendulum
import requests
from airflow.decorators import dag, task
from airflow.models.param import Param
from airflow.operators.python import get_current_context
from airflow.providers.postgres.hooks.postgres import PostgresHook

API = "https://fakestoreapi.com"
CONN_ID = "marketplace_db"
log = logging.getLogger(__name__)


def buscar(recurso: str) -> list[dict]:
    segundos = get_current_context()["params"]["simular_segundos"]
    log.info("Worker %s capturando %s (simulando %ss)", socket.gethostname(), recurso, segundos)
    resposta = requests.get(f"{API}/{recurso}", timeout=30)
    resposta.raise_for_status()
    dados = resposta.json()
    if not dados:
        raise ValueError(f"A API não devolveu registros de {recurso}")
    time.sleep(segundos)
    # Ordem fixa de gravação: evita deadlock entre execuções simultâneas.
    return sorted(dados, key=lambda item: item["id"])


def upsert(cursor, tabela: str, colunas: list[str], linhas: list[tuple]) -> None:
    campos = ", ".join(colunas)
    marcadores = ", ".join(["%s"] * len(colunas))
    updates = ", ".join(f"{c} = EXCLUDED.{c}" for c in colunas if c != "id")
    cursor.executemany(
        f"INSERT INTO {tabela} ({campos}) VALUES ({marcadores}) "
        f"ON CONFLICT (id) DO UPDATE SET {updates}, captured_at = now()",
        linhas,
    )


def gravar(tabela: str, colunas: list[str], linhas: list[tuple]) -> dict:
    with PostgresHook(CONN_ID).get_conn() as conn, conn.cursor() as cursor:
        upsert(cursor, tabela, colunas, linhas)
    return {"registros": len(linhas), "worker": socket.gethostname()}


@dag(
    dag_id="fakestore_pipeline",
    schedule="0 6 * * *",
    start_date=pendulum.datetime(2026, 1, 1, tz="America/Sao_Paulo"),
    catchup=False,
    max_active_runs=10,
    max_active_tasks=30,
    default_args={"retries": 2, "retry_delay": timedelta(seconds=10)},
    params={"simular_segundos": Param(0, type="integer", minimum=0, maximum=300)},
    tags=["calango", "fakestore", "celery"],
)
def fakestore_pipeline():
    @task
    def capturar_users() -> dict:
        # A senha devolvida pela API é descartada de propósito.
        linhas = [
            (u["id"], u["username"], u["email"], u["name"]["firstname"],
             u["name"]["lastname"], u["phone"], u["address"]["city"],
             u["address"]["street"], u["address"]["number"], u["address"]["zipcode"])
            for u in buscar("users")
        ]
        return gravar("users", ["id", "username", "email", "firstname", "lastname",
                                "phone", "city", "street", "number", "zipcode"], linhas)

    @task
    def capturar_products() -> dict:
        linhas = [
            (p["id"], p["title"], p["price"], p["category"], p["description"],
             p["image"], p["rating"]["rate"], p["rating"]["count"])
            for p in buscar("products")
        ]
        return gravar("products", ["id", "title", "price", "category", "description",
                                   "image", "rating_rate", "rating_count"], linhas)

    @task
    def capturar_carts() -> dict:
        carts = buscar("carts")
        with PostgresHook(CONN_ID).get_conn() as conn, conn.cursor() as cursor:
            upsert(cursor, "carts", ["id", "user_id", "cart_date"],
                   [(c["id"], c["userId"], c["date"]) for c in carts])
            cursor.execute("DELETE FROM cart_items WHERE cart_id = ANY(%s)",
                           ([c["id"] for c in carts],))
            cursor.executemany(
                "INSERT INTO cart_items (cart_id, product_id, quantity) VALUES (%s, %s, %s) "
                "ON CONFLICT (cart_id, product_id) "
                "DO UPDATE SET quantity = cart_items.quantity + EXCLUDED.quantity",
                [(c["id"], i["productId"], i["quantity"]) for c in carts for i in c["products"]],
            )
        return {"registros": len(carts), "worker": socket.gethostname()}

    @task
    def consolidar(users: dict, products: dict, carts: dict) -> dict:
        """Recebe só contagens via XCom; os dados completos são lidos do banco."""
        run_id = get_current_context()["run_id"]
        with PostgresHook(CONN_ID).get_conn() as conn, conn.cursor() as cursor:
            cursor.execute(
                "SELECT COUNT(*) FILTER (WHERE p.id IS NULL OR u.id IS NULL), "
                "COALESCE(SUM(i.quantity * p.price), 0) FROM cart_items i "
                "JOIN carts c ON c.id = i.cart_id "
                "LEFT JOIN products p ON p.id = i.product_id "
                "LEFT JOIN users u ON u.id = c.user_id"
            )
            orfaos, total = cursor.fetchone()
            cursor.execute(
                "INSERT INTO pipeline_runs (run_id, users_count, products_count, "
                "carts_count, orphan_items, total_sales) VALUES (%s,%s,%s,%s,%s,%s) "
                "ON CONFLICT (run_id) DO UPDATE SET users_count=EXCLUDED.users_count, "
                "products_count=EXCLUDED.products_count, carts_count=EXCLUDED.carts_count, "
                "orphan_items=EXCLUDED.orphan_items, total_sales=EXCLUDED.total_sales, "
                "finished_at=now()",
                (run_id, users["registros"], products["registros"],
                 carts["registros"], orfaos, total),
            )
        return {"itens_orfaos": orfaos, "total_vendas": float(total)}

    consolidar(capturar_users(), capturar_products(), capturar_carts())


fakestore_pipeline()
