
docker compose -f infra/docker-compose.yml up -d
docker compose down -v
docker compose build --no-cache
docker compose up -d
docker compose