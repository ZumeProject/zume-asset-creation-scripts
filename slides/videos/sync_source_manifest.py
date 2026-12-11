#!/usr/bin/env python3
"""Copy build/{lang}/videos/SOURCE.json into tracked manifest/videos/{lang}.json.

The downloaders already write the tracked copy. Use this to seed it from an
existing download (or after hand-correcting SOURCE.json), then commit the file.

    python3 slides/videos/sync_source_manifest.py --lang ru
    python3 slides/videos/sync_source_manifest.py --all
    python3 slides/videos/sync_source_manifest.py --all --build-root /path/to/checkout/build

No network and no credentials: this only rewrites JSON without absolute paths.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vimeo_folder import (  # noqa: E402
    PROVENANCE_NAME,
    REPO_ROOT,
    load_provenance,
    write_committed_source,
)


def sync_one(lang: str, build_root: Path, repo_root: Path) -> Path | None:
    video_dir = build_root / lang / "videos"
    data = load_provenance(video_dir)
    if not data:
        print(f"skip {lang}: no readable {video_dir / PROVENANCE_NAME}", flush=True)
        return None
    data.setdefault("language_code", lang)
    path = write_committed_source(lang, data, repo_root)
    count = len(data.get("videos") or {})
    print(f"wrote {path.relative_to(repo_root)} ({count} videos)", flush=True)
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--lang", action="append", help="Language code (repeatable)")
    group.add_argument("--all", action="store_true", help="Every build/*/videos/SOURCE.json")
    parser.add_argument(
        "--build-root",
        type=Path,
        default=REPO_ROOT / "build",
        help="Where the working build/ tree lives (default: <repo>/build)",
    )
    args = parser.parse_args(argv)

    build_root = args.build_root.resolve()
    if args.all:
        langs = sorted(p.parent.parent.name for p in build_root.glob(f"*/videos/{PROVENANCE_NAME}"))
    else:
        langs = [code.strip().lower() for code in args.lang]
    if not langs:
        print(f"no SOURCE.json files under {build_root}", flush=True)
        return 1
    written = [sync_one(lang, build_root, REPO_ROOT) for lang in langs]
    return 0 if all(written) else 1


if __name__ == "__main__":
    raise SystemExit(main())
