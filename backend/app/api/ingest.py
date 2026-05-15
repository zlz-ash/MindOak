from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.core.logging_config import get_logger
from app.core.machine_notes import GeneratedMachineNote
from app.core.orchestrator import IngestOrchestrationResult, IngestOrchestrator
from app.core.retrieval import RetrievedMachineNote
from app.core.source_models import SourceInput
from app.core.vault_knowledge_loader import VaultKnowledgeLoader

router = APIRouter(prefix="/ingest", tags=["ingest"])
logger = get_logger("api.ingest")


class IngestPreviewRequest(BaseModel):
    source_input: SourceInput
    current_topic_map: str | None = None
    machine_notes: list[GeneratedMachineNote] = Field(default_factory=list)
    vault_root: str | None = None


@router.post("/preview", response_model=IngestOrchestrationResult)
async def ingest_preview_endpoint(request: IngestPreviewRequest) -> IngestOrchestrationResult:
    machine_notes: list[GeneratedMachineNote | RetrievedMachineNote] = request.machine_notes
    if not machine_notes and request.vault_root:
        machine_notes = VaultKnowledgeLoader().load_basic_notes(Path(request.vault_root))
    logger.info(
        "ingest preview requested | kind=%s | title=%s | topic_map=%s | machine_notes=%s",
        request.source_input.kind,
        request.source_input.title,
        request.current_topic_map,
        len(machine_notes),
    )
    orchestrator = IngestOrchestrator()
    result = orchestrator.orchestrate(
        source_input=request.source_input,
        current_topic_map=request.current_topic_map,
        machine_notes=machine_notes,
        vault_root=request.vault_root,
    )
    logger.info(
        "ingest preview completed | normalized_chars=%s | patch_count=%s",
        len(result.normalized_text),
        len(result.patch_suggestion.patches),
    )
    return result
