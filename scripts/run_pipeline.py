"""Rejouer tout le pipeline pour un ou plusieurs réseaux.

Exemples, depuis le dossier transitdata :
    python scripts/run_pipeline.py                 # tous les réseaux de config/
    python scripts/run_pipeline.py config/divia.json

Pour chaque réseau : vérification de l'archive, Bronze, tables Parquet,
dbt build dans une base DuckDB propre au réseau, puis export Gold.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = PROJECT_ROOT / "scripts"


def run(command: list[str], **kwargs) -> None:
    print("  >", " ".join(command), flush=True)
    subprocess.run(command, check=True, **kwargs)


def run_network(config_path: Path) -> None:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    source_id, sha = config["source_id"], config["expected_sha256"]
    database = PROJECT_ROOT / "data" / f"{source_id}.duckdb"
    database.parent.mkdir(parents=True, exist_ok=True)
    print(f"\n=== {config.get('network_name', source_id)} ({source_id}) ===", flush=True)

    python = sys.executable
    run([python, str(SCRIPTS / "inspect_source.py"), "--config", str(config_path)],
        stdout=subprocess.DEVNULL)
    run([python, str(SCRIPTS / "ingest_bronze.py"), "--config", str(config_path)])
    run([python, str(SCRIPTS / "extract_tables.py"), "--config", str(config_path)])

    # Une base par réseau : les tables d'un réseau n'écrasent pas celles d'un autre.
    env = {**os.environ, "TRANSITDATA_DUCKDB": str(database)}
    dbt_vars = {"source_id": source_id, "snapshot_sha": sha}
    # Période d'analyse facultative, quand le GTFS n'est complet que sur une partie des dates.
    for key in ("analysis_start", "analysis_end"):
        if key in config:
            dbt_vars[key] = config[key]
    dbt_vars = json.dumps(dbt_vars)
    dbt = shutil.which("dbt", path=str(Path(sys.executable).parent)) or "dbt"
    run([dbt, "build", "--vars", dbt_vars], cwd=PROJECT_ROOT / "dbt", env=env)
    run([python, str(SCRIPTS / "export_gold.py"), "--config", str(config_path),
         "--database", str(database)])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("configs", nargs="*", type=Path,
                        help="Fichiers de configuration (par défaut : tous ceux de config/).")
    args = parser.parse_args()
    configs = args.configs or sorted((PROJECT_ROOT / "config").glob("*.json"))
    try:
        for config_path in configs:
            run_network(config_path.resolve())
    except subprocess.CalledProcessError as error:
        print(f"Échec : {' '.join(error.cmd)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
