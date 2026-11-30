docker logs --since 2026-11-30T13:29:00Z calango-autoscaler-1 2>&1 | findstr "ESCALANDO PARANDO REMOVIDO"
docker logs --tail 3 calango-autoscaler-1
docker ps --filter label=com.docker.compose.service=airflow-worker --format "table {{.Names}}\t{{.ID}}\t{{.Status}}"
