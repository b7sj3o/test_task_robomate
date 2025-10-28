from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette_exporter import handle_metrics, PrometheusMiddleware

from app.db.session import create_db
from app.routes import (
    events_router,
    stats_router,
    auth_router
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_db()
    yield
    
app = FastAPI(lifespan=lifespan)

app.include_router(events_router, prefix="/api/events", tags=["events"])
app.include_router(stats_router, prefix="/api/stats", tags=["stats"])
app.include_router(auth_router, prefix="/api/auth", tags=["auth"])


# Add Prometheus middleware and metrics route for monitoring
app.add_middleware(PrometheusMiddleware)
app.add_route("/metrics", handle_metrics)