# Regras de desenvolvimento


## Regra 01: Validação de dados
Use pydantic para validar dados, desenvolva Data Contract (Contrato de Dados)

```python
from pydantic import BaseModel, field_validator

```

**Imunidade ao Lixo Estatístico:** O decorador `@field_validator` do Pydantic verifica a física do preço intraday (mínima do dia `low` vs máxima `high`). Se o dado estiver corrompido, ele é dropado antes de entrar no seu modelo oculto de Markov, preservando o treinamento contínuo.

## Regra 02: Use Logs
**Logs em vez de Prints:** O rastreamento de execução usa a biblioteca `logging`, permitindo que erros de ingestão sejam lidos por ferramentas de infraestrutura (como Grafana ou ELK stack), diferentemente de `print()` que some no terminal.

```python
import logging

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
```

## Regra 03: Use MLflow
O MLflow não será usado apenas para guardar o modelo; ele será o seu cartório estatístico. Ele vai registrar o Critério de Informação Bayesiano (BIC) para nos dizer matematicamente se a divisão em 2 ou 3 regimes faz sentido.

## Regra 04: Use Docker
O Docker 

## Regra 05: Use linux
O WSL (Windows Subsystem for Linux) serve, Ele roda um kernel real do Ubuntu nativamente dentro do Windows 11.

No mercado internacional de AI Infrastructure, MLOps e Backend (Go/Docker), o Windows puro não existe. Os servidores da AWS, os contêineres do Kubernetes e os pipelines de CI/CD rodam em Linux. Tentar rodar scripts de automação, Makefiles ou orquestrar contêineres nativamente no prompt de comando do Windows (CMD ou PowerShell) é uma fonte inesgotável de erros de compatibilidade e perda de tempo.

## Regra 06: Use pipelines de CI/CD

## Regra 07: Use Makefile
Um `Makefile` é um utilitário do universo Unix/Linux. O mercado internacional odeia documentações que dizem "abra o terminal, digite este comando gigante de 80 caracteres, depois este outro...".

Um `Makefile` encapsula a complexidade da infraestrutura. Ele transforma um processo propenso a falhas humanas em comandos executáveis de uma ou duas palavras.

## Regra 08: 

## SOLID
S - Single Responsibility Principle
O - Open-Closed Principle
L - Liskov Substitution Principle
I - Interface Segregation Principle
D - Dependency Inversion
