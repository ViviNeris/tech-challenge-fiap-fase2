import json

from tc_alfabetizacao.streaming.publisher import publish_events


class FakeFuture:
    def __init__(self):
        self.waited = False

    def result(self):
        self.waited = True


class FakePublisher:
    def __init__(self):
        self.messages = []
        self.futures = []

    def publish(self, topic_path, data):
        self.messages.append((topic_path, data))
        future = FakeFuture()
        self.futures.append(future)
        return future


def test_publish_events_waits_for_all_futures():
    publisher = FakePublisher()
    events = [{"event_id": "a", "serie": "2º ano"}, {"event_id": "b", "serie": "2º ano"}]
    assert publish_events(publisher, "topic", events) == 2
    assert [json.loads(data.decode("utf-8")) for _, data in publisher.messages] == events
    assert all(topic == "topic" for topic, _ in publisher.messages)
    assert all(future.waited for future in publisher.futures)
