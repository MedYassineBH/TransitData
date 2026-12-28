"""Register a verified local GTFS archive in the Bronze layer."""

import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from inspect_source import inspect_archive


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def verify_existing(destination: Path, expected: dict) -> None:
    """Refuse incomplete or altered snapshots rather than silently replacing them."""
    manifest = json.loads((destination / "manifest.json").read_text(encoding="utf-8"))
    if any(manifest.get(key) != value for key, value in expected.items()):
        raise ValueError("Le manifeste Bronze existant diffère des métadonnées attendues.")
    datetime.fromisoformat(manifest["ingested_at_utc"])
    with (destination / "archive.zip").open("rb") as archive_file:
        digest = hashlib.file_digest(archive_file, "sha256").hexdigest()
    if digest != expected["sha256"]:
        raise ValueError("La copie Bronze existante a été altérée.")


def ingest_bronze(config_path: Path, bronze_root: Path) -> tuple[Path, bool]:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    source_id = config["source_id"]
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", source_id):
        raise ValueError("source_id doit contenir des lettres minuscules, chiffres, tirets ou underscores.")
    source_archive = (config_path.parent / config["local_archive"]).resolve()
    source_directory = bronze_root / source_id
    source_directory.mkdir(parents=True, exist_ok=True)

    # Publish the archive and manifest together after all checks succeed.
    with tempfile.TemporaryDirectory(prefix=".ingest-", dir=source_directory) as temporary:
        staging_directory = Path(temporary)
        staged_archive = staging_directory / "archive.zip"
        shutil.copyfile(source_archive, staged_archive)
        inventory = inspect_archive(staged_archive, config)
        expected = {
            "manifest_version": 1,
            **inventory,
            "publisher": config["publisher"],
            "dataset_url": config["dataset_url"],
            "license_url": config["license_url"],
            "archive_file": "archive.zip",
            "size_bytes": staged_archive.stat().st_size,
            "ingestion_method": "local_copy",
        }
        destination = source_directory / inventory["sha256"]
        if destination.exists():
            verify_existing(destination, expected)
            return destination, False

        manifest = {
            **expected,
            "ingested_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        (staging_directory / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        try:
            staging_directory.rename(destination)
        except OSError:
            # Another ingestion may have published the same snapshot meanwhile.
            if not destination.is_dir():
                raise
            verify_existing(destination, expected)
            return destination, False
    return destination, True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=PROJECT_ROOT / "config" / "ametis.json")
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "data" / "bronze")
    args = parser.parse_args()
    try:
        destination, created = ingest_bronze(args.config.resolve(), args.output.resolve())
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, csv.Error) as error:
        print(f"Échec de l'ingestion : {error}", file=sys.stderr)
        return 1
    status = "créé" if created else "déjà présent et vérifié"
    print(f"Instantané Bronze {status} : {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
