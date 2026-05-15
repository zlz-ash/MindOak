from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.logging_config import get_logger
from app.core.models import ParsedNote
from app.core.template_parser import parse_note

router = APIRouter(prefix="/notes", tags=["notes"])
logger = get_logger("api.notes")


class ParseNoteRequest(BaseModel):
    markdown_text: str


@router.post("/parse", response_model=ParsedNote)
async def parse_note_endpoint(request: ParseNoteRequest) -> ParsedNote:
    logger.info("note parse requested | markdown_chars=%s", len(request.markdown_text))
    parsed_note = parse_note(request.markdown_text)
    logger.info(
        "note parse completed | note_kind=%s | sections=%s",
        parsed_note.frontmatter.note_kind,
        len(parsed_note.sections),
    )
    return parsed_note
