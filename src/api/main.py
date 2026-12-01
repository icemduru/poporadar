"""FastAPI application entrypoint for PöpöRadar."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import alerts, health, meter, methodology, pathogens, regions
from src.config import settings

app = FastAPI(
    title="PöpöRadar API",
    version="0.1-alpha",
    description=(
        "Open-source bilingual public health surveillance API for Finland. "
        "Data sources: THL & Finnish Meteorological Institute (FMI), CC-BY-4.0."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api/v1")
app.include_router(meter.router, prefix="/api/v1")
app.include_router(regions.router, prefix="/api/v1")
app.include_router(pathogens.router, prefix="/api/v1")
app.include_router(alerts.router, prefix="/api/v1")
app.include_router(methodology.router, prefix="/api/v1")


@app.get("/", tags=["Root"])
def read_root() -> dict[str, str]:
    """Quick navigation links for the PöpöRadar API."""
    return {
        "name": "PöpöRadar API",
        "docs": "/docs",
        "health": "/api/v1/health",
        "meter": "/api/v1/meter",
        "regions": "/api/v1/regions",
        "pathogens": "/api/v1/pathogens",
        "alerts": "/api/v1/alerts",
        "methodology": "/api/v1/methodology",
    }
