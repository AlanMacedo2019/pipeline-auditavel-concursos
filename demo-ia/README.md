# Pesquisa de editais com evidências

Demonstração independente inspirada em um problema do Gecon. Usa somente três atos fictícios. Não acessa sistemas institucionais, contas ou dados de candidatos.

## Executar em 30 segundos

Requer Python 3.8+. Abra o terminal na pasta demo-ia:

```powershell
py .\demo.py --demo
py .\demo.py --pergunta "Qual o prazo de inscrição vigente no Edital 001?"
```

No Linux ou macOS, use `python3 demo.py --demo`.

| Cenário | Resultado esperado |
|---|---|
| Número de vagas | Edital 001, 10 vagas |
| Prazo vigente | Retificação 001, 19 de maio |
| Salário | Resposta suspensa, sem evidência |

## Como funciona

O fluxo limita a consulta ao escopo do corpus, aplica a precedência da retificação ao prazo de inscrição e retorna o identificador fictício e o trecho literal usado. O modo padrão é extrativo, determinístico e funciona sem modelo. O conjunto pequeno de exemplos verifica o comportamento esperado, sem pretender medir precisão geral.

## Modo opcional com Ollama local

Com o Ollama em execução e os modelos instalados, use, por exemplo:

```powershell
ollama pull embeddinggemma
ollama pull qwen2.5:3b
py .\demo.py --demo --embeddings embeddinggemma --modelo qwen2.5:3b
```

Os embeddings comparam a consulta aos documentos elegíveis por similaridade cosseno. Neste corpus, a precedência documental e o filtro por edital podem deixar apenas um candidato. A geração recebe o trecho selecionado e devolve um rascunho separado para revisão humana. A citação literal vem do corpus. O caminho padrão foi executado com os três cenários. Os modelos locais são opcionais e ficaram sem teste de ponta a ponta nesta execução.

O demonstrador orquestra etapas em Python. Integração MCP, agentes autônomos, fine-tuning e conexão com o Gecon são evoluções fora desta implementação.

Referência da API: [embeddings](https://docs.ollama.com/api/embed) e [geração](https://docs.ollama.com/api/generate).
