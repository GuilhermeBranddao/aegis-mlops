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

## Use MLflow
O MLflow não será usado apenas para guardar o modelo; ele será o seu cartório estatístico. Ele vai registrar o Critério de Informação Bayesiano (BIC) para nos dizer matematicamente se a divisão em 2 ou 3 regimes faz sentido.



## SOLID
S - Single Responsibility Principle
O - Open-Closed Principle
L - Liskov Substitution Principle
I - Interface Segregation Principle
D - Dependency Inversion
