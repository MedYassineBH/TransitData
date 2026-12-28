"""Inspect the pinned GTFS archive and print its inventory as JSON."""

import argparse
import csv
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path


REQUIRED_FILES = {"agency.txt", "routes.txt", "trips.txt", "stops.txt", "stop_times.txt"}


def inspect_archive(archive_path: Path, config: dict) -> dict:
    with archive_path.open("rb") as archive_file:
        digest = hashlib.file_digest(archive_file, "sha256").hexdigest()
        if digest != config["expected_sha256"]:
            raise ValueError("L'empreinte SHA-256 diffère de la version auditée.")
        archive_file.seek(0)
        with zipfile.ZipFile(archive_file) as archive:
            names = archive.namelist()
            if len(names) != len(set(names)):
                raise ValueError("L'archive contient des noms de fichiers en double.")
            missing = REQUIRED_FILES - set(names)
            if missing:
                raise ValueError(f"Fichiers nécessaires absents : {sorted(missing)}")
            if not {"calendar.txt", "calendar_dates.txt"}.intersection(names):
                raise ValueError("Aucun fichier de calendrier disponible.")
            inventory = []
            for name in sorted(names):
                if not name.endswith(".txt"):
                    continue
                with archive.open(name) as raw_file:
                    with io.TextIOWrapper(raw_file, encoding="utf-8-sig", newline="") as text_file:
                        reader = csv.reader(text_file, strict=True)
                        header = next(reader, None)
                        if not header:
                            raise ValueError(f"En-tête absent : {name}")
                        row_count = 0
                        for row in reader:
                            if not row:
                                continue
                            if len(row) != len(header):
                                raise ValueError(f"Nombre de colonnes incorrect : {name}, ligne {reader.line_num}")
                            row_count += 1
                        inventory.append({"file": name, "rows": row_count, "columns": header})
    return {
        "source_id": config["source_id"],
        "published_date": config["published_date"],
        "archive_url": config["archive_url"],
        "license": config["license"],
        "sha256": digest,
        "files": inventory,
    }


def inspect_source(config_path: Path) -> dict:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    archive_path = (config_path.parent / config["local_archive"]).resolve()
    return inspect_archive(archive_path, config)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config", type=Path,
        default=Path(__file__).resolve().parents[1] / "config" / "ametis.json",
    )
    args = parser.parse_args()
    try:
        result = inspect_source(args.config.resolve())
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, csv.Error) as error:
        print(f"Échec du contrôle : {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
