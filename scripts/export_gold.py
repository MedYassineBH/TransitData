"""Exporter les tables finales (marts) de DuckDB en Parquet pour Power BI."""

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

import duckdb


PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Tables publiées pour le tableau de bord.
GOLD_TABLES = (
    "dim_routes",
    "dim_dates",
    "fct_daily_route_span",
    "fct_route_headways",
    "fct_hourly_departures",
    "fct_evening_stop_coverage",
    "fct_route_daytype_offer",
    "dim_stops",
    "fct_route_shape_points",
    "fct_stop_daily_departures",
    "fct_stop_route_departures",
    "fct_route_evening_coverage",
    "fct_map_points",
)


def export_gold(database: Path, output_directory: Path) -> Path:
    output_directory.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".gold-", dir=output_directory.parent))
    try:
        # read_only : l'export ne peut pas modifier la base construite par dbt.
        with duckdb.connect(str(database), read_only=True) as connection:
            for table in GOLD_TABLES:
                path = staging / f"{table}.parquet"
                connection.execute(
                    f"COPY {table} TO '{path.as_posix()}' (FORMAT parquet)"
                )
                rows = connection.execute(
                    "SELECT COUNT(*) FROM read_parquet(?)", [str(path)]
                ).fetchone()[0]
                print(f"{table:<28} {rows:>7} lignes")

        if output_directory.exists():
            shutil.rmtree(output_directory)
        staging.rename(output_directory)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return output_directory


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config", type=Path, default=PROJECT_ROOT / "config" / "ametis.json"
    )
    parser.add_argument(
        "--database", type=Path, default=PROJECT_ROOT / "data" / "transitdata.duckdb"
    )
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text(encoding="utf-8"))
        output = (
            PROJECT_ROOT / "data" / "gold" / config["source_id"] / config["expected_sha256"]
        )
        destination = export_gold(args.database.resolve(), output)
    except (OSError, KeyError, duckdb.Error) as error:
        print(f"Échec de l'export : {error}", file=sys.stderr)
        return 1
    print(f"Tables Gold écrites dans : {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
