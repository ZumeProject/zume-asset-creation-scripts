"""Language pack status is a markdown table with blank cells preserved."""

from pathlib import Path

import pytest
from zume_assets.language_status import (
    parse_language_status,
    read_language_status,
    render_language_status,
    write_language_status,
)
from zume_assets.paths import language_status_path

KNOWN_ROWS = [
    {"code": "de", "language": "German", "built": "built", "uploaded": "uploaded"},
    {"code": "fr", "language": "French", "built": "built", "uploaded": "uploaded"},
    {"code": "bho", "language": "Bhojpuri", "built": "built", "uploaded": ""},
    {"code": "bn", "language": "Bengali (India)", "built": "", "uploaded": ""},
]


def test_round_trip_keeps_blank_cells():
    text = render_language_status(KNOWN_ROWS)
    assert text.splitlines()[0] == "| code | language | built | uploaded |"
    rows = parse_language_status(text)
    assert rows == KNOWN_ROWS
    assert rows[2]["uploaded"] == ""
    assert rows[3]["built"] == ""
    assert rows[3]["uploaded"] == ""


def test_write_and_read_under_build(tmp_path: Path):
    path = write_language_status(KNOWN_ROWS, root=tmp_path)
    assert path == language_status_path(tmp_path)
    assert path == tmp_path / "build" / "language-status.md"
    assert read_language_status(root=tmp_path) == KNOWN_ROWS


def test_missing_file_is_empty(tmp_path: Path):
    assert read_language_status(root=tmp_path) == []


def test_pipe_in_a_cell_round_trips():
    rows = [{"code": "x", "language": "A | B", "built": "", "uploaded": "uploaded"}]
    assert parse_language_status(render_language_status(rows)) == rows


def test_wrong_header_is_rejected():
    with pytest.raises(ValueError, match="columns"):
        parse_language_status("| code | language |\n| --- | --- |\n| de | German |\n")


def test_tracked_sources_do_not_name_the_old_status_file():
    needle = "language-status" + ".csv"
    root = Path(__file__).resolve().parents[1]
    skip = {".git", "build", "output", ".venv", "venv", "__pycache__", ".pytest_cache"}
    hits: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file() or skip.intersection(path.parts):
            continue
        if path.suffix.lower() not in {".py", ".md", ".json", ".yml", ".yaml", ".toml", ".txt"}:
            continue
        if needle in path.read_text(encoding="utf-8", errors="replace"):
            hits.append(str(path.relative_to(root)))
    assert hits == []
