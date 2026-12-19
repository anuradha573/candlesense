import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes import router
from backend.app.core.config import API_VERSION, CORS_ORIGINS, setup_logging
from backend.app.db.database import init_db

setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db_backend = init_db()
    logger.info("AI CandleSense API v%s ready (db=%s, cors=%s)", API_VERSION, db_backend, CORS_ORIGINS)
    yield


app = FastAPI(
    title="AI CandleSense API",
    description="Candlestick Pattern Recognition, Feature Engineering & ML Market Direction API.",
    version=API_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
