"""Read and write the language pack status table.

The table lives at ``build/language-status.md`` and has columns
``code``, ``language``, ``built``, and ``uploaded``. Empty cells stay
empty strings.
"""

from __future__ import annotations

import re
from pathlib import Path

from .paths import language_status_path

COLUMNS = ("code", "language", "built", "uploaded")

_ROW_SPLIT = re.compile(r"(?<!\\)\|")
_SEPARATOR = re.compile(r"^:?-{3,}:?$")


def parse_language_status(text: str) -> list[dict[str, str]]:
    """Parse a markdown table. Blank cells become empty strings."""
    parsed_rows: list[list[str]] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if not line.startswith("|"):
            raise ValueError(f"language status line is not a table row: {line}")
        parsed_rows.append(_split_row(line))
    if not parsed_rows:
        return []
    header = parsed_rows[0]
    if tuple(header) != COLUMNS:
        raise ValueError(
            "language status columns must be "
            + ", ".join(COLUMNS)
            + "; got "
            + ", ".join(header)
        )
    data = parsed_rows[1:]
    if data and all(_SEPARATOR.match(cell) for cell in data[0]):
        data = data[1:]
    rows: list[dict[str, str]] = []
    for cells in data:
        if len(cells) != len(COLUMNS):
            raise ValueError(
                f"language status row has {len(cells)} cells; expected {len(COLUMNS)}"
            )
        rows.append(dict(zip(COLUMNS, cells, strict=True)))
    return rows


def render_language_status(rows: list[dict[str, str]]) -> str:
    """Render rows as a markdown table. Missing keys are blank cells."""
    lines = [
        "| " + " | ".join(COLUMNS) + " |",
        "| " + " | ".join("---" for _ in COLUMNS) + " |",
    ]
    for row in rows:
        cells = [_escape_cell(row.get(column, "")) for column in COLUMNS]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def read_language_status(
    path: Path | None = None,
    *,
    root: Path | None = None,
) -> list[dict[str, str]]:
    """Read the status table. A missing file is an empty list."""
    target = path or language_status_path(root)
    if not target.is_file():
        return []
    return parse_language_status(target.read_text(encoding="utf-8"))


def write_language_status(
    rows: list[dict[str, str]],
    path: Path | None = None,
    *,
    root: Path | None = None,
) -> Path:
    """Write the status table. Does not add or drop rows."""
    target = path or language_status_path(root)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_language_status(rows), encoding="utf-8")
    return target


def _split_row(line: str) -> list[str]:
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    return [_unescape_cell(part.strip()) for part in _ROW_SPLIT.split(body)]


def _unescape_cell(value: str) -> str:
    return value.replace("\\|", "|")


def _escape_cell(value: str) -> str:
    text = str(value).replace("\r", " ").replace("\n", " ").strip()
    return text.replace("|", "\\|")
