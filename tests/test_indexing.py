from datetime import datetime, timezone
import uuid
from sqlalchemy.sql import select

from app.db.models import Event

async def test_event_indexed(client, db_session):
    event = {
        "event_id": str(uuid.uuid4()),
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "user_id": 42,
        "event_type": "purchase",
        "properties": {"price": 100}
    }

    await client.post("api/events/", json=[event])

    # перевіряємо збереження
    result = await db_session.execute(select(Event).where(Event.event_type == "purchase"))
    rows = result.scalars().all()
    assert len(rows) == 1
    assert rows[0].user_id == 42
