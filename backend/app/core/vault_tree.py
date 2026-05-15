from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

from app.core.template_parser import TemplateParseError, parse_note


class VaultTreeNode(BaseModel):
    path: str
    name: str
    kind: str
    title: str | None = None
    parent_path: str | None = None
    children: list["VaultTreeNode"] = Field(default_factory=list)


class VaultTreeBuilder:
    def build(self, vault_root: Path) -> VaultTreeNode:
        vault_root = vault_root.resolve()
        return self._build_node(vault_root, vault_root, None)

    def _build_node(self, root: Path, path: Path, parent_path: str | None) -> VaultTreeNode:
        relative_path = "." if path == root else path.relative_to(root).as_posix()
        if path.is_dir():
            children = [
                self._build_node(root, child, relative_path)
                for child in sorted(path.iterdir(), key=lambda item: (not item.is_dir(), item.name.casefold()))
                if not child.name.startswith(".")
            ]
            return VaultTreeNode(
                path=relative_path,
                name=path.name if path != root else root.name,
                kind="folder",
                parent_path=parent_path,
                children=children,
            )

        title = None
        kind = "file"
        if path.suffix.lower() == ".md":
            kind = self._classify_markdown(relative_path)
            try:
                parsed = parse_note(path.read_text(encoding="utf-8"))
                title = getattr(parsed.frontmatter, "title", None) or path.stem
            except (OSError, TemplateParseError):
                title = path.stem

        return VaultTreeNode(
            path=relative_path,
            name=path.name,
            kind=kind,
            title=title,
            parent_path=parent_path,
        )

    def _classify_markdown(self, relative_path: str) -> str:
        if relative_path.startswith("Knowledge/Tech/") and "/基础知识类/" in relative_path:
            return "tech_fundamental"
        if relative_path.startswith("Knowledge/Tech/") and "/架构类/" in relative_path:
            return "tech_architecture"
        if relative_path.startswith("Knowledge/Tech/") and "/设计理念类/" in relative_path:
            return "tech_design_principle"
        if relative_path.startswith("Knowledge/Basic/"):
            return "basic_knowledge"
        if relative_path.startswith("Knowledge/Reasoning/"):
            return "reasoning_knowledge"
        if relative_path.startswith("MOCs/"):
            return "topic_map"
        if relative_path.startswith("Cards/"):
            return "card"
        if relative_path.startswith("Machine/"):
            return "machine"
        if relative_path.startswith("Books/"):
            return "reading"
        if relative_path.startswith("Sources/"):
            return "source"
        return "markdown"
