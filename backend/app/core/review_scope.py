from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel

from app.core.retrieval import RetrievedMachineNote


class ReviewScopeType(StrEnum):
    FOLDER = "folder"
    TOPIC_MAP = "topic_map"
    NOTE = "note"


class ReviewScope(BaseModel):
    type: ReviewScopeType
    path: str


class ReviewScopeResolver:
    def filter_notes(
        self,
        machine_notes: list[RetrievedMachineNote],
        scope: ReviewScope,
    ) -> list[RetrievedMachineNote]:
        if scope.type == ReviewScopeType.FOLDER:
            return [
                note
                for note in machine_notes
                if note.human_note_path and note.human_note_path.startswith(scope.path.rstrip("/"))
            ]

        if scope.type == ReviewScopeType.NOTE:
            selected = next(
                (
                    note
                    for note in machine_notes
                    if note.human_note_path == scope.path or note.canonical_title == scope.path
                ),
                None,
            )
            if not selected:
                return []
            related_titles = {selected.canonical_title, *selected.related_notes}
            return [
                note
                for note in machine_notes
                if note.canonical_title in related_titles or note.human_note_path == scope.path
            ]

        if scope.type == ReviewScopeType.TOPIC_MAP:
            return [note for note in machine_notes if scope.path in note.topic_maps]

        return []
