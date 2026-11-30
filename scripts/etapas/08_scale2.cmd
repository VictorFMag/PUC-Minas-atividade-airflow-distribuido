docker compose -f docker-compose.base.yml -f docker-compose.dinamico.yml up -d --no-recreate --scale airflow-worker=2 airflow-worker
@ping -n 31 127.0.0.1 >nul
docker compose -f docker-compose.base.yml -f docker-compose.dinamico.yml ps --format "table {{.Name}}\t{{.Service}}\t{{.Status}}"
docker compose -f docker-compose.base.yml -f docker-compose.dinamico.yml exec -T airflow-scheduler celery -A airflow.providers.celery.executors.celery_executor.app inspect ping
docker inspect -f "{{.Name}} {{.State.StartedAt}}" calango-postgres-1 calango-marketplace-db-1 calango-redis-1 calango-airflow-scheduler-1 calango-airflow-webserver-1 calango-flower-1
