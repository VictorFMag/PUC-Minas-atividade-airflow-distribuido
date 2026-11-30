FROM docker:29-cli AS cli

FROM python:3.12-slim
COPY --from=cli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=cli /usr/local/libexec/docker/cli-plugins/docker-compose /usr/local/libexec/docker/cli-plugins/docker-compose
RUN apt-get update && apt-get install -y --no-install-recommends tzdata \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir "celery[redis]==5.4.0" docker==7.1.0 packaging kombu==5.4.2 redis==5.2.1
COPY autoscaler.py /app/autoscaler.py
CMD ["python", "-u", "/app/autoscaler.py"]
