# Diagnóstico das tabelas de origem

Gerado em 2026-11-30 18:00 UTC.

## 1. Tamanho de id_municipio em alunos

Bytes lidos: 34,811,991

| length | row_count |
|---|---|
| 7 | 3867999 |

## 2. Tamanho de id_municipio em municipio

Bytes lidos: 215,955

| length | row_count |
|---|---|
| 7 | 23995 |

## 3. Anos, redes e séries em alunos

Bytes lidos: 54,151,986

| ano | rede | serie | row_count |
|---|---|---|---|
| 2023 | 2 | 2 | 155140 |
| 2023 | 3 | 2 | 1592299 |
| 2024 | 2 | 2 | 280258 |
| 2024 | 3 | 2 | 1840277 |
| 2024 | 4 | 2 | 25 |

## 4. Nulos em alunos

Bytes lidos: 76,882,570

| total | null_proficiencia | null_peso_aluno | null_alfabetizado | null_rede |
|---|---|---|---|---|
| 3867999 | 513338 | 513338 | 0 | 0 |

## 5. Dicionário (rede, serie, alfabetizado)

Bytes lidos: 1,174

| id_tabela | nome_coluna | chave | cobertura_temporal | valor |
|---|---|---|---|---|
| alunos | alfabetizado | 0 | (1) | Não |
| alunos | alfabetizado | 1 | (1) | Sim |
| alunos | rede | 1 | (1) | Federal |
| alunos | rede | 2 | (1) | Estadual |
| alunos | rede | 3 | (1) | Municipal |
| alunos | rede | 4 | (1) | Privada |
| alunos | serie | 2 | (1) | 2° ano do Ensino Fundamental |
| municipio | rede | 0 | (1) | Total (Federal, Estadual, Municipal e Privada) |
| municipio | rede | 1 | (1) | Federal |
| municipio | rede | 2 | (1) | Estadual |
| municipio | rede | 3 | (1) | Municipal |
| municipio | rede | 4 | (1) | Privada |
| municipio | rede | 5 | (1) | Pública (Estadual e Municipal) |
| municipio | rede | 6 | (1) | Pública (Federal, Estadual e Municipal) |
| municipio | serie | 2 | (1) | 2° ano do Ensino Fundamental |
| uf | rede | 0 | (1) | Total (Federal, Estadual, Municipal e Privada) |
| uf | rede | 1 | (1) | Federal |
| uf | rede | 2 | (1) | Estadual |
| uf | rede | 3 | (1) | Municipal |
| uf | rede | 4 | (1) | Privada |
| uf | rede | 5 | (1) | Pública (Estadual e Municipal) |
| uf | rede | 6 | (1) | Pública (Federal, Estadual e Municipal) |
| uf | serie | 2 | (1) | 2° ano do Ensino Fundamental |

## 6. Anos, redes e séries em uf

Bytes lidos: 2,030

| ano | rede | serie | row_count |
|---|---|---|---|
| 2023 | 2 | 2 | 22 |
| 2023 | 3 | 2 | 24 |
| 2023 | 5 | 2 | 24 |
| 2024 | 0 | 2 | 1 |
| 2024 | 2 | 2 | 24 |
| 2024 | 3 | 2 | 25 |
| 2024 | 5 | 2 | 25 |

## 7. Dicionário (presenca, preenchimento_caderno, caderno)

Bytes lidos: 1,174

| id_tabela | nome_coluna | chave | cobertura_temporal | valor |
|---|---|---|---|---|
| alunos | preenchimento_caderno | 0 | (1) | Prova não preenchida |
| alunos | preenchimento_caderno | 1 | (1) | Prova preenchida |
| alunos | presenca | 0 | (1) | Ausente |
| alunos | presenca | 1 | (1) | Presente |

## 8. Presença, caderno, proficiência nula e alfabetizado (alunos)

Bytes lidos: 61,649,279

| presenca | preenchimento_caderno | proficiencia_nula | alfabetizado | row_count |
|---|---|---|---|---|
| 0 | 0 | True | 0 | 512153 |
| 1 | 0 | True | 0 | 1185 |
| 1 | 1 | False | 0 | 1370115 |
| 1 | 1 | False | 1 | 1984546 |

## 9. Os nulos de proficiência e peso coincidem?

Bytes lidos: 53,674,576

| ambos_nulos | so_proficiencia_nula | so_peso_nulo |
|---|---|---|
| 513338 | 0 | 0 |

## 10. Prefixos de UF no id_municipio (alunos)

Bytes lidos: 34,811,991

| prefixo_uf | municipios | row_count |
|---|---|---|
| 11 | 52 | 45507 |
| 12 | 22 | 12655 |
| 13 | 62 | 121663 |
| 15 | 144 | 204949 |
| 16 | 16 | 24929 |
| 17 | 139 | 39817 |
| 21 | 217 | 144242 |
| 22 | 224 | 68207 |
| 23 | 184 | 190190 |
| 24 | 167 | 61147 |
| 25 | 223 | 73333 |
| 26 | 185 | 168630 |
| 27 | 102 | 69171 |
| 28 | 75 | 38058 |
| 29 | 417 | 253300 |
| 31 | 853 | 413557 |
| 32 | 78 | 98020 |
| 33 | 92 | 311198 |
| 35 | 642 | 443777 |
| 41 | 399 | 277446 |
| 42 | 295 | 201171 |
| 43 | 493 | 229410 |
| 50 | 79 | 83526 |
| 51 | 141 | 105491 |
| 52 | 246 | 160907 |
| 53 | 1 | 27698 |

## 11. Meta Brasil (tabela inteira)

Bytes lidos: 270

| ano | rede | taxa_alfabetizacao | meta_alfabetizacao_2024 | meta_alfabetizacao_2025 | meta_alfabetizacao_2026 | meta_alfabetizacao_2027 | meta_alfabetizacao_2028 | meta_alfabetizacao_2029 | meta_alfabetizacao_2030 | percentual_participacao |
|---|---|---|---|---|---|---|---|---|---|---|
| 2023 | Pública | 55.9 | 59.9 | 63.77 | 67.47 | 70.97 | 74.23 | 77.24 | 80.0 | 86.0 |
| 2024 | Pública | 59.2 | 59.9 | 63.77 | 67.47 | 70.97 | 74.23 | 77.24 | 80.0 | 87.37 |
| 2025 | Pública | 66.0 | 60.0 | 64.0 | 67.0 | 71.0 | 74.0 | 77.0 | 80.0 | 88.0 |

## 12. Meta UF: redes, anos e nulos

Bytes lidos: 6,434

| ano | rede | row_count | null_taxa | null_2024 | null_2025 | null_2026 | null_2027 | null_2028 | null_2029 | null_2030 |
|---|---|---|---|---|---|---|---|---|---|---|
| 2023 | Pública | 27 | 3 | 3 | 1 | 1 | 1 | 1 | 1 | 1 |
| 2024 | Pública | 27 | 1 | 3 | 1 | 1 | 1 | 1 | 1 | 1 |
| 2025 | Pública | 27 | 0 | 3 | 1 | 0 | 0 | 0 | 0 | 0 |

## 13. Meta município: redes, anos e nulos

Bytes lidos: 885,552

| ano | rede | row_count | null_taxa | null_2024 | null_2025 | null_2026 | null_2027 | null_2028 | null_2029 | null_2030 |
|---|---|---|---|---|---|---|---|---|---|---|
| 2023 | Municipal | 5352 | 120 | 120 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2024 | Municipal | 5352 | 0 | 120 | 0 | 0 | 0 | 0 | 0 | 0 |

## 14. Tipos das colunas-chave em todas as tabelas

Bytes lidos: 10,485,760

| table_name | column_name | data_type |
|---|---|---|
| alunos | ano | INT64 |
| alunos | id_municipio | STRING |
| alunos | rede | STRING |
| alunos | serie | STRING |
| meta_alfabetizacao_brasil | ano | INT64 |
| meta_alfabetizacao_brasil | rede | STRING |
| meta_alfabetizacao_municipio | ano | INT64 |
| meta_alfabetizacao_municipio | id_municipio | STRING |
| meta_alfabetizacao_municipio | rede | STRING |
| meta_alfabetizacao_uf | ano | INT64 |
| meta_alfabetizacao_uf | rede | STRING |
| meta_alfabetizacao_uf | sigla_uf | STRING |
| municipio | ano | INT64 |
| municipio | id_municipio | STRING |
| municipio | rede | STRING |
| municipio | serie | STRING |
| uf | ano | INT64 |
| uf | rede | STRING |
| uf | serie | STRING |
| uf | sigla_uf | STRING |
