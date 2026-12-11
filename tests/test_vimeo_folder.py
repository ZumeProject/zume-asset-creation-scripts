"""Offline unit tests for Vimeo folder helpers."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "slides" / "videos"))
from vimeo_folder import (  # noqa: E402
    EN_VIMEO_FOLDER_ID,
    assert_en_folder_id,
    committed_source_path,
    folder_id_for_language,
    load_committed_source,
    numeric_id_from_title,
    pick_one_per_number,
    provenance_matches_folder,
    sanitize_provenance,
    write_committed_source,
    write_provenance,
)


class VimeoFolderTests(unittest.TestCase):
    def test_en_folder_id_is_21862752(self) -> None:
        folder_id, name = folder_id_for_language("en")
        self.assertEqual(folder_id, "21862752")
        self.assertEqual(assert_en_folder_id(), EN_VIMEO_FOLDER_ID)
        self.assertTrue(name)

    def test_pus_folder_id_is_29862924(self) -> None:
        folder_id, name = folder_id_for_language("pus")
        self.assertEqual(folder_id, "29862924")
        self.assertTrue(name)

    def test_numeric_id_from_title(self) -> None:
        self.assertEqual(numeric_id_from_title("(01) God Uses Ordinary People"), 1)
        self.assertEqual(numeric_id_from_title("01_God Uses Ordinary People"), 1)
        self.assertEqual(numeric_id_from_title("33. 3 Circles"), 33)
        self.assertEqual(numeric_id_from_title("70 Intro"), 70)
        self.assertIsNone(numeric_id_from_title(""))

    def test_provenance_matches_folder(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_provenance(
                root,
                {
                    "source": "vimeo",
                    "folder_id": EN_VIMEO_FOLDER_ID,
                    "videos": {"1": {"vimeo_id": "x"}},
                },
            )
            self.assertTrue(provenance_matches_folder(root))
            self.assertFalse(provenance_matches_folder(root, folder_id="999"))



class CommittedSourceTests(unittest.TestCase):
    PROVENANCE = {
        "source": "vimeo",
        "language_code": "ru",
        "folder_id": "269524",
        "aliases": {"20": {"from": "19", "reason": "t20_b", "path": "/abs/20.mp4"}},
        "videos": {
            "4": {
                "vimeo_id": "1164354825",
                "title": "04_ru",
                "bytes": 123,
                "quality": "hd",
                "path": "/Users/someone/repo/build/ru/videos/4.mp4",
                "status": "downloaded",
                "replaced_vimeo_id": "414228000",
            },
            "20": {"vimeo_id": "414255067", "path": "/abs/20.mp4", "status": "aliased"},
        },
    }

    def test_sanitize_drops_machine_paths_keeps_ids(self) -> None:
        clean = sanitize_provenance(self.PROVENANCE)
        four = clean["videos"]["4"]
        self.assertNotIn("path", four)
        self.assertNotIn("status", four)
        self.assertEqual(four["file"], "4.mp4")
        self.assertEqual(four["vimeo_id"], "1164354825")
        self.assertEqual(four["replaced_vimeo_id"], "414228000")
        self.assertTrue(clean["videos"]["20"]["aliased"])
        self.assertNotIn("path", clean["aliases"]["20"])
        self.assertEqual(clean["aliases"]["20"]["from"], "19")
        self.assertEqual(clean["folder_id"], "269524")

    def test_write_and_load_committed_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = write_committed_source("RU", self.PROVENANCE, root)
            self.assertEqual(path, root / "manifest" / "videos" / "ru.json")
            self.assertEqual(committed_source_path("ru", root), path)
            self.assertNotIn("/Users/", path.read_text(encoding="utf-8"))
            loaded = load_committed_source("ru", root)
            self.assertEqual(loaded["videos"]["4"]["vimeo_id"], "1164354825")

    def test_pick_one_per_number_prefers_newest(self) -> None:
        videos = [
            {"id": 414228000, "name": "04_ru_old", "created_time": "2020-05-02T11:21:05+00:00"},
            {"id": 1164354825, "name": "04_ru_Zume-SOAPS.mp4", "created_time": "2025-11-01T00:00:00+00:00"},
            {"id": 5, "name": "05_ru_only"},
        ]
        chosen, notes = pick_one_per_number(videos)
        self.assertEqual(sorted(str(v["id"]) for v in chosen), ["1164354825", "5"])
        self.assertEqual(len(notes), 1)
        self.assertIn("newest", notes[0])

    def test_pick_one_per_number_honours_committed_pin(self) -> None:
        videos = [
            {"id": 325276238, "name": "03_pt_old", "created_time": "2019-03-01T00:00:00+00:00"},
            {"id": 1164351119, "name": "03_pt_new", "created_time": "2025-11-01T00:00:00+00:00"},
        ]
        pinned = {"videos": {"3": {"vimeo_id": "325276238"}}}
        chosen, notes = pick_one_per_number(videos, pinned=pinned)
        self.assertEqual([str(v["id"]) for v in chosen], ["325276238"])
        self.assertIn("pinned", notes[0])


if __name__ == "__main__":
    unittest.main()
