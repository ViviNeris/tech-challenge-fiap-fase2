# Arquitetura v1 e registro de decisões

Versão 1, de 01/12/2026. Tudo o que está descrito como "planejado" ainda não existe no repositório.

## Diagrama (planejado)

```mermaid
flowchart LR
    subgraph Origem
        BD[("BigQuery público<br/>br_inep_avaliacao_alfabetizacao")]
        SIM["Simulador de eventos<br/>derivado de linhas reais de uf"]
    end
    subgraph Ingestão
        BATCH["Job batch em Python"]
        PS[["Pub/Sub"]]
        CONS["Consumidor em Python<br/>idempotente por event_id"]
    end
    subgraph Armazenamento
        BRZ[("Bronze<br/>Parquet no GCS<br/>imutável por run_id")]
        SLV[("Silver<br/>BigQuery")]
        GLD[("Gold<br/>BigQuery")]
    end
    QA{{"Qualidade<br/>regras bloqueantes e informativas"}}
    MON["Monitoramento<br/>métricas persistidas e alerta"]
    ML["Fase 3: modelo de ML"]

    BD --> BATCH --> BRZ
    SIM --> PS --> CONS --> BRZ
    BRZ --> QA --> SLV --> GLD --> ML
    BATCH -.-> MON
    CONS -.-> MON
    QA -.-> MON
```

## Decisões

| # | Decisão | Motivo | Status |
|---|---|---|---|
| D1 | Consultar a fonte direto no BigQuery, sem copiá-la | Menor custo e prática comum | Decidida |
| D2 | Teste gratuito, alerta de R$ 30 e `maximum_bytes_billed` de 1 GB por consulta | O orçamento só avisa; a trava fica no código | Decidida |
| D3 | Bronze com todas as colunas, imutável por `run_id`, em Parquet no GCS | Cópia fiel; `alunos` tem cerca de 256 MiB | Decidida |
| D4 | Silver e Gold no BigQuery, localização `US` | A fonte está em `US` | Decidida |
| D5 | Silver mantém o aluno não avaliado, com a coluna `avaliado` | Permite contar a participação e conferir com a Bronze (3.867.999 = 3.354.661 + 513.338) | Decidida |
| D6 | A taxa de alfabetização usa só alunos avaliados, ponderados pelo peso | Edital; os não avaliados vêm com `alfabetizado` = 0, que não significa "não alfabetizado" | Decidida |
| D7 | Rede pública calculada somando os alunos e pesos das redes 2 e 3 | A média das taxas ignora o tamanho de cada rede | Decidida |
| D8 | Eventos de streaming derivados de linhas reais de `uf`, com `origem` = `simulado` | Os valores são reais; a entrega é simulada | Decidida |
| D9 | Eventos inválidos e duplicados são cópias com defeito proposital, também `simulado` | O edital exige testar a qualidade | Decidida |
| D10 | Aluno para UF pelos 2 primeiros dígitos do `id_municipio` | 7 dígitos confirmados; 26 prefixos presentes | Em andamento: fonte do código IBGE e prefixo 14 |
| D11 | Ligação de "Pública" (metas) à rede 5 (`uf`) provada por teste de valores | Join com chave diferente devolve nulo sem erro | Pendente |
| D12 | Versão da meta a usar | A meta de um mesmo ano muda entre as linhas | Pendente |
| D13 | Bucket da Bronze em `us-central1` | Região do plano gratuito do GCS; carga de Parquet para dataset em `US` testada sem erro | Decidida |
| D14 | Metas em formato longo (unpivot), meta vazia = "sem meta definida" | Comparar com a meta do mesmo ano e rede | Decidida |
| D15 | Pub/Sub no lugar de Kafka | O edital pede um mecanismo de mensageria, mesmo que simulado; o projeto já roda no GCP e o Pub/Sub é gerenciado | Decidida |
| D16 | Sem Spark: SQL no BigQuery e Python | As 7 tabelas somam cerca de 259 MiB (dry run); Spark serve quando os dados não cabem em uma máquina | Decidida |

## Justificativas para o README

**Pub/Sub no lugar de Kafka.** O edital pede um mecanismo de mensageria, mesmo que simulado. Usamos o Pub/Sub porque o projeto já roda no GCP e ele é gerenciado, sem servidores para administrar. Ele cumpre o mesmo papel do Kafka das aulas: entrega ao menos uma vez, por isso o consumidor é idempotente e usa o `event_id`. O volume simulado cabe no plano gratuito.

**Sem Spark.** O Spark é indicado quando os dados não cabem em uma máquina. As sete tabelas de origem somam cerca de 259 MiB (medido por dry run), e o BigQuery já executa SQL de forma distribuída. Adicionar Spark traria custo e complexidade sem ganho. Se o volume crescer em ordens de grandeza, o desenho muda e o Spark entra.