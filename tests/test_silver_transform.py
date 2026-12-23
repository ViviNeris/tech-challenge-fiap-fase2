import re
from types import SimpleNamespace

import pytest

from tc_alfabetizacao.silver.transform import (
    build_alunos_sql,
    build_sql,
    validate_run_id,
)

RUN_ID = "20261223T151246Z"


def settings():
    return SimpleNamespace(
        candidate_table_id=lambda entity: f"p.staging.silver_{entity}",
        staging_table_id=lambda table: f"p.staging.{table}",
    )


def test_validate_run_id_accepts_expected_format():
    assert validate_run_id(RUN_ID) == RUN_ID


@pytest.mark.parametrize("run_id", ["2026-12-23", "20261223T151246", "x' OR 1=1", "", None])
def test_validate_run_id_rejects_invalid_values(run_id):
    with pytest.raises(ValueError, match="run_id inválido"):
        validate_run_id(run_id)


def test_alunos_sql_preserves_nullable_measures_and_uses_left_joins():
    sql = build_alunos_sql(settings(), RUN_ID)
    assert sql.startswith("CREATE OR REPLACE TABLE `p.staging.silver_alunos`")
    assert "RANGE_BUCKET(ano, GENERATE_ARRAY(2020, 2040, 1))" in sql
    assert "CLUSTER BY sigla_uf, rede" in sql
    assert sql.count("LEFT JOIN") == 3
    assert "INNER JOIN" not in sql
    assert "a.`proficiencia`, a.`peso_aluno`" in sql
    assert "COALESCE(a.`proficiencia`" not in sql
    assert "COALESCE(a.`peso_aluno`" not in sql
    assert "IFNULL" not in sql
    assert "COALESCE(d_rede.`valor`, 'Desconhecido')" in sql
    assert "COALESCE(d_serie.`valor`, 'Desconhecido')" in sql
    assert "a.`rede`" in sql and "dir.`sigla_uf`" in sql
    assert "a.`proficiencia` IS NOT NULL AND a.`peso_aluno` IS NOT NULL" in sql
    for column in ("presenca", "preenchimento_caderno", "alfabetizado"):
        assert f"CASE a.`{column}` WHEN '1' THEN TRUE WHEN '0' THEN FALSE END" in sql
    assert "ELSE" not in sql


@pytest.mark.parametrize("entity", ["metas_uf", "metas_municipio", "metas_brasil"])
def test_metas_unpivot_includes_all_years_and_preserves_nulls(entity):
    sql = build_sql(settings(), entity, RUN_ID)
    assert "UNPIVOT INCLUDE NULLS" in sql
    for year in range(2024, 2031):
        assert f"meta_alfabetizacao_{year} AS '{year}'" in sql
    assert "CAST(m.`ano_meta` AS INT64) AS ano_meta" in sql
    assert "IF(m.`meta` IS NULL, 'sem_meta', 'com_meta') AS situacao_meta" in sql
    assert "COALESCE(m.`meta`" not in sql
    assert "COALESCE(m.`taxa_alfabetizacao`" not in sql
    assert "IFNULL" not in sql
    assert "INNER JOIN" not in sql
    if entity == "metas_brasil":
        assert re.search(r"\bAS rede\b", sql) is None
        assert "AS rede_meta" in sql
        assert "d_rede" not in sql
    else:
        assert "AS rede," in sql
        assert "CASE m.`rede`" in sql
        assert "ELSE" not in sql


@pytest.mark.parametrize("entity", [
    "alunos", "indicador_uf", "indicador_municipio",
    "metas_uf", "metas_municipio", "metas_brasil",
])
def test_every_candidate_has_provenance_and_timestamp(entity):
    sql = build_sql(settings(), entity, RUN_ID)
    assert f"CREATE OR REPLACE TABLE `p.staging.silver_{entity}`" in sql
    assert f"'{RUN_ID}' AS bronze_run_id" in sql
    assert "CURRENT_TIMESTAMP() AS processado_em" in sql


def test_indicator_sql_keeps_all_level_columns():
    sql = build_sql(settings(), "indicador_municipio", RUN_ID)
    assert "LEFT JOIN `p.staging.diretorio_municipio`" in sql
    for level in range(9):
        assert f"`proporcao_aluno_nivel_{level}`" in sql
