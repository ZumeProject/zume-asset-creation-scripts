# Training videos (Vimeo)

Folder IDs live in `slide-builder/parts/vimeo-folders.json`. Languages without a
map entry cannot download — run `python3 -m zume_assets prereqs --lang <lang>`
and ask Chris for a real folder id (never invent one). Known production:

| Lang | Folder | URL |
|---|---|---|
| `en` | `21862752` | https://vimeo.com/user/75461893/folder/21862752 |
| `es` | `269525` | https://vimeo.com/user/75461893/folder/269525 |
| `pus` | `29862924` | https://vimeo.com/user/75461893/folder/29862924 |

## Download

```bash
# Needs VIMEO_ACCESS_TOKEN or VIMEO_PERSONAL_ACCESS_TOKEN (+ client id/secret aliases) in env or repo .env
# Never print or commit those secrets.
pip install -r slide-builder/requirements.txt

# Any mapped language (writes build/{lang}/videos + SOURCE.json; gitignored)
python3 slides/videos/download_lang_vimeo.py --lang es
python3 slides/videos/download_lang_vimeo.py --lang en

# EN-only wrapper (same folder; kept for older docs/scripts)
python3 slides/videos/download_en_vimeo.py --out build/en/videos
```

Writes numbered `build/{lang}/videos/{id}.mp4` plus `SOURCE.json` provenance
(`source=vimeo`, `folder_id`, optional `language_code`). That directory is
gitignored (`build/`). With the default output directory the download also
writes the tracked copy `manifest/videos/{lang}.json` (no absolute paths) —
commit it. Review and prereqs read it first.

When a folder has two uploads with the same training number, the id in
`manifest/videos/{lang}.json` wins; with no committed record, the newest upload.

Seed the tracked copy from an existing download without the network:

```bash
python3 slides/videos/sync_source_manifest.py --lang ru
python3 slides/videos/sync_source_manifest.py --all
```

If the folder has `19` but not `20`, `download_lang_vimeo.py` aliases `20.mp4`
from `19.mp4` (Faithfulness / `t20_b`).

Production default is **Vimeo**, not GCS / `zume-file-mirror`. Do not silently
substitute mirror MP4s when rebuilding decks.

## Assemble after download

Capture packs link `videos/` at `build/{lang}/videos` (one copy per language). Then:

```bash
python3 slides/assemble-keynote/assemble_images_keynote.py --type 10 --lang es
python3 slides/assemble-keynote/embed_videos_choose.py --type 10 --lang es --promote
```
