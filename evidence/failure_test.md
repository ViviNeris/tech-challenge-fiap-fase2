# Evidência: teste de falha real (tarefa 3.7)

Data: 28/12/2026

## Objetivo

Provar que um dado ruim faz o pipeline parar antes da Silver, que a Silver real não é alterada e que alguém é avisado.

## Roteiro

1. Anotar a hora da última modificação das 6 tabelas da Silver.
2. Criar o dataset `staging_falha` (expira em 1 dia) e copiar nele as 8 tabelas do staging.
3. Estragar a tabela `uf` do `staging_falha`: duplicar todas as linhas (80 para 160) com cópia em modo append.
4. Rodar `DATASET_STAGING=staging_falha python -m tc_alfabetizacao.silver.build` às 17:04:08 (horário de Brasília).
5. Conferir de novo a hora de modificação das tabelas da Silver e comparar.

## Resultado

- Portão do Bronze: reprovada. Regra bloqueante `uf__chave_duplicada`: 80 chaves duplicadas, limite 0.
- Portão dos joins, construção das candidatas, portão da Silver e promoção: não executadas.
- Código de saída do processo: 1.
- Silver real intacta: horários de modificação das 6 tabelas idênticos antes e depois.
- Relatório gerado pelo pipeline: `evidence/silver_pipeline_20261228T200409Z.md`.
- Resultado das regras persistido em `monitoramento.qualidade`.
- Alerta publicado no Pub/Sub às 17:04. E-mail do Google Cloud Alerting recebido às 17:12, cerca de 8 minutos depois.

## Para o README

- Quem descobre: a pessoa cadastrada no canal de e-mail da política de alerta.
- Em quanto tempo: cerca de 8 minutos neste teste (7 minutos no teste do canal).
- Limitação: o alerta só existe se o pipeline rodar e falhar. Pipeline que não roda não gera aviso.