from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    alerts,
    auth,
    calculators,
    intelligence,
    market,
    mutual_funds,
    portfolio,
    reports,
    risk,
)
from app.core.config import get_settings
from app.core.database import init_db
from app.services.stock_provider import get_provider_status

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "AI-powered Indian Stock (NSE/BSE) & Mutual Fund Investment Research and Portfolio Decision-Support Platform. "
        "All prices and NAVs come strictly from verified external APIs — never fabricated."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(market.router)
app.include_router(mutual_funds.router)
app.include_router(calculators.router)
app.include_router(intelligence.router)
app.include_router(portfolio.router)
app.include_router(risk.router)
app.include_router(alerts.router)
app.include_router(reports.router)


@app.get("/")
def root():
    return {
        "app": settings.APP_NAME,
        "status": "ok",
        "docs": "/docs",
        "disclaimer": "Decision-support research platform only. Not SEBI-registered investment advice.",
    }


@app.get("/api/health")
def health():
    return {"status": "healthy", "providers": get_provider_status()}
