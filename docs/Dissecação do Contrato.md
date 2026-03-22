## A Dissecação do Contrato

Se você for questionado em uma entrevista de System Design sobre o porquê de ter arquitetado o sistema desta forma, a sua resposta deve atacar três pontos:

1. **Isolamento de Estado (Stateless):** Observe que o Go (RegimeRequest) envia o array ohlcv_window completo para o Python. O motor Python não vai à internet ou ao banco de dados consultar o Yahoo Finance durante a inferência. Ele apenas recebe bytes na memória, calcula o log-retorno, aplica o modelo GMM e devolve a resposta. Isso permite que você escale o microsserviço Python horizontalmente (suba 10 contêineres Python) sem criar gargalos de banco de dados.

1. **Segurança de Tipos em Tempo de Compilação:** Diferente de uma API REST onde o Go esperaria um JSON e poderia quebrar em tempo de execução se o Python enviasse uma string em vez de um float, o gRPC compila esse arquivo .proto gerando classes nativas tanto em Go quanto em Python. Se o contrato for violado, o código nem compila.

1. **Eficiência de Rede:** O serializador do Protobuf remove todas as chaves de texto ("open", "close") que poluem o JSON, enviando apenas os valores binários compactados sequencialmente através da rede HTTP/2.