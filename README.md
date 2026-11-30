# Atividade 02: Airflow Distribuído

Airflow: http://localhost:8080 (`airflow` / `airflow`, só para laboratório). Flower: http://localhost:5555.

Rode os comandos no Git Bash, dentro desta pasta:

```bash
FIXO="docker compose -f docker-compose.base.yml -f docker-compose.fixo.yml"
DIN="docker compose -f docker-compose.base.yml -f docker-compose.dinamico.yml --profile autoscale"

# 1. Três workers fixos
$FIXO up -d --build
$FIXO exec airflow-scheduler airflow dags reserialize   # registra a DAG no banco
$FIXO exec airflow-scheduler airflow dags unpause fakestore_pipeline

# 2. Parar e destruir os workers
$FIXO stop airflow-worker-1 airflow-worker-2 airflow-worker-3
$FIXO rm -f airflow-worker-1 airflow-worker-2 airflow-worker-3

# 3. Cinco workers e depois dois (com o autoscaler desligado)
$DIN up -d --no-recreate --scale airflow-worker=5 airflow-worker
$DIN up -d --no-recreate --scale airflow-worker=2 airflow-worker

# 4. Escala automática e pico
$DIN build autoscaler
$DIN up -d --no-deps autoscaler
bash scripts/pico.sh meu_pico 5 20     # use um prefixo novo a cada disparo
$DIN logs -f autoscaler

# Encerrar (acrescente -v para apagar também os bancos e os logs)
$DIN down
```

Depois de alterar a DAG, refaça a imagem e recrie os containers.
`scripts/print_terminal.ps1` captura uma etapa de `scripts/etapas` em uma janela real do terminal.
As etapas 12 e 14 usam horários fixos (`--since`) da rodada registrada no relatório.
`scripts/prints.py` e `scripts/relatorio.py` exigem `pip install playwright` e o Google Chrome.
