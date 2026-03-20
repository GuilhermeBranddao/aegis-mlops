
# Subir container docker
```bash
docker compose -f infra/docker-compose.yml up -d
```

<!-- 
docker compose down -v   # Encerra os containers e remove também os volumes associados
docker compose build --no-cache   # Reconstrói as imagens do projeto ignorando o cache existente
docker compose up -d   # Sobe os containers em segundo plano (modo detached)
-->