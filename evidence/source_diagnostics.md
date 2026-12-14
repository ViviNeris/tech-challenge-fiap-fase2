# Diagnóstico das tabelas de origem

Gerado em 2026-12-14 18:39 UTC.

## 1. Tamanho de id_municipio em alunos

Bytes lidos: 54,811,467

| length | row_count |
|---|---|
| None | 628 |
| 7 | 6090163 |

## 2. Tamanho de id_municipio em municipio

Bytes lidos: 327,699

| length | row_count |
|---|---|
| 7 | 36411 |

## 3. Anos, redes e séries em alunos

Bytes lidos: 85,269,190

| ano | rede | serie | row_count |
|---|---|---|---|
| 2023 | 2 | 2 | 155140 |
| 2023 | 3 | 2 | 1592299 |
| 2024 | 2 | 2 | 280258 |
| 2024 | 3 | 2 | 1840277 |
| 2024 | 4 | 2 | 25 |
| 2025 | None | 2 | 628 |
| 2025 | 2 | 2 | 276123 |
| 2025 | 3 | 2 | 1946041 |

## 4. Nulos em alunos

Bytes lidos: 121,683,118

| total | null_proficiencia | null_peso_aluno | null_alfabetizado | null_rede |
|---|---|---|---|---|
| 6090791 | 769525 | 769525 | 0 | 628 |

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

Bytes lidos: 1,120

| ano | rede | serie | row_count |
|---|---|---|---|
| 2025 | 0 | 2 | 1 |
| 2025 | 2 | 2 | 26 |
| 2025 | 3 | 2 | 26 |
| 2025 | 5 | 2 | 27 |

## 7. Dicionário (presenca, preenchimento_caderno, caderno)

Bytes lidos: 1,174

| id_tabela | nome_coluna | chave | cobertura_temporal | valor |
|---|---|---|---|---|
| alunos | preenchimento_caderno | 0 | (1) | Prova não preenchida |
| alunos | preenchimento_caderno | 1 | (1) | Prova preenchida |
| alunos | presenca | 0 | (1) | Ausente |
| alunos | presenca | 1 | (1) | Presente |

## 8. Presença, caderno, proficiência nula e alfabetizado (alunos)

Bytes lidos: 97,387,247

| presenca | preenchimento_caderno | proficiencia_nula | alfabetizado | row_count |
|---|---|---|---|---|
| 0 | 0 | True | 0 | 765024 |
| 1 | 0 | True | 0 | 4501 |
| 1 | 1 | False | 0 | 2033682 |
| 1 | 1 | False | 1 | 3287584 |

## 9. Os nulos de proficiência e peso coincidem?

Bytes lidos: 85,140,256

| ambos_nulos | so_proficiencia_nula | so_peso_nulo |
|---|---|---|
| 769525 | 0 | 0 |

## 10. Prefixos de UF no id_municipio (alunos)

Bytes lidos: 54,811,467

| prefixo_uf | municipios | row_count |
|---|---|---|
| None | 0 | 628 |
| 11 | 52 | 71841 |
| 12 | 22 | 25396 |
| 13 | 62 | 179859 |
| 14 | 15 | 11348 |
| 15 | 144 | 308633 |
| 16 | 16 | 37389 |
| 17 | 139 | 60700 |
| 21 | 217 | 218505 |
| 22 | 224 | 102981 |
| 23 | 184 | 284256 |
| 24 | 167 | 91784 |
| 25 | 223 | 111392 |
| 26 | 185 | 254524 |
| 27 | 102 | 104504 |
| 28 | 75 | 59960 |
| 29 | 417 | 390767 |
| 31 | 853 | 631406 |
| 32 | 78 | 146954 |
| 33 | 92 | 464029 |
| 35 | 645 | 899679 |
| 41 | 399 | 419004 |
| 42 | 295 | 297577 |
| 43 | 493 | 338477 |
| 50 | 79 | 124585 |
| 51 | 142 | 156831 |
| 52 | 246 | 242082 |
| 53 | 1 | 55700 |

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
