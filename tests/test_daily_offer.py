import unittest
from pathlib import Path

import duckdb


PROJECT_ROOT = Path(__file__).resolve().parents[1]
QUERY = (PROJECT_ROOT / "sql" / "daily_offer.sql").read_text(
    encoding="utf-8"
)


class DailyOfferTests(unittest.TestCase):
    def test_removed_service_has_no_trips(self):
        with duckdb.connect(":memory:") as connection:
            # Petit réseau fictif : un service actif le mercredi.
            connection.execute("""
                CREATE TABLE calendar AS
                SELECT
                    'SERVICE_A' AS service_id,
                    '0' AS monday,
                    '0' AS tuesday,
                    '1' AS wednesday,
                    '0' AS thursday,
                    '0' AS friday,
                    '0' AS saturday,
                    '0' AS sunday,
                    '20261101' AS start_date,
                    '20261130' AS end_date
            """)

            connection.execute("""
                CREATE TABLE calendar_dates (
                    service_id VARCHAR,
                    date VARCHAR,
                    exception_type VARCHAR
                )
            """)

            connection.execute("""
                CREATE TABLE routes AS
                SELECT 'R1' AS route_id, '1' AS route_short_name
            """)

            connection.execute("""
                CREATE TABLE trips AS
                SELECT
                    'T1' AS trip_id,
                    'R1' AS route_id,
                    'SERVICE_A' AS service_id
            """)

            selected_date = "20261111"

            # Sans exception, la course doit être comptée.
            before = connection.execute(
                QUERY, [selected_date] * 3
            ).fetchall()

            self.assertEqual(before, [("R1", "1", 1)])

            # On retire le service pour ce mercredi précis.
            connection.execute("""
                INSERT INTO calendar_dates
                VALUES ('SERVICE_A', '20261111', '2')
            """)

            after = connection.execute(
                QUERY, [selected_date] * 3
            ).fetchall()

            self.assertEqual(after, [])

    def test_added_service_has_trips(self):
        with duckdb.connect(":memory:") as connection:
            # Le service circule normalement uniquement le mercredi.
            connection.execute("""
                CREATE TABLE calendar AS
                SELECT
                    'SERVICE_A' AS service_id,
                    '0' AS monday,
                    '0' AS tuesday,
                    '1' AS wednesday,
                    '0' AS thursday,
                    '0' AS friday,
                    '0' AS saturday,
                    '0' AS sunday,
                    '20261101' AS start_date,
                    '20261130' AS end_date
            """)

            connection.execute("""
                CREATE TABLE calendar_dates (
                    service_id VARCHAR,
                    date VARCHAR,
                    exception_type VARCHAR
                )
            """)

            connection.execute("""
                CREATE TABLE routes AS
                SELECT 'R1' AS route_id, '1' AS route_short_name
            """)

            connection.execute("""
                CREATE TABLE trips AS
                SELECT
                    'T1' AS trip_id,
                    'R1' AS route_id,
                    'SERVICE_A' AS service_id
            """)

            # Le 8 novembre 2026 est un dimanche.
            selected_date = "20261108"

            before = connection.execute(
                QUERY, [selected_date] * 3
            ).fetchall()

            self.assertEqual(before, [])

            # Ajout exceptionnel du service ce dimanche.
            connection.execute("""
                INSERT INTO calendar_dates
                VALUES ('SERVICE_A', '20261108', '1')
            """)

            after = connection.execute(
                QUERY, [selected_date] * 3
            ).fetchall()

            self.assertEqual(after, [("R1", "1", 1)])
if __name__ == "__main__":
    unittest.main()