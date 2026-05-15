from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.core.knowledge_map import KnowledgeMapBuilder, ScopedKnowledgeMap
from app.core.logging_config import get_logger
from app.core.review_scope import ReviewScope
from app.core.runtime_settings import DEFAULT_SETTINGS_PATH, RuntimeSettingsStore
from app.core.vault_tree import VaultTreeBuilder, VaultTreeNode

router = APIRouter(prefix="/vault-map", tags=["vault-map"])
logger = get_logger("api.vault_map")
settings_store = RuntimeSettingsStore(DEFAULT_SETTINGS_PATH)


class ScopedMapRequest(BaseModel):
    vault_root: str | None = None
    scope: ReviewScope


@router.get("/tree", response_model=VaultTreeNode)
async def get_vault_tree_endpoint(vault_root: str | None = None) -> VaultTreeNode:
    resolved_vault_root = vault_root or settings_store.load().vault_root
    vault_path = Path(resolved_vault_root)
    if not vault_path.exists() or not vault_path.is_dir():
        raise HTTPException(status_code=400, detail=f"Vault root is invalid: {resolved_vault_root}")
    tree = VaultTreeBuilder().build(vault_path)
    logger.info("vault tree built | vault_root=%s", resolved_vault_root)
    return tree


@router.post("/scoped", response_model=ScopedKnowledgeMap)
async def get_scoped_map_endpoint(request: ScopedMapRequest) -> ScopedKnowledgeMap:
    resolved_vault_root = request.vault_root or settings_store.load().vault_root
    vault_path = Path(resolved_vault_root)
    if not vault_path.exists() or not vault_path.is_dir():
        raise HTTPException(status_code=400, detail=f"Vault root is invalid: {resolved_vault_root}")
    scoped_map = KnowledgeMapBuilder().build(vault_path, request.scope)
    logger.info(
        "scoped map built | vault_root=%s | scope_type=%s | scope_path=%s | notes=%s",
        resolved_vault_root,
        request.scope.type,
        request.scope.path,
        len(scoped_map.notes),
    )
    return scoped_map
