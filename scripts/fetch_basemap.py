"""Télécharger une fois le fond de carte sombre d'Amiens pour la carte en relief de Power BI.

Le visuel Python de Power BI ne doit pas aller sur Internet à chaque rafraîchissement :
on assemble ici, une seule fois, les tuiles OpenStreetMap qui couvrent le réseau
et on enregistre l'image brute et son emprise dans powerbi/fond_carte/.
Le style (jour ou nuit) est appliqué ensuite par powerbi/carte_relief.py.

Usage conforme à la politique des tuiles OSM : un seul téléchargement, quelques centaines
de tuiles, un User-Agent qui identifie l'outil, une pause entre deux requêtes.
Attribution obligatoire sur la carte : © OpenStreetMap contributors.
"""

import argparse
import io
import json
import math
import sys
import time
import urllib.request
from pathlib import Path

import duckdb
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
TILE_SIZE = 256
USER_AGENT = "TransitData-portfolio/1.0 (projet etudiant, telechargement unique)"



def fetch_tile(zoom, x, y, cache):
    """Une tuile, depuis le cache local si elle y est déjà, sinon depuis OSM.
    En cas de coupure réseau, on réessaie après une pause de plus en plus longue :
    relancer le script reprend là où il s'était arrêté."""
    path = cache / f"{zoom}_{x}_{y}.png"
    if path.exists():
        return Image.open(path).convert("RGB")
    cache.mkdir(parents=True, exist_ok=True)
    for attempt, pause in enumerate((2, 5, 15, 30), start=1):
        try:
            request = urllib.request.Request(TILE_URL.format(z=zoom, x=x, y=y),
                                             headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=30) as response:
                data = response.read()
            path.write_bytes(data)
            time.sleep(0.25)  # rester poli avec le serveur de tuiles
            return Image.open(io.BytesIO(data)).convert("RGB")
        except OSError as error:  # coupure, délai dépassé, refus temporaire
            print(f"  tuile {x},{y} : essai {attempt} échoué ({error}), nouvel essai dans {pause} s")
            time.sleep(pause)
    sys.exit("Le serveur de tuiles ne répond pas. Réessayer plus tard : les tuiles déjà reçues sont gardées.")


def lonlat_to_tile(lon, lat, zoom):
    """Coordonnées de tuile fractionnaires (projection Web Mercator)."""
    n = 2 ** zoom
    x = (lon + 180.0) / 360.0 * n
    y = (1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n
    return x, y


def tile_to_lonlat(x, y, zoom):
    n = 2 ** zoom
    lon = x / n * 360.0 - 180.0
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
    return lon, lat


def network_bounds(gold_directory):
    path = (gold_directory / "fct_map_points.parquet").as_posix()
    query = f"select min(longitude), max(longitude), min(latitude), max(latitude) from read_parquet('{path}')"
    with duckdb.connect() as connection:
        return connection.execute(query).fetchone()


def latest_gold_directory():
    candidates = sorted((PROJECT_ROOT / "data" / "gold").glob("*/*/fct_map_points.parquet"),
                        key=lambda p: p.stat().st_mtime)
    if not candidates:
        sys.exit("fct_map_points.parquet introuvable : lancer d'abord dbt build puis scripts/export_gold.py")
    return candidates[-1].parent


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--zoom", type=int, default=14)
    parser.add_argument("--margin", type=float, default=0.02, help="marge autour du réseau, en degrés")
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "powerbi" / "fond_carte")
    args = parser.parse_args()

    west, east, south, north = network_bounds(latest_gold_directory())
    west, east = west - args.margin, east + args.margin
    south, north = south - args.margin, north + args.margin

    x0, y0 = (math.floor(v) for v in lonlat_to_tile(west, north, args.zoom))
    x1, y1 = (math.floor(v) for v in lonlat_to_tile(east, south, args.zoom))
    count = (x1 - x0 + 1) * (y1 - y0 + 1)
    print(f"{count} tuiles à télécharger (zoom {args.zoom})")

    mosaic = Image.new("RGB", ((x1 - x0 + 1) * TILE_SIZE, (y1 - y0 + 1) * TILE_SIZE))
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            tile = fetch_tile(args.zoom, x, y, args.output / "tuiles")
            mosaic.paste(tile.resize((TILE_SIZE, TILE_SIZE)), ((x - x0) * TILE_SIZE, (y - y0) * TILE_SIZE))

    args.output.mkdir(parents=True, exist_ok=True)
    mosaic.save(args.output / "amiens_osm.png")
    # Emprise exacte de l'image : bords des tuiles, pas ceux du réseau.
    left, top = tile_to_lonlat(x0, y0, args.zoom)
    right, bottom = tile_to_lonlat(x1 + 1, y1 + 1, args.zoom)
    meta = {"zoom": args.zoom, "tile_x0": x0, "tile_y0": y0, "tile_size": TILE_SIZE,
            "west": left, "east": right, "north": top, "south": bottom,
            "attribution": "© OpenStreetMap contributors"}
    (args.output / "amiens_osm.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Fond de carte écrit dans : {args.output} ({mosaic.width} x {mosaic.height} px)")


if __name__ == "__main__":
    main()
