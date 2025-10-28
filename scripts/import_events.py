import csv
import json
import uuid
import asyncio
from datetime import datetime
from argparse import ArgumentParser

from sqlalchemy.dialects.postgresql import insert

from app.db.session import async_session
from app.db.models import Event
from app.core.config import settings


async def import_events(csv_file: str) -> None:
    async with async_session() as db:
        with open(csv_file, 'r', encoding='utf-8') as file:
            reader = csv.reader(file)
            next(reader)  # Пропускаємо шапку
            for i, row in enumerate(reader):
                stmt = (
                    insert(Event)
                    .values(
                        event_id=uuid.UUID(row[0]),
                        occurred_at=datetime.fromisoformat(row[1]),
                        user_id=int(row[2]),
                        event_type=row[3],
                        properties=json.loads(row[4])
                    )
                    .on_conflict_do_nothing(index_elements=["event_id"])
                )
                await db.execute(stmt)

                if (i + 1) % settings.batch_size == 0:
                    await db.commit()
                    
            print(f"Imported {i + 1} events from {csv_file}")
            # Залишок
            await db.commit()


if __name__ == "__main__":
    parser = ArgumentParser(description="Import events from a CSV file")
    parser.add_argument("csv_file", type=str, help="Path to CSV file")
    args = parser.parse_args()

    asyncio.run(import_events(args.csv_file))