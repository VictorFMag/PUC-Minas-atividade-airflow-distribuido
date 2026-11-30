docker compose -f docker-compose.base.yml -f docker-compose.fixo.yml up -d --wait airflow-webserver airflow-scheduler flower
docker compose -f docker-compose.base.yml -f docker-compose.fixo.yml ps --format "table {{.Name}}\t{{.Service}}\t{{.Status}}"
