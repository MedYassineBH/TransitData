import json
import tempfile
import zipfile
import argparse
from pathlib import Path

import duckdb

parser = argparse.ArgumentParser(
    description="Calculer l'offre de transport programmée pour une date."
)

parser.add_argument(
    "--date",
    required=True,
    help="Date de service au format AAAAMMJJ, par exemple 20261111.",
)

args = parser.parse_args()
selected_date = args.date
project_root = Path(__file__).resolve().parents[1]
config_path = project_root / "config" / "ametis.json"
config = json.loads(config_path.read_text(encoding="utf-8"))

archive_path = (
    project_root
    / "data"
    / "bronze"
    / config["source_id"]
    / config["expected_sha256"]
    / "archive.zip"
)

with tempfile.TemporaryDirectory() as temporary:
    with duckdb.connect(":memory:") as connection:

        # Charger chacun des deux fichiers dans sa table.
        for table_name in ("calendar", "calendar_dates", "trips", "routes"):
            file_name = f"{table_name}.txt"
            file_path = Path(temporary) / file_name

            with zipfile.ZipFile(archive_path) as archive:
                file_path.write_bytes(archive.read(file_name))

            connection.execute(
                f"""
                CREATE TABLE {table_name} AS
                SELECT *
                FROM read_csv(?, header = true, all_varchar = true)
                """,
                [str(file_path)],
            )
            

        sql_path = project_root / "sql" / "daily_offer.sql"
        query = sql_path.read_text(encoding="utf-8")

        offer_relation = connection.sql(
            query,
            params=[selected_date, selected_date, selected_date],
        )

        daily_offer = offer_relation.fetchall()
        output_directory = (
            project_root
            / "data"
            / "exploration"
            / config["source_id"]
            / config["expected_sha256"]
        )

        output_directory.mkdir(parents=True, exist_ok=True)

        output_path = output_directory / f"daily_offer_{selected_date}.parquet"

        offer_relation.write_parquet(
            str(output_path),
            compression="snappy",
            overwrite=True,
            use_tmp_file=True,
        )

        print(f"\nRésultat enregistré dans : {output_path}")
        saved_summary = connection.execute(
            """
            SELECT
                COUNT(*) AS route_count,
                SUM(trip_count) AS trip_count
            FROM read_parquet(?)
            """,
            [str(output_path)],
        ).fetchone()

        print(
            f"Vérification du Parquet : "
            f"{saved_summary[0]} lignes actives, "
            f"{saved_summary[1]} courses"
        )

        total_trips = sum(row[2] for row in daily_offer)

        print(f"\nOffre programmée pour le {selected_date}")
        print(f"Courses : {total_trips}")
        print(f"Lignes actives : {len(daily_offer)}")

        for route_id, route_name, trip_count in daily_offer:
            print(f"Ligne {route_name} ({route_id}) : {trip_count} courses")
        calendars = connection.execute(
            """
            SELECT
                service_id,
                wednesday,
                start_date,
                end_date
            FROM calendar
            ORDER BY service_id
            LIMIT 5
            """
        ).fetchall()

        print("Services : identifiant, mercredi, début, fin")
        for row in calendars:
            print(row)

        exceptions = connection.execute(
            """
            SELECT service_id, exception_type
            FROM calendar_dates
            WHERE date = ?
            ORDER BY service_id
            """,
            [selected_date],
        ).fetchall()

        print(f"\nExceptions pour le {selected_date} :")
        for service_id, exception_type in exceptions:
            action = "AJOUT" if exception_type == "1" else "RETRAIT"
            print(f"{service_id} : {action}")