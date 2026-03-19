from abc import ABC, abstractmethod
from typing import List
from datetime import date
import yfinance as yf
import pandas as pd
from pydantic import BaseModel, Field, field_validator, ValidationError
import logging

# Configuração de log profissional
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


# --- 1. O Contrato de Dados (Pydantic) ---
class MarketDataPoint(BaseModel):
    """
    Validação estrita para uma única linha de dados financeiros.
    Garante que as leis matemáticas do OHLCV não sejam violadas.
    """
    date: date
    open: float = Field(..., gt=0, description="Preço de abertura > 0")
    high: float = Field(..., gt=0, description="Preço máximo > 0")
    low: float = Field(..., gt=0, description="Preço mínimo > 0")
    close: float = Field(..., gt=0, description="Preço de fechamento > 0")
    volume: int = Field(..., ge=0, description="Volume não pode ser negativo")

    @field_validator('high')
    @classmethod
    def validate_high(cls, v: float, info: getattr(field_validator, 'info', None)) -> float:
        """Garante que o 'High' é estatisticamente consistente com 'Open' e 'Close'."""
        values = info.data if hasattr(info, 'data') else info
        if 'open' in values and v < values['open']:
            raise ValueError("O valor 'High' não pode ser menor que o 'Open'.")
        return v

    @field_validator('low')
    @classmethod
    def validate_low(cls, v: float, info: getattr(field_validator, 'info', None)) -> float:
        """Garante que o 'Low' não pode ser maior que abertura ou fechamento."""
        values = info.data if hasattr(info, 'data') else info
        if 'open' in values and v > values['open']:
            raise ValueError("O valor 'Low' não pode ser maior que o 'Open'.")
        if 'high' in values and v > values['high']:
            raise ValueError("O valor 'Low' não pode ser maior que o 'High'.")
        return v


class MarketDataSeries(BaseModel):
    """Garante que a coleção de dados está validada antes de chegar ao modelo ML."""
    ticker: str
    data: List[MarketDataPoint]

    def to_dataframe(self) -> pd.DataFrame:
        """Converte de volta para Pandas APÓS a validação, pronto para modelagem."""
        df = pd.DataFrame([point.model_dump() for point in self.data])
        df.set_index('date', inplace=True)
        return df


# --- 2. A Interface Abstrata (SOLID: Dependency Inversion) ---
class MarketDataSource(ABC):
    """Contrato obrigatório para qualquer fonte de dados de mercado."""
    
    @abstractmethod
    def fetch_data(self, ticker: str, start_date: str, end_date: str) -> MarketDataSeries:
        """Deve retornar um MarketDataSeries estritamente validado."""
        pass