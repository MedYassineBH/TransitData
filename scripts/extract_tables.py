"""Convertir les fichiers GTFS d'un instantané Bronze en tables Parquet."""

import argparse
import json
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

import duckdb


PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Fichiers GTFS utilisés par les modèles dbt.
TABLES = (
    "agency",
    "routes",
    "trips",
    "stops",
    "stop_times",
    "calendar",
    "calendar_dates",
    "shapes",
)

# Colonnes facultatives dans la norme GTFS mais lues par les modèles dbt.
# Un réseau qui ne les publie pas reçoit une colonne vide : le modèle applique
# alors la valeur par défaut prévue par la norme.
OPTIONAL_COLUMNS = {
    "routes": ("agency_id", "route_color", "route_text_color"),
    "trips": ("trip_headsign", "direction_id", "shape_id"),
    "stops": ("location_type", "parent_station"),
    "stop_times": ("pickup_type", "drop_off_type", "timepoint"),
}


def extract_tables(snapshot_directory: Path, output_directory: Path) -> Path:
    manifest = json.loads(
        (snapshot_directory / "manifest.json").read_text(encoding="utf-8")
    )
    expected_rows = {item["file"]: item["rows"] for item in manifest["files"]}
    destination = output_directory / manifest["source_id"] / manifest["sha256"]
    destination.parent.mkdir(parents=True, exist_ok=True)

    # On écrit d'abord dans un dossier temporaire, à côté de la destination.
    staging = Path(tempfile.mkdtemp(prefix=".extract-", dir=destination.parent))
    try:
        with zipfile.ZipFile(snapshot_directory / "archive.zip") as archive, \
                duckdb.connect(":memory:") as connection:
            for table in TABLES:
                file_name = f"{table}.txt"
                csv_path = staging / file_name
                csv_path.write_bytes(archive.read(file_name))
                parquet_path = staging / f"{table}.parquet"

                # Tout est lu en texte : le typage se fait dans dbt.
                header = archive.read(file_name).decode("utf-8-sig").splitlines()[0]
                present = {column.strip().strip('"') for column in header.split(",")}
                extra = "".join(
                    f", CAST(NULL AS VARCHAR) AS {column}"
                    for column in OPTIONAL_COLUMNS.get(table, ())
                    if column not in present
                )
                connection.execute(
                    f"""
                    COPY (
                        SELECT *{extra}
                        FROM read_csv(?, header = true, all_varchar = true)
                    ) TO '{parquet_path.as_posix()}' (FORMAT parquet)
                    """,
                    [str(csv_path)],
                )
                csv_path.unlink()

                # Contrôle : autant de lignes que dans le manifeste Bronze.
                rows = connection.execute(
                    "SELECT COUNT(*) FROM read_parquet(?)", [str(parquet_path)]
                ).fetchone()[0]
                if rows != expected_rows[file_name]:
                    raise ValueError(
                        f"{file_name} : {rows} lignes lues, "
                        f"{expected_rows[file_name]} attendues."
                    )
                print(f"{table:<15} {rows:>8} lignes")

        # Remplacer l'ancienne extraction seulement quand tout a réussi.
        if destination.exists():
            shutil.rmtree(destination)
        staging.rename(destination)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise

    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config", type=Path, default=PROJECT_ROOT / "config" / "ametis.json"
    )
    parser.add_argument(
        "--bronze", type=Path, default=PROJECT_ROOT / "data" / "bronze"
    )
    parser.add_argument(
        "--output", type=Path, default=PROJECT_ROOT / "data" / "tables"
    )
    args = parser.parse_args()

    try:
        config = json.loads(args.config.read_text(encoding="utf-8"))
        snapshot = args.bronze / config["source_id"] / config["expected_sha256"]
        destination = extract_tables(snapshot.resolve(), args.output.resolve())
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, duckdb.Error) as error:
        print(f"Échec de l'extraction : {error}", file=sys.stderr)
        return 1

    print(f"Tables Parquet écrites dans : {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
