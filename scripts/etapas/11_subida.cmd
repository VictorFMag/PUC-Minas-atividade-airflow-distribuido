docker logs --tail 12 calango-autoscaler-1
docker ps --filter label=com.docker.compose.service=airflow-worker --format "table {{.Names}}\t{{.ID}}\t{{.Status}}"
