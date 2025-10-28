import uuid
from datetime import datetime, timezone


async def test_idempotent_insert(client):
    event = {
        "event_id": str(uuid.uuid4()),
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "user_id": 1,
        "event_type": "login",
        "properties": {"os": "linux"}
    }

    # перше додавання
    res1 = await client.post("api/events/", json=[event])
    assert res1.status_code == 201

    # повторне додавання з тим самим event_id
    res2 = await client.post("api/events/", json=[event])
    assert res2.status_code == 201  # не має кидати помилку
