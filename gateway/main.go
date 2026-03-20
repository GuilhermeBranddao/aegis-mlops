package main

import (
	"context"
	"encoding/json"
	"fmt"
	"log"
	"net/http"
	"time"

	"github.com/gin-gonic/gin"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"

	// Importa o pacote binário gerado pelo protoc
	"aegis/gateway/internal/pb"
)

// YFinanceResponse mapeia a estrutura complexa do JSON do Yahoo Finance (v8)
type YFinanceResponse struct {
	Chart struct {
		Result []struct {
			Timestamp  []int64 `json:"timestamp"`
			Indicators struct {
				Quote []struct {
					Open   []float64 `json:"open"`
					High   []float64 `json:"high"`
					Low    []float64 `json:"low"`
					Close  []float64 `json:"close"`
					Volume []float64 `json:"volume"`
				} `json:"quote"`
			} `json:"indicators"`
		} `json:"result"`
	} `json:"chart"`
}

// fetchMarketData bate na API pública do Yahoo Finance e converte para o formato Protobuf
func fetchMarketData(ticker string) ([]*pb.MarketData, error) {
	url := fmt.Sprintf("https://query1.finance.yahoo.com/v8/finance/chart/%s?range=30d&interval=1d", ticker)

	// 1. Criamos a requisição manualmente em vez de usar um GET direto
	req, err := http.NewRequest("GET", url, nil)
	if err != nil {
		return nil, err
	}

	// 2. O Disfarce: Enganamos o firewall do Yahoo fingindo ser um navegador Chrome no Windows
	req.Header.Set("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
	req.Header.Set("Accept", "application/json")

	// 3. Executamos a chamada
	client := &http.Client{Timeout: 5 * time.Second}
	resp, err := client.Do(req)
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()

	// 4. Validação Crítica de Status (Evita o erro do JSON lendo HTML)
	if resp.StatusCode != http.StatusOK {
		return nil, fmt.Errorf("a API do Yahoo rejeitou a conexão. HTTP Status: %d", resp.StatusCode)
	}

	var yfResp YFinanceResponse
	if err := json.NewDecoder(resp.Body).Decode(&yfResp); err != nil {
		return nil, fmt.Errorf("falha ao decodificar JSON do Yahoo: %v", err)
	}

	// Proteção contra retornos vazios do Yahoo (ex: ticker inexistente)
	if len(yfResp.Chart.Result) == 0 || len(yfResp.Chart.Result[0].Indicators.Quote) == 0 {
		return nil, fmt.Errorf("nenhum dado de cotação retornado para o ticker %s", ticker)
	}

	quote := yfResp.Chart.Result[0].Indicators.Quote[0]
	var ohlcv []*pb.MarketData

	for i := range quote.Close {
		if quote.Open[i] == 0 || quote.Close[i] == 0 {
			continue
		}
		ohlcv = append(ohlcv, &pb.MarketData{
			Open:   quote.Open[i],
			High:   quote.High[i],
			Low:    quote.Low[i],
			Close:  quote.Close[i],
			Volume: quote.Volume[i],
		})
	}

	return ohlcv, nil
}

func main() {
	// 1. Estabelece conexão de alta performance (HTTP/2) com o motor Python
	log.Println("Conectando ao Risk Engine (Python) em localhost:50051...")
	conn, err := grpc.Dial("localhost:50051", grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		log.Fatalf("Falha crítica ao conectar no gRPC: %v", err)
	}
	defer conn.Close()

	grpcClient := pb.NewRiskEngineClient(conn)

	// 2. Configura o Servidor REST (Gin)
	gin.SetMode(gin.ReleaseMode)
	router := gin.Default()

	// 3. Define a Rota de Inferência
	router.GET("/risk/:ticker", func(c *gin.Context) {
		ticker := c.Param("ticker")

		// Passo A: I/O Asynchronous Fetch (Golang brilha aqui)
		marketData, err := fetchMarketData(ticker)
		if err != nil {
			c.JSON(http.StatusBadGateway, gin.H{"error": "Falha ao consultar provedor de liquidez (Yahoo)", "details": err.Error()})
			return
		}

		// Prepara o Payload binário
		req := &pb.RegimeRequest{
			Ticker:      ticker,
			OhlcvWindow: marketData,
		}

		// Passo B: Chamada RPC (Remote Procedure Call) de baixa latência para o Python
		ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
		defer cancel()

		res, err := grpcClient.PredictRegime(ctx, req)
		if err != nil {
			c.JSON(http.StatusInternalServerError, gin.H{"error": "Falha no motor de inferência matemática", "details": err.Error()})
			return
		}

		// Passo C: Devolve JSON para a Web
		c.JSON(http.StatusOK, gin.H{
			"ticker":        ticker,
			"regime_id":     res.RegimeId,
			"probabilities": res.Probabilities,
			"is_anomaly":    res.IsAnomaly,
			"status":        "success",
		})
	})

	log.Println("🚀 API Gateway (Golang) escutando na porta 8080...")
	if err := router.Run(":8080"); err != nil {
		log.Fatalf("Falha ao iniciar Gateway: %v", err)
	}
}
