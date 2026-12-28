# Evidência: pipeline da Silver `20261228T142935Z`

Run ID: `20261228T142935Z`

## Etapas do pipeline

| etapa | resultado |
|---|---|
| portão do Bronze | aprovada |
| portão dos joins | aprovada |
| construção das candidatas | concluída |
| portão da Silver | aprovada |
| promoção para a silver | concluída |

## Resultados

| regra | severidade | tabela | valor | operador | limite | status | erro |
|---|---|---|---:|:---:|---:|---|---|
| alunos__chave_duplicada | bloqueante | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__chave_nula | bloqueante | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__linhas_minimas | bloqueante | alunos | 6090791.0 | >= | 1.0 | aprovada |  |
| alunos__nulos_alfabetizado | informativa | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__nulos_id_municipio | bloqueante | alunos | 0.00010310647664646513 | <= | 0.001 | aprovada |  |
| alunos__nulos_proficiencia | informativa | alunos | 0.12634237490664185 | <= | 0.15 | aprovada |  |
| alunos__nulos_rede | bloqueante | alunos | 0.00010310647664646513 | <= | 0.001 | aprovada |  |
| alunos__proficiencia_nula_com_prova_preenchida | bloqueante | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__proficiencia_peso_inconsistentes | bloqueante | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__tipo_alfabetizado_vs_dicionario | bloqueante | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__tipo_ano_vs_municipio | bloqueante | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__tipo_id_municipio_vs_diretorio_municipio | bloqueante | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__tipo_id_municipio_vs_municipio | bloqueante | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__tipo_preenchimento_caderno_vs_dicionario | bloqueante | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__tipo_presenca_vs_dicionario | bloqueante | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__tipo_rede_vs_dicionario | bloqueante | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__tipo_rede_vs_municipio | bloqueante | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__tipo_serie_vs_dicionario | bloqueante | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__tipo_serie_vs_municipio | bloqueante | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__valores_alfabetizado_sem_correspondencia_em_dicionario | informativa | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__valores_ano_sem_correspondencia_em_municipio | informativa | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__valores_id_municipio_sem_correspondencia_em_diretorio_municipio | informativa | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__valores_id_municipio_sem_correspondencia_em_municipio | informativa | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__valores_preenchimento_caderno_sem_correspondencia_em_dicionario | informativa | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__valores_presenca_sem_correspondencia_em_dicionario | informativa | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__valores_rede_sem_correspondencia_em_dicionario | informativa | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__valores_rede_sem_correspondencia_em_municipio | informativa | alunos | 1.0 | <= | 0.0 | reprovada |  |
| alunos__valores_serie_sem_correspondencia_em_dicionario | informativa | alunos | 0.0 | <= | 0.0 | aprovada |  |
| alunos__valores_serie_sem_correspondencia_em_municipio | informativa | alunos | 0.0 | <= | 0.0 | aprovada |  |
| dicionario__chave_duplicada | bloqueante | dicionario | 0.0 | <= | 0.0 | aprovada |  |
| dicionario__chave_nula | bloqueante | dicionario | 0.0 | <= | 0.0 | aprovada |  |
| dicionario__linhas_minimas | bloqueante | dicionario | 27.0 | >= | 1.0 | aprovada |  |
| diretorio_municipio__chave_duplicada | bloqueante | diretorio_municipio | 0.0 | <= | 0.0 | aprovada |  |
| diretorio_municipio__chave_nula | bloqueante | diretorio_municipio | 0.0 | <= | 0.0 | aprovada |  |
| diretorio_municipio__linhas_minimas | bloqueante | diretorio_municipio | 5571.0 | >= | 1.0 | aprovada |  |
| meta_alfabetizacao_brasil__chave_duplicada | bloqueante | meta_alfabetizacao_brasil | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_brasil__chave_nula | bloqueante | meta_alfabetizacao_brasil | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_brasil__linhas_minimas | bloqueante | meta_alfabetizacao_brasil | 3.0 | >= | 1.0 | aprovada |  |
| meta_alfabetizacao_brasil__tipo_ano_vs_uf | bloqueante | meta_alfabetizacao_brasil | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_brasil__tipo_rede_vs_uf | bloqueante | meta_alfabetizacao_brasil | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_municipio__chave_duplicada | bloqueante | meta_alfabetizacao_municipio | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_municipio__chave_nula | bloqueante | meta_alfabetizacao_municipio | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_municipio__linhas_minimas | bloqueante | meta_alfabetizacao_municipio | 10704.0 | >= | 1.0 | aprovada |  |
| meta_alfabetizacao_municipio__nulos_taxa | informativa | meta_alfabetizacao_municipio | 0.011210762331838564 | <= | 0.15 | aprovada |  |
| meta_alfabetizacao_municipio__prova_rede_fora_da_tolerancia | informativa | meta_alfabetizacao_municipio | 3.0 | <= | 0.0 | reprovada |  |
| meta_alfabetizacao_municipio__prova_rede_linhas_comparadas | informativa | meta_alfabetizacao_municipio | 10584.0 | >= | 1.0 | aprovada |  |
| meta_alfabetizacao_municipio__prova_rede_proporcao_na_tolerancia | bloqueante | meta_alfabetizacao_municipio | 0.9997165532879818 | >= | 0.99 | aprovada |  |
| meta_alfabetizacao_municipio__rede_sem_mapeamento | bloqueante | meta_alfabetizacao_municipio | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_municipio__tipo_ano_vs_municipio | bloqueante | meta_alfabetizacao_municipio | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_municipio__tipo_id_municipio_vs_municipio | bloqueante | meta_alfabetizacao_municipio | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_municipio__tipo_rede_vs_municipio | bloqueante | meta_alfabetizacao_municipio | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_municipio__valores_ano_sem_correspondencia_em_municipio | informativa | meta_alfabetizacao_municipio | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_municipio__valores_id_municipio_sem_correspondencia_em_municipio | informativa | meta_alfabetizacao_municipio | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_uf__chave_duplicada | bloqueante | meta_alfabetizacao_uf | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_uf__chave_nula | bloqueante | meta_alfabetizacao_uf | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_uf__linhas_minimas | bloqueante | meta_alfabetizacao_uf | 81.0 | >= | 1.0 | aprovada |  |
| meta_alfabetizacao_uf__nulos_taxa | informativa | meta_alfabetizacao_uf | 0.04938271604938271 | <= | 0.15 | aprovada |  |
| meta_alfabetizacao_uf__prova_rede_fora_da_tolerancia | informativa | meta_alfabetizacao_uf | 1.0 | <= | 0.0 | reprovada |  |
| meta_alfabetizacao_uf__prova_rede_linhas_comparadas | informativa | meta_alfabetizacao_uf | 27.0 | >= | 27.0 | aprovada |  |
| meta_alfabetizacao_uf__prova_rede_proporcao_na_tolerancia | bloqueante | meta_alfabetizacao_uf | 0.9629629629629629 | >= | 0.95 | aprovada |  |
| meta_alfabetizacao_uf__rede_sem_mapeamento | bloqueante | meta_alfabetizacao_uf | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_uf__tipo_ano_vs_uf | bloqueante | meta_alfabetizacao_uf | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_uf__tipo_rede_vs_uf | bloqueante | meta_alfabetizacao_uf | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_uf__tipo_sigla_uf_vs_uf | bloqueante | meta_alfabetizacao_uf | 0.0 | <= | 0.0 | aprovada |  |
| meta_alfabetizacao_uf__valores_ano_sem_correspondencia_em_uf | informativa | meta_alfabetizacao_uf | 2.0 | <= | 0.0 | reprovada |  |
| meta_alfabetizacao_uf__valores_sigla_uf_sem_correspondencia_em_uf | informativa | meta_alfabetizacao_uf | 0.0 | <= | 0.0 | aprovada |  |
| municipio__chave_duplicada | bloqueante | municipio | 0.0 | <= | 0.0 | aprovada |  |
| municipio__chave_nula | bloqueante | municipio | 0.0 | <= | 0.0 | aprovada |  |
| municipio__linhas_minimas | bloqueante | municipio | 36411.0 | >= | 1.0 | aprovada |  |
| silver_alunos__chave_duplicada | bloqueante | silver_alunos | 0.0 | <= | 0.0 | aprovada |  |
| silver_alunos__desconhecido_rede | bloqueante | silver_alunos | 0.00010310647664646513 | <= | 0.001 | aprovada |  |
| silver_alunos__desconhecido_serie | bloqueante | silver_alunos | 0.0 | <= | 0.0 | aprovada |  |
| silver_alunos__linhas_conferem | bloqueante | silver_alunos | 0.0 | <= | 0.0 | aprovada |  |
| silver_alunos__nulos_preservados_peso_aluno | bloqueante | silver_alunos | 0.0 | <= | 0.0 | aprovada |  |
| silver_alunos__nulos_preservados_proficiencia | bloqueante | silver_alunos | 0.0 | <= | 0.0 | aprovada |  |
| silver_alunos__taxa_correspondencia_diretorio | bloqueante | silver_alunos | 0.9998968935233535 | >= | 0.999 | aprovada |  |
| silver_indicador_municipio__chave_duplicada | bloqueante | silver_indicador_municipio | 0.0 | <= | 0.0 | aprovada |  |
| silver_indicador_municipio__desconhecido | bloqueante | silver_indicador_municipio | 0.0 | <= | 0.0 | aprovada |  |
| silver_indicador_municipio__linhas_conferem | bloqueante | silver_indicador_municipio | 0.0 | <= | 0.0 | aprovada |  |
| silver_indicador_municipio__nulos_preservados_taxa_alfabetizacao | bloqueante | silver_indicador_municipio | 0.0 | <= | 0.0 | aprovada |  |
| silver_indicador_municipio__taxa_correspondencia_diretorio | bloqueante | silver_indicador_municipio | 1.0 | >= | 1.0 | aprovada |  |
| silver_indicador_uf__chave_duplicada | bloqueante | silver_indicador_uf | 0.0 | <= | 0.0 | aprovada |  |
| silver_indicador_uf__desconhecido | bloqueante | silver_indicador_uf | 0.0 | <= | 0.0 | aprovada |  |
| silver_indicador_uf__linhas_conferem | bloqueante | silver_indicador_uf | 0.0 | <= | 0.0 | aprovada |  |
| silver_indicador_uf__nulos_preservados_taxa_alfabetizacao | bloqueante | silver_indicador_uf | 0.0 | <= | 0.0 | aprovada |  |
| silver_metas_brasil__chave_duplicada | bloqueante | silver_metas_brasil | 0.0 | <= | 0.0 | aprovada |  |
| silver_metas_brasil__linhas_conferem | bloqueante | silver_metas_brasil | 0.0 | <= | 0.0 | aprovada |  |
| silver_metas_brasil__nulos_preservados_meta | bloqueante | silver_metas_brasil | 0.0 | <= | 0.0 | aprovada |  |
| silver_metas_municipio__chave_duplicada | bloqueante | silver_metas_municipio | 0.0 | <= | 0.0 | aprovada |  |
| silver_metas_municipio__desconhecido | bloqueante | silver_metas_municipio | 0.0 | <= | 0.0 | aprovada |  |
| silver_metas_municipio__linhas_conferem | bloqueante | silver_metas_municipio | 0.0 | <= | 0.0 | aprovada |  |
| silver_metas_municipio__nulos_preservados_meta | bloqueante | silver_metas_municipio | 0.0 | <= | 0.0 | aprovada |  |
| silver_metas_municipio__taxa_correspondencia_diretorio | bloqueante | silver_metas_municipio | 1.0 | >= | 1.0 | aprovada |  |
| silver_metas_uf__chave_duplicada | bloqueante | silver_metas_uf | 0.0 | <= | 0.0 | aprovada |  |
| silver_metas_uf__desconhecido | bloqueante | silver_metas_uf | 0.0 | <= | 0.0 | aprovada |  |
| silver_metas_uf__linhas_conferem | bloqueante | silver_metas_uf | 0.0 | <= | 0.0 | aprovada |  |
| silver_metas_uf__nulos_preservados_meta | bloqueante | silver_metas_uf | 0.0 | <= | 0.0 | aprovada |  |
| uf__chave_duplicada | bloqueante | uf | 0.0 | <= | 0.0 | aprovada |  |
| uf__chave_nula | bloqueante | uf | 0.0 | <= | 0.0 | aprovada |  |
| uf__linhas_minimas | bloqueante | uf | 80.0 | >= | 1.0 | aprovada |  |
| uf__rede_mapa_no_dicionario | bloqueante | uf | 0.0 | <= | 0.0 | aprovada |  |

## Contagem por severidade

| severidade | aprovadas | reprovadas |
|---|---:|---:|
| bloqueante | 79 | 0 |
| informativa | 18 | 4 |

## Cópias usadas

| tabela | descrição |
|---|---|
| alunos | Cópia do Bronze run_id=20261214T183254Z |
| dicionario | Cópia do Bronze run_id=20261214T183254Z |
| meta_alfabetizacao_brasil | Cópia do Bronze run_id=20261214T183254Z |
| meta_alfabetizacao_municipio | Cópia do Bronze run_id=20261214T183254Z |
| meta_alfabetizacao_uf | Cópia do Bronze run_id=20261214T183254Z |
| municipio | Cópia do Bronze run_id=20261214T183254Z |
| uf | Cópia do Bronze run_id=20261214T183254Z |
| diretorio_municipio | Cópia de basedosdados.br_bd_diretorios_brasil.municipio em 2026-12-23 |
| silver_alunos | Candidata Silver de alunos (Bronze run_id=20261214T183254Z) em 2026-12-28 |
| silver_indicador_uf | Candidata Silver de uf (Bronze run_id=20261214T183254Z) em 2026-12-28 |
| silver_indicador_municipio | Candidata Silver de municipio (Bronze run_id=20261214T183254Z) em 2026-12-28 |
| silver_metas_uf | Candidata Silver de meta_alfabetizacao_uf (Bronze run_id=20261214T183254Z) em 2026-12-28 |
| silver_metas_municipio | Candidata Silver de meta_alfabetizacao_municipio (Bronze run_id=20261214T183254Z) em 2026-12-28 |
| silver_metas_brasil | Candidata Silver de meta_alfabetizacao_brasil (Bronze run_id=20261214T183254Z) em 2026-12-28 |
| silver.alunos | Silver de alunos (Bronze run_id=20261214T183254Z) promovida em 2026-12-28 pelo run 20261228T142935Z |
| silver.indicador_uf | Silver de indicador_uf (Bronze run_id=20261214T183254Z) promovida em 2026-12-28 pelo run 20261228T142935Z |
| silver.indicador_municipio | Silver de indicador_municipio (Bronze run_id=20261214T183254Z) promovida em 2026-12-28 pelo run 20261228T142935Z |
| silver.metas_uf | Silver de metas_uf (Bronze run_id=20261214T183254Z) promovida em 2026-12-28 pelo run 20261228T142935Z |
| silver.metas_municipio | Silver de metas_municipio (Bronze run_id=20261214T183254Z) promovida em 2026-12-28 pelo run 20261228T142935Z |
| silver.metas_brasil | Silver de metas_brasil (Bronze run_id=20261214T183254Z) promovida em 2026-12-28 pelo run 20261228T142935Z |
