docker compose -f docker-compose.base.yml -f docker-compose.dinamico.yml --profile autoscale up -d --no-deps autoscaler
@ping -n 16 127.0.0.1 >nul
docker logs calango-autoscaler-1
