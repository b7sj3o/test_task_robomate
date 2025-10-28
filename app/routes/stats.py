from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.sql import select, func, desc, cast
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.types import Date

from app.schemas import DAUStatsSchema, TopEventsStatsSchema, RetentionStatsSchema
from app.db.models import Event
from app.db.session import get_db
from app.core.loggers import api_logger


router = APIRouter()


# ! GET /stats/dau?from=YYYY-MM-DD&to=YYYY-MM-DD → кількість унікальних user_id по днях.
@router.get("/dau", response_model=list[DAUStatsSchema])
async def get_dau_stats(
    from_date: datetime = Query(..., alias="from"),
    to_date: datetime = Query(..., alias="to"),
    db: AsyncSession  = Depends(get_db)
):
    api_logger.info(f"Called /api/stats/dau?from={from_date}&to={to_date}")
    stmt = (
        select(
            func.date(Event.occurred_at).label("date"),
            func.count(func.distinct(Event.user_id)).label("dau"),
        )
        .where(Event.occurred_at >= from_date)
        .where(Event.occurred_at <= to_date+timedelta(days=1))
        .group_by(func.date(Event.occurred_at))
        .order_by(func.date(Event.occurred_at))
    )

    result = await db.execute(stmt)
    rows = result.all()

    return [DAUStatsSchema(date=row.date, dau=row.dau) for row in rows]


# ! GET /stats/top-events?from&to&limit=10 → топ event_type за кількістю.
@router.get("/top-events", response_model=list[TopEventsStatsSchema])
async def get_top_events(
    from_date: datetime = Query(..., alias="from"),
    to_date: datetime = Query(..., alias="to"),
    limit: int = Query(...),
    db: AsyncSession  = Depends(get_db)
):
    api_logger.info(f"Called /api/stats/top-events?from={from_date}&to={to_date}&limit={limit}")
    stmt = (
        select(
            Event.event_type,
            func.count().label("count")
        )
        .where(Event.occurred_at >= from_date)
        .where(Event.occurred_at <= to_date)
        .group_by(Event.event_type)
        .order_by(desc("count"))
        .limit(limit)
    )

    result = await db.execute(stmt)
    rows = result.all()

    return [TopEventsStatsSchema(event_type=row.event_type, count=row.count) for row in rows]
    

# ! GET /stats/retention?start_date=YYYY-MM-DD&windows=3 → простий когортний ретеншн
@router.get("/retention", response_model=list[RetentionStatsSchema])
async def get_retention(
    start_date: datetime,
    windows: int, # ! days
    db: AsyncSession  = Depends(get_db)
):
    api_logger.info(f"Called /api/stats/retention?start_date={start_date}&windows={windows}")
    # Отримання когорту
    stmt = (
        select(Event.user_id)
        .distinct()
        .where(cast(Event.occurred_at, Date) == start_date.date())
    )
    result = await db.execute(stmt)
    user_ids = [user_id[0] for user_id in result.all()]
    users_count = len(user_ids)

    retention = [{
        "day": 0,
        "date": start_date.date().isoformat(),
        "retained_users": users_count,
        "retention_rate": 1.0,
    }]

    # Розрахунок ретеншену
    for day in range(1, windows+1):
        current_date = start_date.date() + timedelta(days=day)
        stmt = (
            select(
                func.count(func.distinct(Event.user_id))
                )
            .where(cast(Event.occurred_at, Date) == current_date)
            .where(Event.user_id.in_(user_ids))
        )
        result = await db.execute(stmt)
        retained_users = result.scalar() or 0

        
        retention.append({
            "day": day,
            "date": current_date.isoformat(),
            "retained_users": retained_users,
            "retention_rate": round(retained_users / users_count, 3)
        })

    return [RetentionStatsSchema(
        day=row["day"],
        date=row["date"],
        retained_users=row["retained_users"],
        retention_rate=row["retention_rate"]
    ) for row in retention]