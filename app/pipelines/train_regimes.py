import numpy as np
import pandas as pd
import mlflow
import mlflow.sklearn
from sklearn.mixture import GaussianMixture
import json
import os
import logging
from datetime import datetime 

# Simulando a importação das suas classes estruturadas anteriormente
from app.domain.market_schemas import MarketDataSeries, MarketDataSource
from app.infrastructure.yfinance_client import YFinanceAdapter

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class RegimeTrainingPipeline:
    """
    Pipeline de Treinamento de Regimes de Mercado.
    Gerencia extração blindada, engenharia de features (retornos logarítmicos)
    e rastreamento estrito de experimentos via MLflow.
    """
    def __init__(self, data_source:MarketDataSource, ticker: str, start_date: str, end_date: str):
        self.data_source = data_source
        self.ticker = ticker
        self.start_date = start_date
        self.end_date = end_date
        self.experiment_name = "Project_Aegis_Market_Regimes"

    def _prepare_features(self, df: pd.DataFrame) -> np.ndarray:
        """
        Gera retornos logarítmicos. Modelos ocultos exigem dados estacionários.
        Gera a matriz de features estacionárias (Retornos Logarítmicos e Proxy de Volatilidade).
        """
        logger.info("Calculando retornos logarítmicos e volatilidade...")
        
        # Log Returns: ln(P_t / P_{t-1})
        df['log_return'] = np.log(df['close'] / df['close'].shift(1))

        # Volatilidade normalizada pela abertura do dia
        df['volatility_proxy'] = (df['high'] - df['low']) / df['open']
        
        df.dropna(inplace=True)
        # Retorna uma matriz 2D exigida pelo Scikit-Learn
        return df[['log_return', 'volatility_proxy']].values

    def _save_regime_parameters(self, model: GaussianMixture, path: str = "regime_params.json") -> str:
        """
        Extrai e salva a matriz de médias, covariâncias e pesos latentes.
        Isso é crucial para o sistema Go saber o que cada regime significa fisicamente.
        """
        params = {
            "weights": model.weights_.tolist(),
            "means": model.means_.tolist(),
            "covariances": model.covariances_.tolist(),
            "converged": model.converged_,
            "n_iterations": model.n_iter_
        }

        with open(path, "w") as f:
            json.dump(params, f, indent=4)
        return path

    def run(self, n_regimes: int = 2):
        logger.info(f"Iniciando pipeline para o ativo {self.ticker} ({n_regimes} regimes).")

        # 1. Ingestão Blindada e Validação Estrita (O Contrato Pydantic entra em ação aqui)
        market_series = self.data_source.fetch_data(self.ticker, self.start_date, self.end_date)
        df_raw = market_series.to_dataframe()
        
        # 2. Engenharia de Features
        X = self._prepare_features(df_raw)

        # Aponta o cliente MLflow para o servidor Dockerizado
        tracking_uri = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
        mlflow.set_tracking_uri(tracking_uri)
        logger.info(f"Conectado ao Tracking Server remoto: {tracking_uri}")

        # 3. Configuração do MLflow
        mlflow.set_experiment(self.experiment_name)
        
        with mlflow.start_run(run_name=f"GMM_{self.ticker}_{n_regimes}_states"):
            logger.info("Iniciando rastreamento no MLflow...")

            # Rastreamento de Hiperparâmetros
            mlflow.log_params({
                "ticker": self.ticker,
                "start_date": self.start_date,
                "end_date": self.end_date,
                "n_regimes": n_regimes,
                "observations": len(X),
                "model_type": "GaussianMixture"
            })

            # 4. Treinamento do Modelo GMM (Não-Supervisionado)
            gmm = GaussianMixture(
                n_components=n_regimes, 
                covariance_type="full", 
                random_state=42, 
                max_iter=200
            )
            gmm.fit(X)

            if not gmm.converged_:
                logger.warning("ALERTA: O modelo GMM não convergiu. Os parâmetros podem ser instáveis.")

            # 5. Avaliação Estatística (Quality Gates)
            aic = gmm.aic(X)
            bic = gmm.bic(X)
            log_likelihood = gmm.score(X)

            # Log de Métricas
            mlflow.log_metrics({
                "AIC": aic,
                "BIC": bic,
                "log_likelihood": log_likelihood
            })

            # 6. Serialização das Matrizes e Artefatos
            # Salvamos os parâmetros matemáticos em JSON para facilitar o consumo via API depois
            params_file = self._save_regime_parameters(gmm)
            mlflow.log_artifact(params_file, artifact_path="model_parameters")
            os.remove(params_file) # Limpa o arquivo local após o envio para o MLflow

            # Salva o modelo completo serializado
            mlflow.sklearn.log_model(
                sk_model=gmm, 
                artifact_path="gmm_model", # Mantemos por retrocompatibilidade temporária
                registered_model_name=f"RegimeDetector_{self.ticker}"
            )

            logger.info(f"Pipeline concluído com sucesso. Modelo salvo no MLflow com BIC: {bic:.2f}")

# Exemplo de uso local (Entrypoint para testes)
if __name__ == "__main__":
    # Injeção de Dependência: Passamos o adaptador YFinance para o Pipeline
    # Se amanhã usarmos a B3 ou Alpha Vantage, trocamos apenas a classe instanciada aqui.
    yfinance_adapter = YFinanceAdapter()
    
    pipeline = RegimeTrainingPipeline(
        data_source=yfinance_adapter, 
        ticker="PETR4.SA", 
        start_date="2015-01-01", 
        end_date="2026-03-01"
    )
    
    # Executamos o pipeline testando 2 regimes (Bull vs Bear)
    pipeline.run(n_regimes=2)