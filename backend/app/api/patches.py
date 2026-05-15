from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.core.logging_config import get_logger
from app.core.card_status import CardStatusUpdater
from app.core.links import LinkValidator
from app.core.machine_notes import GeneratedMachineNote, MachineNoteGenerator
from app.core.models import BasicKnowledgeFrontmatter, PatchCandidate, PatchPreview
from app.core.patch_engine import PatchApplier, PatchPreviewer
from app.core.template_parser import parse_note
from app.core.vault_paths import VaultPaths

router = APIRouter(prefix="/patches", tags=["patches"])
logger = get_logger("api.patches")


class PatchPreviewRequest(BaseModel):
    vault_root: str
    patch: PatchCandidate


class ApplyPatchRequest(BaseModel):
    vault_root: str
    patch: PatchCandidate


class ApplyPatchResponse(BaseModel):
    applied: bool
    preview: PatchPreview
    written_text: str | None = None
    generated_machine_note: GeneratedMachineNote | None = None
    updated_card_status: str | None = None
    impacted_backlinks: list[dict[str, str | None]] = Field(default_factory=list)


@router.post("/preview", response_model=PatchPreview)
async def preview_patch_endpoint(request: PatchPreviewRequest) -> PatchPreview:
    logger.info(
        "patch preview requested | op=%s | target_note=%s | vault_root=%s",
        request.patch.op,
        request.patch.target_note,
        request.vault_root,
    )
    previewer = PatchPreviewer(VaultPaths(Path(request.vault_root)))
    preview = previewer.preview(request.patch)
    logger.info(
        "patch preview completed | target_note=%s | conflict=%s",
        request.patch.target_note,
        preview.conflict,
    )
    return preview


@router.post("/apply", response_model=ApplyPatchResponse)
async def apply_patch_endpoint(request: ApplyPatchRequest) -> ApplyPatchResponse:
    logger.info(
        "patch apply requested | op=%s | target_note=%s | vault_root=%s",
        request.patch.op,
        request.patch.target_note,
        request.vault_root,
    )
    vault_paths = VaultPaths(Path(request.vault_root))
    previewer = PatchPreviewer(vault_paths)
    preview = previewer.preview(request.patch)
    applier = PatchApplier()
    if preview.conflict:
        logger.warning(
            "patch apply blocked by conflict | target_note=%s | reason=%s",
            request.patch.target_note,
            preview.conflict_reason,
        )
        return ApplyPatchResponse(applied=False, preview=preview)

    written_path = applier.apply(preview)
    written_text = written_path.read_text(encoding="utf-8")

    generated_machine_note = None
    updated_card_status = None
    impacted_backlinks: list[dict[str, str | None]] = []
    try:
        parsed = parse_note(written_text)
        generated_machine_note = MachineNoteGenerator().generate(
            parsed_note=parsed,
            human_note_path=request.patch.target_note,
        )
        if isinstance(parsed.frontmatter, BasicKnowledgeFrontmatter):
            updated_frontmatter = CardStatusUpdater().mark_basic_note_changed(parsed.frontmatter)
            updated_card_status = updated_frontmatter.card_status
            note_name = parsed.frontmatter.title or Path(request.patch.target_note).stem
            impacted_backlinks = [
                {
                    "source_note": match.source_note,
                    "note": match.link.note,
                    "section": match.link.section,
                    "alias": match.link.alias,
                }
                for match in LinkValidator(vault_paths).find_backlinks_for_note(note_name)
            ]
    except Exception:
        logger.exception(
            "post-apply enrichment failed | target_note=%s | written_path=%s",
            request.patch.target_note,
            written_path,
        )
        generated_machine_note = None
        updated_card_status = None
        impacted_backlinks = []

    logger.info(
        "patch apply completed | target_note=%s | generated_machine_note=%s | backlinks=%s",
        request.patch.target_note,
        generated_machine_note is not None,
        len(impacted_backlinks),
    )

    return ApplyPatchResponse(
        applied=True,
        preview=preview,
        written_text=written_text,
        generated_machine_note=generated_machine_note,
        updated_card_status=updated_card_status,
        impacted_backlinks=impacted_backlinks,
    )
