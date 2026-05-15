from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.core.logging_config import get_logger
from app.core.runtime_settings import DEFAULT_SETTINGS_PATH, RuntimeSettings, RuntimeSettingsStore

router = APIRouter(prefix="/settings", tags=["settings"])
store = RuntimeSettingsStore(DEFAULT_SETTINGS_PATH)
logger = get_logger("api.settings")


class UpdateVaultRootRequest(BaseModel):
    vault_root: str


@router.get("/vault-root", response_model=RuntimeSettings)
async def get_vault_root_endpoint() -> RuntimeSettings:
    settings = store.load()
    logger.info("vault root loaded | vault_root=%s", settings.vault_root)
    return settings


@router.put("/vault-root", response_model=RuntimeSettings)
async def update_vault_root_endpoint(request: UpdateVaultRootRequest) -> RuntimeSettings:
    try:
        settings = store.save_vault_root(request.vault_root)
        logger.info("vault root updated | vault_root=%s", settings.vault_root)
        return settings
    except ValueError as error:
        logger.warning("vault root update rejected | vault_root=%s | reason=%s", request.vault_root, error)
        raise HTTPException(status_code=400, detail=str(error)) from error
