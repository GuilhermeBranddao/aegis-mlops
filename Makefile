# Variáveis de ambiente
PYTHON_CMD := python3
DOCKER_COMPOSE := docker compose -f infra/docker-compose.yml

.PHONY: help up down train logs clean

help: ## Mostra os comandos disponíveis
	@echo "Project Aegis - Comandos MLOps"
	@echo "--------------------------------"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

up: ## Sobe a infraestrutura do MLflow e PostgreSQL em background
	@echo "Subindo infraestrutura do MLflow..."
	$(DOCKER_COMPOSE) up -d

down: ## Derruba a infraestrutura e remove os contêineres
	@echo "Derrubando infraestrutura..."
	$(DOCKER_COMPOSE) down

logs: ## Acompanha os logs do MLflow em tempo real
	$(DOCKER_COMPOSE) logs -f mlflow

train: ## Executa o pipeline de treinamento de regimes de mercado
	@echo "Iniciando pipeline de treinamento contínuo..."
	$(PYTHON_CMD) -m app.pipelines.train_regimes

clean: ## Limpa caches do Python e artefatos temporários
	@echo "Limpando arquivos temporários..."
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

test: ## Roda a suíte de testes unitários com pytest
	@echo "Rodando testes de unidade..."
	$(PYTHON_CMD) -m pytest tests/ -v -s

serve-python: ## Sobe o servidor gRPC de inferência do modelo
	@echo "Iniciando servidor gRPC em Python..."
	$(PYTHON_CMD) -m app.api.grpc_server

serve-go: ## Sobe o API Gateway em Golang
	@echo "Iniciando API Gateway (Golang)..."
	cd gateway && go run main.go