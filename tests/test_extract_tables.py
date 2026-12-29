import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from extract_tables import TABLES, extract_tables  # noqa: E402


# Un GTFS minuscule sans les colonnes facultatives route_text_color, direction_id,
# shape_id, location_type, parent_station, pickup_type, drop_off_type, timepoint.
FILES = {
    "agency": "agency_id,agency_name,agency_url,agency_timezone\nA,Test,https://example.org,Europe/Paris\n",
    "routes": "route_id,route_short_name,route_long_name,route_type\nR1,1,Ligne 1,3\n",
    "trips": "route_id,service_id,trip_id\nR1,S1,T1\n",
    "stops": "stop_id,stop_name,stop_lat,stop_lon\nP1,Arrêt,49.9,2.3\n",
    "stop_times": "trip_id,arrival_time,departure_time,stop_id,stop_sequence\nT1,08:00:00,08:00:00,P1,1\n",
    "calendar": "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\n",
    "calendar_dates": "service_id,date,exception_type\nS1,20270104,1\n",
    "shapes": "shape_id,shape_pt_lat,shape_pt_lon,shape_pt_sequence\n",
}


class ExtractTablesTests(unittest.TestCase):
    def test_missing_optional_columns_are_added_empty(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            snapshot = root / "bronze"
            snapshot.mkdir()
            with zipfile.ZipFile(snapshot / "archive.zip", "w") as archive:
                for table in TABLES:
                    archive.writestr(f"{table}.txt", FILES[table])
            manifest = {
                "source_id": "test",
                "sha256": "abc",
                "files": [
                    {"file": f"{t}.txt", "rows": FILES[t].count("\n") - 1} for t in TABLES
                ],
            }
            (snapshot / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

            destination = extract_tables(snapshot, root / "tables")

            with duckdb.connect(":memory:") as connection:
                routes = connection.execute(
                    "SELECT route_text_color, route_color FROM read_parquet(?)",
                    [str(destination / "routes.parquet")],
                ).fetchall()
                stop_times_columns = [
                    row[0] for row in connection.execute(
                        "DESCRIBE SELECT * FROM read_parquet(?)",
                        [str(destination / "stop_times.parquet")],
                    ).fetchall()
                ]
            self.assertEqual(routes, [(None, None)])
            self.assertIn("pickup_type", stop_times_columns)
            self.assertIn("timepoint", stop_times_columns)


if __name__ == "__main__":
    unittest.main()
