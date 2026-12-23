# Evidência: qualidade do Bronze `20261223T151246Z`

Run ID: `20261223T151246Z`

## Resultados

| regra | severidade | tabela | valor | operador | limite | status | erro |
|---|---|---|---:|:---:|---:|---|---|
| alunos__chave_duplicada | bloqueante | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__chave_nula | bloqueante | alunos | 0.0 | <= | 0.0 | aprovada |  |
| municipio__chave_duplicada | bloqueante | municipio | 0.0 | <= | 0.0 | aprovada |  |
| municipio__chave_nula | bloqueante | municipio | 0.0 | <= | 0.0 | aprovada |  |
| uf__chave_duplicada | bloqueante | uf | 0.0 | <= | 0.0 | aprovada |  |
| uf__chave_nula | bloqueante | uf | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_brasil__chave_duplicada | bloqueante | meta_alfabetizacao_brasil | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_brasil__chave_nula | bloqueante | meta_alfabetizacao_brasil | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_uf__chave_duplicada | bloqueante | meta_alfabetizacao_uf | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_uf__chave_nula | bloqueante | meta_alfabetizacao_uf | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_municipio__chave_duplicada | bloqueante | meta_alfabetizacao_municipio | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_municipio__chave_nula | bloqueante | meta_alfabetizacao_municipio | 0.0 | <= | 0.0 | aprovada |  |
| dicionario__chave_duplicada | bloqueante | dicionario | 0.0 | <= | 0.0 | aprovada |  |
| dicionario__chave_nula | bloqueante | dicionario | 0.0 | <= | 0.0 | aprovada |  |
| alunos__proficiencia_nula_com_prova_preenchida | bloqueante | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__proficiencia_peso_inconsistentes | bloqueante | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__nulos_alfabetizado | informativa | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__nulos_rede | bloqueante | alunos | 0.00010310647664646513 | <= | 0.001 | aprovada |  |
| alunos__nulos_id_municipio | bloqueante | alunos | 0.00010310647664646513 | <= | 0.001 | aprovada |  |
| alunos__nulos_proficiencia | informativa | alunos | 0.12634237490664185 | <= | 0.15 | aprovada |  |
| meta_alfabetizacao_uf__nulos_taxa | informativa | meta_alfabetizacao_uf | 0.04938271604938271 | <= | 0.15 | aprovada |  |
| meta_alfabetizacao_municipio__nulos_taxa | informativa | meta_alfabetizacao_municipio | 0.011210762331838564 | <= | 0.15 | aprovada |  |
| alunos__linhas_minimas | bloqueante | alunos | 6090791.0 | >= | 1.0 | aprovada |  |
| municipio__linhas_minimas | bloqueante | municipio | 36411.0 | >= | 1.0 | aprovada |  |
| uf__linhas_minimas | bloqueante | uf | 80.0 | >= | 1.0 | aprovada |  |
| meta_alfabetizacao_brasil__linhas_minimas | bloqueante | meta_alfabetizacao_brasil | 3.0 | >= | 1.0 | aprovada |  |
| meta_alfabetizacao_uf__linhas_minimas | bloqueante | meta_alfabetizacao_uf | 81.0 | >= | 1.0 | aprovada |  |
| meta_alfabetizacao_municipio__linhas_minimas | bloqueante | meta_alfabetizacao_municipio | 10704.0 | >= | 1.0 | aprovada |  |
| dicionario__linhas_minimas | bloqueante | dicionario | 27.0 | >= | 1.0 | aprovada |  |

## Contagem por severidade

| severidade | aprovadas | reprovadas |
|---|---:|---:|
| bloqueante | 25 | 0 |
| informativa | 4 | 0 |

## Cópias usadas

| tabela | descrição no staging |
|---|---|
| alunos | Cópia do Bronze run_id=20261214T183254Z |
| dicionario | Cópia do Bronze run_id=20261214T183254Z |
| meta_alfabetizacao_brasil | Cópia do Bronze run_id=20261214T183254Z |
| meta_alfabetizacao_municipio | Cópia do Bronze run_id=20261214T183254Z |
| meta_alfabetizacao_uf | Cópia do Bronze run_id=20261214T183254Z |
| municipio | Cópia do Bronze run_id=20261214T183254Z |
| uf | Cópia do Bronze run_id=20261214T183254Z |
