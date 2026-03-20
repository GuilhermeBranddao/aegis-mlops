import grpc
from concurrent import futures
import pandas as pd
import numpy as np
import mlflow.sklearn
import logging
import os
import time

# Importação dos contratos binários gerados pelo compilador Protobuf
import proto.risk_service_pb2 as pb2
import proto.risk_service_pb2_grpc as pb2_grpc

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class RiskEngineService(pb2_grpc.RiskEngineServicer):
    """
    Serviço gRPC Stateless de Alta Performance.
    Mantém o modelo de ML na memória (Warm) e apenas computa a inferência.
    """
    def __init__(self, tracking_uri: str, model_name: str):
        logger.info(f"Conectando ao MLflow em {tracking_uri}...")
        mlflow.set_tracking_uri(tracking_uri)
        
        # Em produção real, você usaria alias (ex: "@champion" ou "Staging")
        # Aqui pegamos a versão mais recente do modelo registrado
        model_uri = f"models:/{model_name}/latest"
        
        logger.info(f"Carregando modelo {model_uri} para a RAM...")
        start_time = time.time()
        self.model = mlflow.sklearn.load_model(model_uri)
        logger.info(f"Modelo carregado em {time.time() - start_time:.2f}s. Servidor Warm e pronto.")

    def PredictRegime(self, request, context):
        """
        Método RPC acionado pelo cliente em Golang.
        """
        # 1. Validação do Contrato (Defesa contra lixo de entrada)
        if len(request.ohlcv_window) < 2:
            msg = "A janela de dados deve conter pelo menos 2 dias para calcular o retorno logarítmico."
            logger.error(msg)
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details(msg)
            return pb2.RegimeResponse()

        # 2. Deserialização do Protobuf para DataFrame Pandas
        # Essa operação é extremamente rápida pois não há parsing de strings JSON
        data = [{
            'open': point.open,
            'high': point.high,
            'low': point.low,
            'close': point.close,
            'volume': point.volume
        } for point in request.ohlcv_window]
        
        df = pd.DataFrame(data)

        # 3. Engenharia de Features Dinâmica (Idêntica ao Treinamento)
        df['log_return'] = np.log(df['close'] / df['close'].shift(1))
        df['volatility_proxy'] = (df['high'] - df['low']) / df['open']
        df.dropna(inplace=True)
        
        X = df[['log_return', 'volatility_proxy']].values

        # 4. Inferência Vetorizada
        try:
            # O GMM retorna as probabilidades para toda a janela, mas queremos a do estado ATUAL (último dia)
            probabilities = self.model.predict_proba(X)[-1]
            current_regime = int(self.model.predict(X)[-1])
        except Exception as e:
            logger.error(f"Falha na matriz de inferência: {e}")
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details("Erro matemático interno no modelo GMM.")
            return pb2.RegimeResponse()

        # 5. Construção da Resposta no Contrato Protobuf
        response = pb2.RegimeResponse()
        response.regime_id = current_regime
        
        for idx, prob in enumerate(probabilities):
            response.probabilities[idx] = float(prob)
            
        # Placeholder para o projeto futuro de Isolation Forest
        response.is_anomaly = False 

        return response


def serve():
    """Inicializa o servidor gRPC com paralelismo."""
    # Configuração via Variáveis de Ambiente (Padrão 12-Factor App)
    tracking_uri = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
    model_name = os.getenv("MODEL_NAME", "RegimeDetector_PETR4.SA")
    port = os.getenv("GRPC_PORT", "50051")

    # ThreadPool: O Python gerencia até 10 requisições simultâneas.
    # Como o Scikit-Learn libera o GIL (Global Interpreter Lock) durante as 
    # operações matriciais em C, este servidor alcança excelente concorrência.
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    
    pb2_grpc.add_RiskEngineServicer_to_server(
        RiskEngineService(tracking_uri, model_name), server
    )
    
    server.add_insecure_port(f'[::]:{port}')
    logger.info(f"Servidor de Inferência gRPC (Python) escutando na porta {port}...")
    server.start()
    server.wait_for_termination()

if __name__ == '__main__':
    serve()