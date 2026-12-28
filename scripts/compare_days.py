import json
import argparse
from datetime import datetime
from pathlib import Path

import duckdb


project_root = Path(__file__).resolve().parents[1]

config = json.loads(
    (project_root / "config" / "ametis.json").read_text(encoding="utf-8")
)

data_directory = (
    project_root
    / "data"
    / "exploration"
    / config["source_id"]
    / config["expected_sha256"]
)
def valid_date(value):
    if len(value) != 8 or not value.isascii() or not value.isdigit():
        raise argparse.ArgumentTypeError(
            "La date doit contenir 8 chiffres au format AAAAMMJJ."
        )

    try:
        datetime.strptime(value, "%Y%m%d")
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"La date {value} n'existe pas."
        ) from None

    return value
parser = argparse.ArgumentParser(
    description="Comparer l'offre programmée entre deux dates."
)
parser.add_argument(
    "--reference",
    required=True,
    type=valid_date,
    help="Date de référence au format AAAAMMJJ",
)
parser.add_argument(
    "--comparison",
    required=True,
    type=valid_date,
    help="Date à comparer au format AAAAMMJJ",
)
args = parser.parse_args()

reference_date = args.reference
comparison_date = args.comparison
for date_value in (reference_date, comparison_date):
    parquet_path = data_directory / f"daily_offer_{date_value}.parquet"

    if not parquet_path.is_file():
        parser.error(
            f"Export absent pour le {date_value}. "
            "Génère-le d'abord avec : "
            f".\\.venv\\Scripts\\python.exe "
            f"scripts/explore_calendars.py --date {date_value}"
        )

reference_path = data_directory / f"daily_offer_{reference_date}.parquet"
comparison_path = data_directory / f"daily_offer_{comparison_date}.parquet"

query = (project_root / "sql" / "compare_days.sql").read_text(
    encoding="utf-8"
)

with duckdb.connect(":memory:") as connection:
    rows = connection.execute(
        query,
        [str(reference_path), str(comparison_path)],
    ).fetchall()
total_reference = sum(row[2] for row in rows)
total_comparison = sum(row[3] for row in rows)
total_difference = total_comparison - total_reference

active_reference = sum(row[2] > 0 for row in rows)
active_comparison = sum(row[3] > 0 for row in rows)

no_longer_served = sum(
    row[2] > 0 and row[3] == 0
    for row in rows
)

print("\nSynthèse du réseau")
print(f"Courses : {total_reference} -> {total_comparison}")
print(f"Écart : {total_difference:+d} courses")
print(f"Lignes actives : {active_reference} -> {active_comparison}")
print(f"Lignes présentes à la référence et absentes ensuite : {no_longer_served}")
newly_served = sum(
    row[2] == 0 and row[3] > 0
    for row in rows
)
print(
    "Lignes absentes à la référence et présentes ensuite : "
    f"{newly_served}"
)

if total_reference > 0:
    network_variation = 100 * total_difference / total_reference
    print(f"Variation globale : {network_variation:+.2f} %")
else:
    print("Variation globale : indisponible")
print(f"\nComparaison : {reference_date} -> {comparison_date}")

for route_id, route_name, reference, comparison, difference, variation in rows:
    percentage = "indisponible" if variation is None else f"{variation:+.2f} %"

    print(
        f"Ligne {route_name} : "
        f"{reference} -> {comparison} courses | "
        f"écart {difference:+d} | variation {percentage}"
    )