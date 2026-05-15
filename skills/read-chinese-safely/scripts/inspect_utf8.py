from __future__ import annotations

import argparse
import json
from pathlib import Path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Inspect Chinese text files safely with UTF-8 decoding."
    )
    parser.add_argument("path", help="Path to the file to inspect.")
    parser.add_argument(
        "--find",
        help="Optional text to search for after UTF-8 decoding.",
    )
    parser.add_argument(
        "--show-escapes",
        action="store_true",
        help="Show unicode_escape output for each emitted line.",
    )
    parser.add_argument(
        "--max-lines",
        type=int,
        default=20,
        help="Maximum number of non-empty lines to emit. Default: 20.",
    )
    return parser


def iter_non_empty_lines(text: str, max_lines: int) -> list[tuple[int, str]]:
    lines: list[tuple[int, str]] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        if line.strip():
            lines.append((line_no, line))
        if len(lines) >= max_lines:
            break
    return lines


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    path = Path(args.path)
    if not path.exists():
        raise SystemExit(f"File does not exist: {path}")

    text = path.read_text(encoding="utf-8")
    non_empty_lines = iter_non_empty_lines(text, args.max_lines)
    contains = args.find in text if args.find else None

    payload: dict[str, object] = {
        "path": str(path.resolve()),
        "encoding": "utf-8",
        "characters": len(text),
        "find": args.find,
        "contains_find": contains,
        "preview": [],
        "matched_preview": [],
    }

    preview: list[dict[str, object]] = []
    matched_preview: list[dict[str, object]] = []
    for line_no, line in non_empty_lines:
        item: dict[str, object] = {
            "line": line_no,
            "text": line,
        }
        if args.show_escapes:
            item["unicode_escape"] = line.encode("unicode_escape").decode("ascii")
        preview.append(item)

    if args.find:
        for line_no, line in enumerate(text.splitlines(), start=1):
            if args.find in line:
                item = {
                    "line": line_no,
                    "text": line,
                }
                if args.show_escapes:
                    item["unicode_escape"] = line.encode("unicode_escape").decode(
                        "ascii"
                    )
                matched_preview.append(item)
                if len(matched_preview) >= args.max_lines:
                    break

    payload["preview"] = preview
    payload["matched_preview"] = matched_preview
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
