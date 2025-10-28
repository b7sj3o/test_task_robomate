from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy.sql import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models import Event
from app.exceptions import AlreadyExistsError
from app.schemas import EventSchema
from app.core.loggers import api_logger


router = APIRouter()


# ! Інгест подій: POST /events приймає JSON-масив подій.
@router.post("/")
async def create_event(events_data: list[EventSchema], db: AsyncSession  = Depends(get_db)):
    api_logger.info(f"Called /api/events/ with data")
    for event_data in events_data:
        existing_event = await db.scalar(select(Event).where(Event.event_id == event_data.event_id))
        if existing_event is not None:
            # TODO: Можемо повернути події, які не були створені, або логувати
            continue

        db.add(Event(**event_data.model_dump()))

    await db.commit()

    # ! TODO Можна вертати інший статус і респонс, якщо не створилось жодної події
    api_logger.info("Events created successfully")
    return JSONResponse(
        content={"message": "Events created successfully"},
        status_code=status.HTTP_201_CREATED
    )