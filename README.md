# 🛡️ Project Aegis: Macro-Aware Risk Gateway

O **Project Aegis** é uma infraestrutura de MLOps de nível de produção projetada para **Detecção Dinâmica de Regime de Mercado**. O sistema utiliza Modelos Não-Supervisionados (Gaussian Mixture Models) para monitorar o *concept drift* na volatilidade de ativos financeiros e inferir o estado latente do mercado.

A arquitetura é dividida em microsserviços para garantir alta performance e escalabilidade:
1. **Engine de Inferência (Python):** Treinamento contínuo, tracking via **MLflow** e inferência matemática.
2. **API Gateway (Golang):** Roteamento de alta concorrência e orquestração *stateless*.
3. **Comunicação Interna:** Contratos estritos de dados via **gRPC / Protocol Buffers**.

---

## 🚀 1. Operação Diária (Quick Start)

Se o ambiente já estiver configurado, utilize o `Makefile` para orquestrar os serviços.

### Subir a Infraestrutura (MLflow + PostgreSQL)
```bash
make up
```

### Executar o Treinamento Contínuo
O pipeline de treinamento extrai os dados, realiza a engenharia de features (retornos logarítmicos) e registra o modelo GMM diretamente no Tracking Server local.
```bash
# 1. Ative o ambiente virtual
source .venv/bin/activate

# 2. Inicie o treinamento
make train
```

### Acompanhar Experimentos
Com a infraestrutura ativa, acesse o painel corporativo do MLflow no navegador:
* **URL:** `http://localhost:5000`

---

## 🛠️ 2. Configuração do Ambiente de Desenvolvimento

Para desenvolvedores que desejam contribuir ou compilar os contratos gRPC, siga os passos abaixo no ambiente **Ubuntu/WSL**.

### 2.1. Dependências de Sistema (Linux)
Atualize os pacotes e instale o compilador do Protocol Buffers:
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y protobuf-compiler

# Verifique a instalação
protoc --version
```

### 2.2. Configuração do Golang
Instale a linguagem Go e configure o `GOPATH`:
```bash
sudo apt install -y golang
go version

# Adicione ao seu ~/.bashrc
export GOPATH=$HOME/go
export PATH=$PATH:$GOPATH/bin
source ~/.bashrc
```

### 2.3. Compilação do Contrato gRPC (Protobuf)
O contrato de dados central do sistema está em `proto/risk_service.proto`.

**A. Gerar os binários para o Golang:**
Instale os plugins do Go para o `protoc`:
```bash
go install google.golang.org/protobuf/cmd/protoc-gen-go@latest
go install google.golang.org/grpc/cmd/protoc-gen-go-grpc@latest
```
Execute a compilação:
```bash
protoc --go_out=. --go-grpc_out=. proto/risk_service.proto
```

**B. Gerar os binários para o Python:**
Instale as dependências no seu ambiente virtual e compile:

```bash
pip install grpcio grpcio-tools
python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. proto/risk_service.proto
```


# Rodar servidor python 

```bash
make serve-python
```

# Inicializa o Módulo Golang
```bash
mkdir -p gateway
cd gateway
go mod init aegis/gateway

# Ajuste o go.mod para enxergar a pasta raiz onde estão os binários do Protobuf
go mod edit -replace aegis/gateway/internal/pb=../aegis/gateway/internal/pb
```

# Instale as dependencias do roteamento
```bash
go get -u github.com/gin-gonic/gin
go get -u google.golang.org/grpc
go get -u google.golang.org/protobuf/proto
```