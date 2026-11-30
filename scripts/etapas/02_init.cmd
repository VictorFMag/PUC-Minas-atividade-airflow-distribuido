docker compose -f docker-compose.base.yml -f docker-compose.fixo.yml up -d airflow-init
docker compose -f docker-compose.base.yml -f docker-compose.fixo.yml wait airflow-init
docker compose -f docker-compose.base.yml -f docker-compose.fixo.yml logs --tail 5 airflow-init
docker compose -f docker-compose.base.yml -f docker-compose.fixo.yml ps -a airflow-init --format "table {{.Name}}\t{{.Status}}"
