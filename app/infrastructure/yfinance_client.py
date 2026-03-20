from abc import ABC, abstractmethod
from typing import List
from datetime import date
import yfinance as yf
import pandas as pd
from pydantic import BaseModel, Field, field_validator, ValidationError
from app.domain.market_schemas import MarketDataSource, MarketDataSeries, MarketDataPoint
import logging

# Configuração de log profissional
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


# --- 3. A Implementação Concreta (SOLID: Open/Closed) ---
class YFinanceAdapter(MarketDataSource):
    """
    Adaptador isolado para o Yahoo Finance. 
    Se a API do Yahoo cair amanhã, apenas esta classe precisa ser reescrita.
    """
    def fetch_data(self, ticker: str, start_date: str, end_date: str) -> MarketDataSeries:
        logger.info(f"Iniciando extração para {ticker} via YFinance...")
        
        # Extração bruta
        raw_df = yf.download(ticker, start=start_date, end=end_date, progress=False)
        
        if raw_df.empty:
            raise ValueError(f"Nenhum dado retornado para o ticker {ticker}.")

        # Limpeza de formato (o yfinance costuma retornar MultiIndex no Pandas 2.x)
        if isinstance(raw_df.columns, pd.MultiIndex):
            raw_df.columns = raw_df.columns.droplevel(1)
            
        raw_df.reset_index(inplace=True)
        
        # Padronização de colunas para matching com o Pydantic
        raw_df.rename(columns={
            'Date': 'date', 'Open': 'open', 'High': 'high', 
            'Low': 'low', 'Close': 'close', 'Volume': 'volume'
        }, inplace=True)
        
        raw_df.dropna(inplace=True) # Remove NaNs silenciosamente antes de instanciar o modelo

        validated_points = []
        for _, row in raw_df.iterrows():
            try:
                point = MarketDataPoint(
                    date=row['date'].date(),
                    open=float(row['open']),
                    high=float(row['high']),
                    low=float(row['low']),
                    close=float(row['close']),
                    volume=int(row['volume'])
                )
                validated_points.append(point)
            except ValidationError as e:
                # Em vez de quebrar o pipeline por um erro de 1 dia, ignoramos a anomalia grave
                logger.warning(f"Anomalia de dados ignorada em {row['date'].date()}: {e}")

        if not validated_points:
            raise ValueError("Falha crítica: Todos os dados extraídos falharam na validação Pydantic.")

        logger.info(f"Sucesso: {len(validated_points)} registros validados e encapsulados.")
        return MarketDataSeries(ticker=ticker, data=validated_points)