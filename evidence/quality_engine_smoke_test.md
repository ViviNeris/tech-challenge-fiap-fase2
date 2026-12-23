# Evidência: motor de qualidade (teste real)

Tabela: `tc-alfabetizacao-123456.monitoramento.qualidade`
Run ID: `20261223T145428Z`

| regra | severidade | valor | operador | limite | status | erro |
|---|---|---:|:---:|---:|---|---|
| nulos_inline | bloqueante | 0.0 | <= | 0.0 | aprovada |  |
| duplicados_inline | informativa | 2.0 | <= | 0.0 | reprovada |  |
| proporcao_inline | bloqueante | 0.25 | >= | 0.99 | reprovada |  |

A falha bloqueante é proposital; o diário de execuções registra uma linha de falha para a etapa `quality_smoke_test`.
