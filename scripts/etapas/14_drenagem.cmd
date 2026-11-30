docker logs --since 2026-11-30T13:35:36Z calango-autoscaler-1 2>&1 | findstr "ESCALANDO DRENANDO PARANDO REMOVIDO"
docker exec -i calango-postgres-1 psql -U airflow -v filtro=entrega_drenagem%% < scripts\tasks.sql
