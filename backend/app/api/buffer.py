from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.core.knowledge_map import KnowledgeMapBuilder, ScopedKnowledgeMap
from app.core.logging_config import get_logger
from app.core.orchestrator import IngestOrchestrationResult, IngestOrchestrator
from app.core.pending_buffer import DEFAULT_BUFFER_PATH, PendingBufferItem, PendingBufferStore, PendingStatus
from app.core.review_scope import ReviewScope
from app.core.runtime_settings import DEFAULT_SETTINGS_PATH, RuntimeSettingsStore
from app.core.source_models import SourceInput, SourceKind

router = APIRouter(prefix="/buffer", tags=["buffer"])
logger = get_logger("api.buffer")
buffer_store = PendingBufferStore(DEFAULT_BUFFER_PATH)
settings_store = RuntimeSettingsStore(DEFAULT_SETTINGS_PATH)


class CreatePendingItemRequest(BaseModel):
    source_kind: str
    raw_content: str
    source_title: str = ""
    source_url: str | None = None
    source_author: str | None = None


class UpdatePendingStatusRequest(BaseModel):
    status: PendingStatus


class ReviewPlanRequest(BaseModel):
    scope: ReviewScope
    vault_root: str | None = None


class ReviewPlanResponse(BaseModel):
    pending_item: PendingBufferItem
    scoped_map: ScopedKnowledgeMap
    planned_result: IngestOrchestrationResult


@router.get("/items", response_model=list[PendingBufferItem])
async def list_buffer_items_endpoint(status: PendingStatus | None = None) -> list[PendingBufferItem]:
    items = buffer_store.list_items(status)
    logger.info("buffer list requested | status=%s | count=%s", status, len(items))
    return items


@router.post("/items", response_model=PendingBufferItem)
async def create_buffer_item_endpoint(request: CreatePendingItemRequest) -> PendingBufferItem:
    item = buffer_store.create_item(
        source_kind=SourceKind(request.source_kind),
        raw_content=request.raw_content,
        source_title=request.source_title,
        source_url=request.source_url,
        source_author=request.source_author,
    )
    logger.info("buffer item created | item_id=%s | status=%s", item.id, item.status)
    return item


@router.get("/items/{item_id}", response_model=PendingBufferItem)
async def get_buffer_item_endpoint(item_id: str) -> PendingBufferItem:
    try:
        item = buffer_store.get_item(item_id)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=f"Unknown pending item: {item_id}") from error
    logger.info("buffer item loaded | item_id=%s | status=%s", item.id, item.status)
    return item


@router.put("/items/{item_id}/status", response_model=PendingBufferItem)
async def update_buffer_item_status_endpoint(
    item_id: str, request: UpdatePendingStatusRequest
) -> PendingBufferItem:
    try:
        item = buffer_store.update_item(item_id, status=request.status)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=f"Unknown pending item: {item_id}") from error
    logger.info("buffer item status updated | item_id=%s | status=%s", item.id, item.status)
    return item


@router.post("/items/{item_id}/plan", response_model=ReviewPlanResponse)
async def plan_buffer_item_endpoint(item_id: str, request: ReviewPlanRequest) -> ReviewPlanResponse:
    try:
        item = buffer_store.get_item(item_id)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=f"Unknown pending item: {item_id}") from error

    vault_root = request.vault_root or settings_store.load().vault_root
    vault_path = Path(vault_root)
    scoped_map = KnowledgeMapBuilder().build(vault_path, request.scope)
    source_input = SourceInput(
        kind=item.source_kind,
        title=item.source_title,
        text=item.raw_content,
        url=item.source_url,
        source_author=item.source_author,
    )
    planned_result = IngestOrchestrator().orchestrate(
        source_input=source_input,
        current_topic_map=request.scope.path if request.scope.type.value == "topic_map" else None,
        machine_notes=scoped_map.notes,
        vault_root=vault_root,
    )

    patch = planned_result.patch_suggestion.patches[0] if planned_result.patch_suggestion.patches else None
    updated_item = buffer_store.update_item(
        item_id,
        status=PendingStatus.REVIEWED,
        selection_scope=request.scope,
        ai_title=planned_result.extraction.generated_title or "",
        suggested_action=patch.op if patch else "",
        target_note=patch.target_note if patch else "",
        review_snapshot={
            "patch_count": len(planned_result.patch_suggestion.patches),
            "summary": planned_result.extraction.summary,
        },
    )
    logger.info(
        "buffer item planned | item_id=%s | scope_type=%s | scoped_notes=%s | patch_count=%s",
        item_id,
        request.scope.type,
        len(scoped_map.notes),
        len(planned_result.patch_suggestion.patches),
    )
    return ReviewPlanResponse(
        pending_item=updated_item,
        scoped_map=scoped_map,
        planned_result=planned_result,
    )
