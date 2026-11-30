docker exec -i calango-postgres-1 psql -U airflow -v filtro=entrega_fixo%% < scripts\tasks.sql
docker exec calango-marketplace-db-1 psql -U calango marketplace -c "select (select count(*) from users) users, (select count(*) from products) products, (select count(*) from carts) carts, (select count(*) from cart_items) cart_items"
docker exec calango-marketplace-db-1 psql -U calango marketplace -c "select * from pipeline_runs where run_id like 'entrega_fixo%%'"
