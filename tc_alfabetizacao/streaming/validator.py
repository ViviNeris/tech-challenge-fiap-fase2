"""Validação dos eventos produzidos pelo simulador de streaming."""

from tc_alfabetizacao.streaming.simulator import EVENT_TYPE


FIELD_TYPES = {
    "event_id": str,
    "event_type": str,
    "sigla_uf": str,
    "ano": int,
    "rede": str,
    "serie": str,
    "taxa_alfabetizacao": (int, float),
    "produced_at": str,
    "origem": str,
}


def validate_event(event: object, valid_ufs: set[str]) -> str | None:
    if not isinstance(event, dict):
        return "evento não é um objeto"

    for field in FIELD_TYPES:
        if field not in event or event[field] is None:
            return f"campo ausente: {field}"

    for field, expected_type in FIELD_TYPES.items():
        value = event[field]
        if not isinstance(value, expected_type) or (
            isinstance(value, bool) and expected_type in (int, (int, float))
        ):
            return f"tipo errado: {field}"

    if event["event_type"] != EVENT_TYPE:
        return f"event_type inesperado: {event['event_type']}"

    if event["sigla_uf"] not in valid_ufs:
        return f"uf inexistente: {event['sigla_uf']}"

    if not 0 <= event["taxa_alfabetizacao"] <= 100:
        return f"taxa fora de 0 a 100: {event['taxa_alfabetizacao']}"

    return None
