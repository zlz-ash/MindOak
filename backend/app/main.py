from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.buffer import router as buffer_router
from app.api.ingest import router as ingest_router
from app.api.notes import router as notes_router
from app.api.patches import router as patches_router
from app.api.settings import router as settings_router
from app.api.vault_map import router as vault_map_router
from app.core.logging_config import configure_logging, get_logger

configure_logging()
logger = get_logger("main")
app = FastAPI(title="Ash Backend")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:4010",
        "http://localhost:4010",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(ingest_router)
app.include_router(notes_router)
app.include_router(patches_router)
app.include_router(settings_router)
app.include_router(buffer_router)
app.include_router(vault_map_router)


@app.get("/health")
async def health_check() -> dict[str, str]:
    logger.info("health check requested")
    return {"status": "ok"}
