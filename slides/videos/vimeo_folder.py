"""Canonical Vimeo folder IDs and provenance helpers for training MP4s."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
VIMEO_FOLDERS_JSON = REPO_ROOT / "slide-builder" / "parts" / "vimeo-folders.json"

# https://vimeo.com/user/75461893/folder/21862752
EN_VIMEO_USER_ID = "75461893"
EN_VIMEO_FOLDER_ID = "21862752"
EN_VIMEO_FOLDER_URL = (
    f"https://vimeo.com/user/{EN_VIMEO_USER_ID}/folder/{EN_VIMEO_FOLDER_ID}"
)
PROVENANCE_NAME = "SOURCE.json"


def folder_id_for_language(language_code: str = "en") -> tuple[str, str]:
    """Return (folder_id, display_name) from slide-builder/parts/vimeo-folders.json."""
    data = json.loads(VIMEO_FOLDERS_JSON.read_text(encoding="utf-8"))
    languages = data.get("languages") or []
    code = language_code.lower()
    for language in languages:
        if str(language.get("language_code", "")).lower() == code:
            folder_id = str(language["folder_id"])
            name = str(language.get("name") or folder_id)
            return folder_id, name
    raise KeyError(f"No Vimeo folder for language_code={language_code!r} in {VIMEO_FOLDERS_JSON}")


def assert_en_folder_id() -> str:
    """Ensure the checked-in EN mapping still points at folder 21862752."""
    folder_id, _name = folder_id_for_language("en")
    if folder_id != EN_VIMEO_FOLDER_ID:
        raise RuntimeError(
            f"EN Vimeo folder_id is {folder_id!r}, expected {EN_VIMEO_FOLDER_ID!r} "
            f"({EN_VIMEO_FOLDER_URL})"
        )
    return folder_id


def numeric_id_from_title(title: str) -> int | None:
    """Extract the training video number from a Vimeo title.

    Supports titles like ``(01) God Uses…``, ``01_God…``, ``1. God…``, ``1 God…``.
    """
    text = (title or "").strip()
    if not text:
        return None
    match = re.match(r"^\((\d+)\)", text)
    if match:
        return int(match.group(1))
    match = re.match(r"^(\d+)\s*[_\-.\s]", text)
    if match:
        return int(match.group(1))
    match = re.match(r"^(\d+)$", text)
    if match:
        return int(match.group(1))
    match = re.search(r"(\d+)", text)
    if match:
        return int(match.group(1))
    return None


def provenance_path(video_dir: Path) -> Path:
    return Path(video_dir) / PROVENANCE_NAME


def load_provenance(video_dir: Path) -> dict[str, Any] | None:
    path = provenance_path(video_dir)
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def provenance_matches_folder(
    video_dir: Path,
    *,
    folder_id: str = EN_VIMEO_FOLDER_ID,
) -> bool:
    data = load_provenance(video_dir)
    if not data:
        return False
    return str(data.get("folder_id") or "") == str(folder_id)


def write_provenance(video_dir: Path, payload: dict[str, Any]) -> Path:
    video_dir.mkdir(parents=True, exist_ok=True)
    path = provenance_path(video_dir)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


# --- Committed provenance (survives deleting build/) -------------------------
#
# build/{lang}/videos/SOURCE.json is a working copy next to the MP4s and is
# gitignored. The tracked copy lives at manifest/videos/{lang}.json with
# machine-specific absolute paths removed, so the exact Vimeo id behind every
# training number is kept in git and re-downloads can pin to it.

COMMITTED_SOURCES_DIR = REPO_ROOT / "manifest" / "videos"
# Per-run fields that only describe one machine's download, not the source.
_MACHINE_VIDEO_FIELDS = ("path", "status")


def committed_source_path(language_code: str, root: Path | None = None) -> Path:
    base = (Path(root) / "manifest" / "videos") if root else COMMITTED_SOURCES_DIR
    return base / f"{language_code.strip().lower()}.json"


def sanitize_provenance(payload: dict[str, Any]) -> dict[str, Any]:
    """Return a repo-safe copy: drop absolute paths / per-run status, keep ids."""
    clean: dict[str, Any] = {}
    for key, value in payload.items():
        if key == "videos" and isinstance(value, dict):
            videos: dict[str, Any] = {}
            for number, entry in value.items():
                if not isinstance(entry, dict):
                    continue
                item = {k: v for k, v in entry.items() if k not in _MACHINE_VIDEO_FIELDS}
                item["file"] = f"{number}.mp4"
                if entry.get("status") == "aliased":
                    item["aliased"] = True
                videos[str(number)] = item
            clean["videos"] = videos
        elif key == "aliases" and isinstance(value, dict):
            clean["aliases"] = {
                str(k): {
                    ak: av for ak, av in (v or {}).items() if ak not in _MACHINE_VIDEO_FIELDS
                }
                for k, v in value.items()
            }
        else:
            clean[key] = value
    return clean


def load_committed_source(
    language_code: str, root: Path | None = None
) -> dict[str, Any] | None:
    path = committed_source_path(language_code, root)
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def write_committed_source(
    language_code: str, payload: dict[str, Any], root: Path | None = None
) -> Path:
    path = committed_source_path(language_code, root)
    path.parent.mkdir(parents=True, exist_ok=True)
    clean = sanitize_provenance(payload)
    path.write_text(
        json.dumps(clean, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return path


def pick_one_per_number(
    videos: list[dict[str, Any]],
    *,
    pinned: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Keep one Vimeo upload per training number.

    Folders can hold an old and a new upload with the same number (e.g. ru 2020
    vs 2025). Downloading both raced on ``{n}.mp4`` and let SOURCE record the
    other id. Preference: the committed (pinned) vimeo_id, else the newest
    ``created_time``. Returns (chosen videos, human-readable notes).
    """
    pinned_ids = {
        str(k): str((v or {}).get("vimeo_id") or "")
        for k, v in ((pinned or {}).get("videos") or {}).items()
    }
    groups: dict[str, list[dict[str, Any]]] = {}
    passthrough: list[dict[str, Any]] = []
    for video in videos:
        number = numeric_id_from_title(str(video.get("name") or ""))
        if number is None:
            passthrough.append(video)
            continue
        groups.setdefault(str(number), []).append(video)

    chosen: list[dict[str, Any]] = []
    notes: list[str] = []
    for number, group in groups.items():
        if len(group) == 1:
            chosen.append(group[0])
            continue
        want = pinned_ids.get(number)
        pick = next((v for v in group if str(v.get("id")) == want), None)
        how = "pinned by manifest/videos"
        if pick is None:
            pick = max(group, key=lambda v: str(v.get("created_time") or ""))
            how = "newest upload"
        others = ", ".join(str(v.get("id")) for v in group if v is not pick)
        notes.append(f"training {number}: using {pick.get('id')} ({how}); skipped {others}")
        chosen.append(pick)
    return chosen + passthrough, notes
