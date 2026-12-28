from collections import Counter
from types import SimpleNamespace

from tc_alfabetizacao.quality.engine import Rule
from tc_alfabetizacao.quality.silver_rules import build_rules


def settings():
    return SimpleNamespace(staging_table_id=lambda table: f"p.staging.{table}")


def test_silver_rules_have_unique_names_and_all_block():
    rules = build_rules(settings())
    assert len(rules) == 28
    assert len({rule.name for rule in rules}) == 28
    assert all(isinstance(rule, Rule) and rule.severity == "bloqueante" for rule in rules)
    assert Counter(rule.operator for rule in rules) == {"<=": 25, ">=": 3}
    assert Counter(rule.name.split("__", 1)[1].split("_")[0] for rule in rules) == {
        "linhas": 6, "chave": 6, "nulos": 7, "desconhecido": 6, "taxa": 3,
    }


def test_nonzero_limits_are_only_unknown_network_and_directory_match():
    rules = build_rules(settings())
    nonzero = {rule.name: rule for rule in rules if rule.limit != 0}
    assert {name: rule.limit for name, rule in nonzero.items()} == {
        "silver_alunos__desconhecido_rede": 0.001,
        "silver_alunos__taxa_correspondencia_diretorio": 0.999,
        "silver_indicador_municipio__taxa_correspondencia_diretorio": 1.0,
        "silver_metas_municipio__taxa_correspondencia_diretorio": 1.0,
    }
    assert "SAFE_DIVIDE(COUNTIF(" in nonzero["silver_alunos__desconhecido_rede"].sql
    for name, rule in nonzero.items():
        if "taxa_correspondencia_diretorio" in name:
            assert rule.operator == ">="
            assert "SAFE_DIVIDE(COUNTIF(sigla_uf IS NOT NULL), COUNT(*)) AS valor" in rule.sql


def test_all_rules_use_staging_candidates_and_meta_nulls_sum_seven_columns():
    rules = build_rules(settings())
    for rule in rules:
        assert f"`p.staging.{rule.table}`" in rule.sql
        assert rule.table.startswith("silver_")
    for entity in ("metas_uf", "metas_municipio", "metas_brasil"):
        rule = next(
            rule for rule in rules
            if rule.name == f"silver_{entity}__nulos_preservados_meta"
        )
        assert sum(f"COUNTIF(`meta_alfabetizacao_{year}` IS NULL)" in rule.sql
                   for year in range(2024, 2031)) == 7
        assert "COUNTIF(`meta` IS NULL)" in rule.sql
