docker compose -f docker-compose.base.yml -f docker-compose.fixo.yml up -d airflow-worker-1 airflow-worker-2 airflow-worker-3
@ping -n 31 127.0.0.1 >nul
docker compose -f docker-compose.base.yml -f docker-compose.fixo.yml ps --format "table {{.Name}}\t{{.Service}}\t{{.Status}}"
docker compose -f docker-compose.base.yml -f docker-compose.fixo.yml exec -T airflow-scheduler celery -A airflow.providers.celery.executors.celery_executor.app inspect ping
