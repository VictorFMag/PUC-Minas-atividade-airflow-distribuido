#!/usr/bin/env bash
# Dispara N execuções simultâneas. uso: pico.sh <prefixo> [execucoes=5] [segundos=20]
set -euo pipefail
PREFIXO=$1; N=${2:-5}; SEG=${3:-20}
docker exec -i calango-airflow-scheduler-1 python - "$PREFIXO" "$N" "$SEG" <<'PY'
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from airflow.api.common.trigger_dag import trigger_dag
from airflow.utils import timezone

prefixo, n, seg = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
agora = timezone.utcnow()


def disparar(i):
    # A execution_date precisa ser única por execução: difere em 1 ms.
    trigger_dag("fakestore_pipeline", run_id=f"{prefixo}_{i}",
                conf={"simular_segundos": seg},
                execution_date=agora + timedelta(milliseconds=i),
                replace_microseconds=False)
    return f"{prefixo}_{i}"


with ThreadPoolExecutor(n) as pool:
    print("disparadas:", *pool.map(disparar, range(1, n + 1)))
PY
