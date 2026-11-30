-- Rodar no banco do Airflow: onde, quando e com que resultado cada task executou.
SELECT run_id, task_id, state, try_number AS tentativa, hostname AS worker,
       to_char(start_date AT TIME ZONE 'America/Sao_Paulo', 'HH24:MI:SS') AS inicio,
       to_char(end_date AT TIME ZONE 'America/Sao_Paulo', 'HH24:MI:SS') AS fim,
       round(extract(epoch FROM start_date - queued_dttm)::numeric, 1) AS fila_s
FROM task_instance
WHERE dag_id = 'fakestore_pipeline' AND run_id LIKE :'filtro'
ORDER BY run_id, start_date;
