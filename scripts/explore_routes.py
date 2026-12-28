import json
import tempfile
import zipfile
from pathlib import Path

import duckdb


# Retrouver le dossier du projet et lire la configuration.
project_root = Path(__file__).resolve().parents[1]
config_path = project_root / "config" / "ametis.json"
config = json.loads(config_path.read_text(encoding="utf-8"))

# Retrouver la copie Bronze correspondant à la version choisie.
archive_path = (
    project_root
    / "data"
    / "bronze"
    / config["source_id"]
    / config["expected_sha256"]
    / "archive.zip"
)

# Préparer une copie temporaire des fichiers routes.txt et trips.txt.
with tempfile.TemporaryDirectory() as temporary:
    routes_path = Path(temporary) / "routes.txt"
    trips_path = Path(temporary) / "trips.txt"

    with zipfile.ZipFile(archive_path) as archive:
        routes_path.write_bytes(archive.read("routes.txt"))
        trips_path.write_bytes(archive.read("trips.txt"))

    with duckdb.connect(":memory:") as connection:
        # Créer les deux tables avant d'exécuter la jointure.
        connection.execute(
            """
            CREATE TABLE routes AS
            SELECT *
            FROM read_csv(?, header = true, all_varchar = true)
            """,
            [str(routes_path)],
        )

        connection.execute(
            """
            CREATE TABLE trips AS
            SELECT *
            FROM read_csv(?, header = true, all_varchar = true)
            """,
            [str(trips_path)],
        )
                # Vérifier que chaque course référence une ligne existante.
        orphan_trips = connection.execute(
            """
            SELECT
                t.trip_id,
                t.route_id
            FROM trips AS t
            LEFT JOIN routes AS r
                ON t.route_id = r.route_id
            WHERE r.route_id IS NULL
            """
        ).fetchall()

        print(f"Courses sans ligne correspondante : {len(orphan_trips)}")

        if orphan_trips:
            print("Exemples :", orphan_trips[:5])
            raise ValueError(
                "Certaines courses référencent une ligne inexistante."
            )
        
        # Compter les courses de l'archive associées à chaque ligne.
        trips_by_route = connection.execute(
            """
            SELECT
                r.route_id,
                r.route_short_name,
                COUNT(t.trip_id) AS trip_count
            FROM routes AS r
            LEFT JOIN trips AS t
                ON r.route_id = t.route_id
            GROUP BY
                r.route_id,
                r.route_short_name
            ORDER BY
                trip_count DESC,
                r.route_id
            LIMIT 10
            """
        ).fetchall()

    print("\nLes 10 lignes ayant le plus de courses dans l'archive :")

    for route_id, route_name, trip_count in trips_by_route:
        print(f"Ligne {route_name} ({route_id}) : {trip_count} courses")
