import pytest
import pandas as pd
from unittest.mock import patch
from pydantic import ValidationError

# Importando a infraestrutura que construímos nas aulas anteriores
from app.infrastructure.yfinance_client import YFinanceAdapter
from app.domain.market_schemas import MarketDataSeries

@pytest.fixture
def adapter():
    """Fixture que injeta a instância do adaptador antes de cada teste."""
    return YFinanceAdapter()

@pytest.fixture
def mock_valid_yf_data():
    """Simula um DataFrame perfeito retornado pela API do Yahoo Finance."""
    data = {
        'Date': [pd.Timestamp('2026-03-01'), pd.Timestamp('2026-03-02')],
        'Open': [10.0, 11.0],
        'High': [12.0, 12.5],
        'Low': [9.0, 10.5],
        'Close': [11.0, 12.0],
        'Volume': [1000, 1500]
    }
    df = pd.DataFrame(data)
    df.set_index('Date', inplace=True)
    return df

@pytest.fixture
def mock_invalid_yf_data():
    """Simula um DataFrame corrompido onde a Mínima (Low) é maior que a Máxima (High)."""
    data = {
        'Date': [pd.Timestamp('2026-03-03')],
        'Open': [10.0],
        'High': [10.0],
        'Low': [15.0], # Falha física de mercado introduzida propositalmente
        'Close': [11.0],
        'Volume': [1000]
    }
    df = pd.DataFrame(data)
    df.set_index('Date', inplace=True)
    return df

class TestYFinanceAdapter:
    
    @patch('app.infrastructure.yfinance_client.yf.download')
    def test_fetch_data_success(self, mock_download, adapter, mock_valid_yf_data):
        """Testa o caminho feliz: A API retorna dados corretos e o Pydantic os valida."""
        # Intercepta a chamada de rede e devolve o nosso DataFrame falso
        mock_download.return_value = mock_valid_yf_data
        
        result = adapter.fetch_data("PETR4.SA", "2026-03-01", "2026-03-02")
        
        # Verifica se o adaptador retornou o contrato de dados correto
        assert isinstance(result, MarketDataSeries)
        assert len(result.data) == 2
        assert result.data[0].open == 10.0
        # Garante que o método do yfinance foi chamado com os argumentos corretos
        mock_download.assert_called_once_with("PETR4.SA", start="2026-03-01", end="2026-03-02", progress=False)

    @patch('app.infrastructure.yfinance_client.yf.download')
    def test_fetch_data_empty_response(self, mock_download, adapter):
        """Testa a resiliência a quedas da API: O Yahoo retorna vazio."""
        mock_download.return_value = pd.DataFrame()
        
        with pytest.raises(ValueError, match="Nenhum dado retornado para o ticker"):
            adapter.fetch_data("INVALID.SA", "2026-03-01", "2026-03-02")

    @patch('app.infrastructure.yfinance_client.yf.download')
    def test_fetch_data_pydantic_validation_failure(self, mock_download, adapter, mock_invalid_yf_data):
        """
        Testa a blindagem do Pydantic: 
        O adaptador deve rejeitar o registro corrompido e levantar erro se nenhum dado sobrar.
        """
        mock_download.return_value = mock_invalid_yf_data
        
        # Como o único registro no mock é inválido (Low > High), o adaptador deve falhar criticamente
        with pytest.raises(ValueError, match="Falha crítica: Todos os dados extraídos falharam na validação Pydantic."):
            adapter.fetch_data("PETR4.SA", "2026-03-03", "2026-03-03")