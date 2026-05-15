from __future__ import annotations

import hashlib
import shutil
import unittest
import uuid
from pathlib import Path

from app.core.models import PatchCandidate
from app.core.patch_engine import PatchApplier, PatchConflictError, PatchPreviewer
from app.core.vault_paths import VaultPaths


class PatchPreviewerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.vault_root = Path("D:/ash/backend/test-fixtures/vault")
        self.previewer = PatchPreviewer(VaultPaths(self.vault_root))

    def test_create_note_preview_returns_new_content(self) -> None:
        patch = PatchCandidate.model_validate(
            {
                "op": "create_note",
                "target_note": "Knowledge/Basic/New Note.md",
                "content": "# New Note",
                "reason": "create a new note",
            }
        )

        preview = self.previewer.preview(patch)

        self.assertFalse(preview.conflict)
        self.assertEqual(preview.after_text, "# New Note")
        self.assertIsNone(preview.before_text)

    def test_replace_note_preview_replaces_entire_existing_content(self) -> None:
        patch = PatchCandidate.model_validate(
            {
                "op": "replace_note",
                "target_note": "Knowledge/Basic/Cognitive Load.md",
                "content": "# Cognitive Load\n\nRewritten note body.",
                "reason": "rewrite whole note",
            }
        )

        preview = self.previewer.preview(patch)

        self.assertFalse(preview.conflict)
        self.assertIn("Rewritten note body.", preview.after_text)
        self.assertIn("Working memory is limited.", preview.before_text)

    def test_append_section_preview_appends_content(self) -> None:
        patch = PatchCandidate.model_validate(
            {
                "op": "append_section",
                "target_note": "Knowledge/Basic/Cognitive Load.md",
                "target_section": "Examples",
                "content": "- Solving math problems under time pressure.",
                "reason": "add another example",
            }
        )

        preview = self.previewer.preview(patch)

        self.assertFalse(preview.conflict)
        self.assertIn("- Reading a dense paper while distracted.", preview.after_text)
        self.assertIn("- Solving math problems under time pressure.", preview.after_text)

    def test_replace_section_preview_replaces_section_content(self) -> None:
        patch = PatchCandidate.model_validate(
            {
                "op": "replace_section",
                "target_note": "Knowledge/Basic/Cognitive Load.md",
                "target_section": "Explanation",
                "content": "Cognitive load shapes learning and task performance.",
                "reason": "tighten explanation",
            }
        )

        preview = self.previewer.preview(patch)

        self.assertFalse(preview.conflict)
        self.assertIn("Cognitive load shapes learning and task performance.", preview.after_text)
        self.assertNotIn(
            "Cognitive load affects how much information can be handled at once.",
            preview.after_text,
        )

    def test_delete_section_preview_removes_section(self) -> None:
        patch = PatchCandidate.model_validate(
            {
                "op": "delete_section",
                "target_note": "Knowledge/Basic/Cognitive Load.md",
                "target_section": "Examples",
                "reason": "remove examples section",
            }
        )

        preview = self.previewer.preview(patch)

        self.assertFalse(preview.conflict)
        self.assertNotIn("## Examples", preview.after_text)

    def test_missing_note_returns_conflict(self) -> None:
        patch = PatchCandidate.model_validate(
            {
                "op": "append_section",
                "target_note": "Knowledge/Basic/Missing Note.md",
                "target_section": "Examples",
                "content": "- Example",
                "reason": "missing note",
            }
        )

        preview = self.previewer.preview(patch)

        self.assertTrue(preview.conflict)
        self.assertEqual(preview.conflict_reason, PatchConflictError.TARGET_NOTE_MISSING)

    def test_missing_section_returns_conflict(self) -> None:
        patch = PatchCandidate.model_validate(
            {
                "op": "replace_section",
                "target_note": "Knowledge/Basic/Cognitive Load.md",
                "target_section": "Boundaries",
                "content": "New boundaries",
                "reason": "missing section",
            }
        )

        preview = self.previewer.preview(patch)

        self.assertTrue(preview.conflict)
        self.assertEqual(preview.conflict_reason, PatchConflictError.TARGET_SECTION_MISSING)

    def test_expected_hash_mismatch_returns_conflict(self) -> None:
        patch = PatchCandidate.model_validate(
            {
                "op": "replace_section",
                "target_note": "Knowledge/Basic/Cognitive Load.md",
                "target_section": "Explanation",
                "content": "Updated explanation",
                "reason": "guard against stale patch",
                "expected_hash": "wrong-hash",
            }
        )

        preview = self.previewer.preview(patch)

        self.assertTrue(preview.conflict)
        self.assertEqual(preview.conflict_reason, PatchConflictError.EXPECTED_HASH_MISMATCH)

    def test_expected_hash_match_allows_preview(self) -> None:
        section_body = (
            "Cognitive load affects how much information can be handled at once."
        )
        expected_hash = hashlib.sha256(section_body.encode("utf-8")).hexdigest()
        patch = PatchCandidate.model_validate(
            {
                "op": "replace_section",
                "target_note": "Knowledge/Basic/Cognitive Load.md",
                "target_section": "Explanation",
                "content": "Updated explanation",
                "reason": "guard against stale patch",
                "expected_hash": expected_hash,
            }
        )

        preview = self.previewer.preview(patch)

        self.assertFalse(preview.conflict)

    def test_preview_reports_missing_links_in_new_content(self) -> None:
        patch = PatchCandidate.model_validate(
            {
                "op": "append_section",
                "target_note": "Knowledge/Basic/Cognitive Load.md",
                "target_section": "Examples",
                "content": "- See [[Missing Note]] for more.",
                "reason": "add broken link example",
            }
        )

        preview = self.previewer.preview(patch)

        self.assertEqual([link["note"] for link in preview.missing_note_links], ["Missing Note"])


if __name__ == "__main__":
    unittest.main()


class PatchApplierTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture_root = Path("D:/ash/backend/test-fixtures/vault")
        self.work_root = Path(f"D:/ash/backend/test-work/{uuid.uuid4().hex}/vault")
        if self.work_root.exists():
            shutil.rmtree(self.work_root)
        shutil.copytree(self.fixture_root, self.work_root)
        self.previewer = PatchPreviewer(VaultPaths(self.work_root))
        self.applier = PatchApplier()

    def test_apply_preview_writes_updated_existing_note(self) -> None:
        patch = PatchCandidate.model_validate(
            {
                "op": "replace_section",
                "target_note": "Knowledge/Basic/Cognitive Load.md",
                "target_section": "Explanation",
                "content": "Updated explanation from approved patch.",
                "reason": "approved replacement",
            }
        )
        preview = self.previewer.preview(patch)

        result_path = self.applier.apply(preview)

        written = result_path.read_text(encoding="utf-8")
        self.assertIn("Updated explanation from approved patch.", written)

    def test_apply_preview_creates_new_note_and_parent_dirs(self) -> None:
        patch = PatchCandidate.model_validate(
            {
                "op": "create_note",
                "target_note": "Knowledge/Basic/New Folder/New Note.md",
                "content": "# New Note\n",
                "reason": "approved creation",
            }
        )
        preview = self.previewer.preview(patch)

        result_path = self.applier.apply(preview)

        self.assertTrue(result_path.exists())
        self.assertEqual(result_path.read_text(encoding="utf-8"), "# New Note\n")

    def test_apply_preview_replaces_existing_note(self) -> None:
        patch = PatchCandidate.model_validate(
            {
                "op": "replace_note",
                "target_note": "Knowledge/Basic/Cognitive Load.md",
                "content": "# Cognitive Load\n\nFully replaced note.",
                "reason": "approved rewrite",
            }
        )
        preview = self.previewer.preview(patch)

        result_path = self.applier.apply(preview)

        self.assertEqual(result_path.read_text(encoding="utf-8"), "# Cognitive Load\n\nFully replaced note.")

    def test_apply_preview_rejects_conflicted_preview(self) -> None:
        patch = PatchCandidate.model_validate(
            {
                "op": "replace_section",
                "target_note": "Knowledge/Basic/Cognitive Load.md",
                "target_section": "Missing",
                "content": "Nope",
                "reason": "conflicted replacement",
            }
        )
        preview = self.previewer.preview(patch)

        with self.assertRaises(ValueError):
            self.applier.apply(preview)
