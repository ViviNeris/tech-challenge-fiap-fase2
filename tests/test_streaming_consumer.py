import json
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from google.api_core.exceptions import DeadlineExceeded

from tc_alfabetizacao.streaming.consumer import (
    classify_messages,
    load_known_event_ids,
    pull_all,
    write_parquet,
)
from tc_alfabetizacao.streaming.simulator import EVENT_TYPE


@pytest.fixture
def event():
    return {
        "event_id": "event-1",
        "event_type": EVENT_TYPE,
        "sigla_uf": "SP",
        "ano": 2025,
        "rede": "total",
        "serie": "2º ano",
        "taxa_alfabetizacao": 75.0,
        "produced_at": "2026-12-22T12:00:00+00:00",
        "origem": "simulado",
    }


def raw(data, ack_id="ack-1"):
    return {
        "data": data if isinstance(data, bytes) else json.dumps(data).encode("utf-8"),
        "publish_time": datetime(2026, 12, 22, tzinfo=timezone.utc),
        "ack_id": ack_id,
    }


def test_classify_accepts_valid_event(event):
    ingested_at = datetime(2026, 12, 22, 1, tzinfo=timezone.utc)
    accepted, rejected, duplicates, ack_ids = classify_messages(
        [raw(event)], {"SP"}, set(), ingested_at
    )
    assert accepted == [{**event, "publish_time": raw(event)["publish_time"], "ingested_at": ingested_at}]
    assert rejected == []
    assert duplicates == []
    assert ack_ids == ["ack-1"]


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (lambda event: event.pop("sigla_uf"), "campo ausente: sigla_uf"),
        (lambda event: event.update(sigla_uf="ZZ"), "uf inexistente: ZZ"),
        (lambda event: event.update(taxa_alfabetizacao=135.0), "taxa fora de 0 a 100: 135.0"),
    ],
)
def test_classify_rejects_invalid_event(event, change, reason):
    change(event)
    accepted, rejected, duplicates, ack_ids = classify_messages(
        [raw(event)], {"SP"}, set(), datetime.now(timezone.utc)
    )
    assert accepted == []
    assert rejected[0]["motivo"] == reason
    assert rejected[0]["payload"] == json.dumps(event)
    assert duplicates == []
    assert ack_ids == ["ack-1"]


@pytest.mark.parametrize("data", [b"{broken", b"\xff"])
def test_classify_rejects_invalid_json(data):
    _, rejected, _, ack_ids = classify_messages(
        [raw(data)], {"SP"}, set(), datetime.now(timezone.utc)
    )
    assert rejected[0]["motivo"] == "json inválido"
    assert rejected[0]["payload"] == data.decode("utf-8", errors="replace")
    assert ack_ids == ["ack-1"]


def test_classify_deduplicates_within_batch_and_known_ids(event):
    messages = [raw(event, "a"), raw(event, "b"), raw({**event, "event_id": "known"}, "c")]
    accepted, rejected, duplicates, ack_ids = classify_messages(
        messages, {"SP"}, {"known"}, datetime.now(timezone.utc)
    )
    assert [row["event_id"] for row in accepted] == ["event-1"]
    assert rejected == []
    assert duplicates == ["event-1", "known"]
    assert ack_ids == ["a", "b", "c"]


class FakeSubscriber:
    def __init__(self, batches):
        self.batches = iter(batches)
        self.calls = []

    def pull(self, request, timeout):
        self.calls.append((request, timeout))
        result = next(self.batches)
        if isinstance(result, Exception):
            raise result
        return SimpleNamespace(received_messages=result)


def received(ack_id):
    return SimpleNamespace(
        ack_id=ack_id,
        message=SimpleNamespace(
            data=b"{}", publish_time=datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)
        ),
    )


def test_pull_all_reads_multiple_batches_until_empty():
    subscriber = FakeSubscriber([[received("a")], [received("b")], []])
    messages = pull_all(subscriber, "sub", batch_size=2)
    assert [message["ack_id"] for message in messages] == ["a", "b"]
    assert [message["publish_time"] for message in messages] == [
        datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)
    ] * 2
    assert len(subscriber.calls) == 3
    assert subscriber.calls[0][0] == {"subscription": "sub", "max_messages": 2}


def test_pull_all_treats_deadline_as_empty():
    subscriber = FakeSubscriber([[received("a")], DeadlineExceeded("timeout")])
    assert [message["ack_id"] for message in pull_all(subscriber, "sub")] == ["a"]


class FakeBlob:
    def __init__(self, name, data=b""):
        self.name = name
        self.data = data

    def upload_from_file(self, file, content_type):
        self.data = file.read()

    def download_as_bytes(self):
        return self.data


class FakeStorage:
    def __init__(self):
        self.blobs = {}

    def list_blobs(self, bucket, prefix, max_results=None):
        matches = (blob for name, blob in self.blobs.items() if name.startswith(prefix))
        return list(matches)[:max_results] if max_results else list(matches)

    def bucket(self, bucket):
        return self

    def blob(self, name):
        return self.blobs.setdefault(name, FakeBlob(name))


def test_write_parquet_skips_empty_rows():
    storage = FakeStorage()
    write_parquet(storage, "bucket", "bronze/eventos_uf/run_id=1/", [])
    assert storage.blobs == {}


def test_write_parquet_refuses_existing_prefix():
    storage = FakeStorage()
    storage.blob("bronze/eventos_uf/run_id=1/existing.parquet")
    with pytest.raises(FileExistsError):
        write_parquet(storage, "bucket", "bronze/eventos_uf/run_id=1/", [{"event_id": "x"}])


def test_write_parquet_and_load_known_ids():
    storage = FakeStorage()
    assert load_known_event_ids(storage, "bucket") == set()
    write_parquet(
        storage, "bucket", "bronze/eventos_uf/run_id=1/", [{"event_id": "x", "other": 1}]
    )
    assert load_known_event_ids(storage, "bucket") == {"x"}
