import random

import pytest

from tc_alfabetizacao.streaming.simulator import build_event, make_invalid
from tc_alfabetizacao.streaming.validator import validate_event


@pytest.fixture
def valid_event():
    row = {
        "sigla_uf": "SP",
        "ano": 2025,
        "rede": "total",
        "serie": "2º ano",
        "taxa_alfabetizacao": 75.0,
    }
    return build_event(row, random.Random(1))


def test_valid_event_returns_none(valid_event):
    assert validate_event(valid_event, {"SP"}) is None


@pytest.mark.parametrize(
    ("kind", "reason"),
    [
        ("campo_ausente", "campo ausente: sigla_uf"),
        ("tipo_errado", "tipo errado: ano"),
        ("uf_inexistente", "uf inexistente: ZZ"),
        ("taxa_fora_faixa", "taxa fora de 0 a 100: 135.0"),
    ],
)
def test_simulator_invalid_events_return_expected_reason(valid_event, kind, reason):
    event = make_invalid(valid_event, kind, random.Random(2))
    assert validate_event(event, {"SP"}) == reason


def test_removed_key_is_missing(valid_event):
    del valid_event["sigla_uf"]
    assert validate_event(valid_event, {"SP"}) == "campo ausente: sigla_uf"


def test_boolean_year_has_wrong_type(valid_event):
    valid_event["ano"] = True
    assert validate_event(valid_event, {"SP"}) == "tipo errado: ano"


@pytest.mark.parametrize("rate", [0, 100])
def test_rate_boundaries_are_valid(valid_event, rate):
    valid_event["taxa_alfabetizacao"] = rate
    assert validate_event(valid_event, {"SP"}) is None


@pytest.mark.parametrize("rate", [-0.1, 100.1])
def test_rates_outside_boundaries_are_invalid(valid_event, rate):
    valid_event["taxa_alfabetizacao"] = rate
    assert validate_event(valid_event, {"SP"}) == f"taxa fora de 0 a 100: {rate}"


def test_boolean_rate_has_wrong_type(valid_event):
    valid_event["taxa_alfabetizacao"] = True
    assert validate_event(valid_event, {"SP"}) == "tipo errado: taxa_alfabetizacao"


def test_unexpected_event_type_returns_reason(valid_event):
    valid_event["event_type"] = "outro_evento"
    assert validate_event(valid_event, {"SP"}) == "event_type inesperado: outro_evento"


def test_non_dict_event_returns_reason():
    assert validate_event("evento", {"SP"}) == "evento não é um objeto"
