"""Check snapshot integrity, retries, and interrupted publication."""

import hashlib
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from ingest_bronze import ingest_bronze


class BronzeIngestionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.archive = self.root / "source.zip"
        with zipfile.ZipFile(self.archive, "w") as archive:
            for name in ("agency", "routes", "trips", "stops", "stop_times", "calendar_dates"):
                archive.writestr(f"{name}.txt", "id\nexample\n")
        self.config = {
            "source_id": "example",
            "local_archive": "source.zip",
            "expected_sha256": hashlib.sha256(self.archive.read_bytes()).hexdigest(),
            "published_date": "2026-11-02",
            "publisher": "Example",
            "dataset_url": "https://example.org/dataset",
            "archive_url": "https://example.org/source.zip",
            "license": "Example license",
            "license_url": "https://example.org/license",
        }
        self.config_path = self.root / "config.json"
        self.config_path.write_text(json.dumps(self.config), encoding="utf-8")
        self.bronze = self.root / "bronze"

    def test_retry_preserves_archive_and_original_manifest(self):
        destination, created = ingest_bronze(self.config_path, self.bronze)
        self.assertTrue(created)
        original_manifest = (destination / "manifest.json").read_bytes()
        second_destination, created = ingest_bronze(self.config_path, self.bronze)
        self.assertFalse(created)
        self.assertEqual(destination, second_destination)
        self.assertEqual((destination / "archive.zip").read_bytes(), self.archive.read_bytes())
        self.assertEqual((destination / "manifest.json").read_bytes(), original_manifest)
        self.assertEqual(list(destination.parent.iterdir()), [destination])

    def test_changed_input_is_rejected_without_publishing(self):
        self.archive.write_bytes(b"changed input")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            ingest_bronze(self.config_path, self.bronze)
        self.assertEqual(list((self.bronze / "example").iterdir()), [])

    def test_altered_existing_archive_is_not_overwritten(self):
        destination, _ = ingest_bronze(self.config_path, self.bronze)
        stored_archive = destination / "archive.zip"
        stored_archive.write_bytes(b"corrupted")
        with self.assertRaisesRegex(ValueError, "altérée"):
            ingest_bronze(self.config_path, self.bronze)
        self.assertEqual(stored_archive.read_bytes(), b"corrupted")

    def test_interrupted_publication_leaves_no_final_snapshot(self):
        with patch.object(Path, "rename", side_effect=OSError("publication failed")):
            with self.assertRaises(OSError):
                ingest_bronze(self.config_path, self.bronze)
        self.assertEqual(list((self.bronze / "example").iterdir()), [])

    def test_unsafe_source_id_is_rejected(self):
        self.config["source_id"] = "../outside"
        self.config_path.write_text(json.dumps(self.config), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "source_id"):
            ingest_bronze(self.config_path, self.bronze)
        self.assertFalse(self.bronze.exists())


if __name__ == "__main__":
    unittest.main()
