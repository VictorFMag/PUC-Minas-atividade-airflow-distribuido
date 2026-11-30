# As DAGs vão dentro da imagem: todo worker, inclusive os criados sob demanda,
# nasce com a mesma versão do código e sem depender de pastas do host.
FROM apache/airflow:2.10.5-python3.11
COPY --chown=airflow:root dags/ /opt/airflow/dags/
