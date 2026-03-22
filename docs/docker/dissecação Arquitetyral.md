# A Dissecação Arquitetural
Um recrutador internacional fará perguntas sobre os componentes deste arquivo. Eis a defesa técnica:

**Backend Store (PostgreSQL):** O banco de dados relacional armazena estritamente metadados estruturados (nome do experimento, métricas como BIC, hiperparâmetros e links). É leve, rápido e permite que múltiplos contêineres consultem o histórico do modelo simultaneamente.

**Artifact Store (Volume Local):** Modelos serializados (Pickle) e arquivos JSON pesados não devem ser jogados dentro de bancos relacionais. No compose acima, mapeamos um volume Docker (aegis_mlflow_artifacts) para guardar os binários. Na evolução real para nuvem AWS ou GCP, a variável MLFLOW_DEFAULT_ARTIFACT_ROOT seria apenas trocada para um bucket s3://aegis-models, sem alterar a arquitetura do MLflow.

**Controle de Estado (Healthcheck):** O contêiner do MLflow utiliza a cláusula depends_on vinculada a um healthcheck do Postgres. Isso evita o erro clássico de inicialização onde a API do MLflow tenta se conectar antes do banco de dados estar pronto para receber requisições.