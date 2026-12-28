import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import fetch_basemap  # noqa: E402


class TileMathTest(unittest.TestCase):
    def test_round_trip_amiens(self):
        # Le centre d'Amiens doit revenir au même endroit après aller-retour en tuiles.
        x, y = fetch_basemap.lonlat_to_tile(2.2957, 49.8942, 13)
        lon, lat = fetch_basemap.tile_to_lonlat(x, y, 13)
        self.assertAlmostEqual(lon, 2.2957, places=6)
        self.assertAlmostEqual(lat, 49.8942, places=6)

    def test_north_is_smaller_tile_row(self):
        _, north = fetch_basemap.lonlat_to_tile(2.3, 50.0, 13)
        _, south = fetch_basemap.lonlat_to_tile(2.3, 49.8, 13)
        self.assertLess(north, south)


if __name__ == "__main__":
    unittest.main()
