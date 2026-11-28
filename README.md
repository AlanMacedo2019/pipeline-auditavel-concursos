# Pipeline auditável de atos de concursos públicos

Demonstração em **Python e SQL** para carregar lotes de atos de concursos, preservar o histórico de retificações e consultar a versão vigente. Todos os registros são fictícios. O projeto é independente do Gecon.

## Execução

Requisito: Python 3.8 ou posterior, com suporte a SQLite. No Windows, execute no PowerShell:

```powershell
py .\pipeline_concursos.py
```

Em Linux ou macOS:

```bash
python3 pipeline_concursos.py
```

O script cria um banco SQLite em memória, executa dois lotes e uma repetição e imprime o resultado em JSON. O campo `"validacao": "OK"` indica que as verificações passaram.

## Como os dados são tratados

1. **Identificação do lote** — o SHA-256 do conteúdo permite reconhecer a repetição exata do lote.
2. **Validação** — cada ato precisa ter chave e órgão, versão positiva e data válida. Uma versão já existente com conteúdo diferente é rejeitada para preservar o histórico.
3. **Carga transacional** — atos novos são inseridos, duplicatas são contabilizadas e rejeições registram a linha, o lote e o motivo.
4. **Consulta** — a visão `ato_vigente` retorna a maior versão registrada para cada ato, mantendo as anteriores na tabela de histórico.

## Resultados da demonstração

| Cenário | Resultado observado |
|---|---|
| Primeiro lote com três registros | Dois aceitos e um rejeitado por data inválida |
| Repetição do primeiro lote | Lote identificado e ignorado |
| Segundo lote com três registros | Uma retificação aceita, uma duplicata identificada e um conflito rejeitado |
| Consulta de atos vigentes | A versão 2 do ato retificado passa a vigorar. A versão 1 permanece no histórico |

A execução foi validada no Windows pelo autor do portfólio e repetida em Linux. O demonstrador roda localmente e usa dados em memória. Persistência, ingestão de fontes públicas e PostgreSQL são extensões futuras.

Referência conceitual: [Data Engineering Zoomcamp](https://github.com/DataTalksClub/data-engineering-zoomcamp).
