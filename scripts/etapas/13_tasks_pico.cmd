docker exec -i calango-postgres-1 psql -U airflow -v filtro=entrega_pico%% < scripts\tasks.sql
