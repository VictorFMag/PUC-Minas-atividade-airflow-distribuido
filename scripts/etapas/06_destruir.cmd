docker compose -f docker-compose.base.yml -f docker-compose.fixo.yml stop airflow-worker-1 airflow-worker-2 airflow-worker-3
docker compose -f docker-compose.base.yml -f docker-compose.fixo.yml rm -f airflow-worker-1 airflow-worker-2 airflow-worker-3
docker compose -f docker-compose.base.yml -f docker-compose.fixo.yml ps -a --format "table {{.Name}}\t{{.Service}}\t{{.Status}}"
