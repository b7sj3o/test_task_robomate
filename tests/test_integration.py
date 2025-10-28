from datetime import datetime, timedelta, timezone
import uuid


async def test_ingest_and_stats(client):
    base_time = datetime.now(timezone.utc)
    events = [
        {"event_id": str(uuid.uuid4()), "occurred_at": base_time.isoformat(), "user_id": 1, "event_type": "login", "properties": {}},
        {"event_id": str(uuid.uuid4()), "occurred_at": (base_time + timedelta(days=1)).isoformat(), "user_id": 2, "event_type": "purchase", "properties": {}},
    ]
    res = await client.post("api/events/", json=events)
    assert res.status_code == 201

    stats = await client.get(f"api/stats/dau?from={base_time.date()}&to={(base_time + timedelta(days=1)).date()}")
    assert stats.status_code == 200
    data = stats.json()
    assert isinstance(data, list)
    assert all("date" in d and "dau" in d for d in data)
