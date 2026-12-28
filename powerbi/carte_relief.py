# Carte en relief du réseau, pour un visuel Python de Power BI.
#
# Champs à glisser dans le visuel (tous en « Ne pas résumer ») :
#   fct_map_points : layer, feature_id, point_sequence, latitude, longitude, departures_per_day
#   dim_routes     : route_short_name, route_color_hex
#
# Fond de carte : image sombre d'Amiens téléchargée une fois par scripts/fetch_basemap.py.
# Si le dossier est absent, la carte s'affiche sur un fond uni.
#
# Power BI fournit ces colonnes dans un DataFrame pandas nommé « dataset »,
# déjà filtré par les segments de la page.
#   * Plusieurs lignes à l'écran : on dessine seulement les tracés, chacun dans sa couleur.
#   * Une seule ligne choisie : son tracé, plus une colonne par arrêt,
#     dont la hauteur suit le nombre moyen de départs par jour.
import json
import math
import os

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

# Dossier écrit par scripts/fetch_basemap.py (chemin complet : Power BI lance le script ailleurs).
BASEMAP_DIR = r"C:\Users\User\OneDrive\Bureau\Projets DATA\transitdata\powerbi\fond_carte"

W, H = 1600, 1250                 # proportions du cadre de la carte dans le rapport
STYLE = "jour"                    # "jour" (gris clair), "couleur" (couleurs OSM adoucies) ou "nuit" (sombre)
BACKGROUND = "#0C131C" if STYLE == "nuit" else "#F4F3EF"
TILT = 0.52                       # écrasement vertical : donne l'effet de vue inclinée
ROTATION = math.radians(-28)      # légère rotation pour casser l'effet « carte à plat »


def hex_to_rgb(color):
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def shade(rgb, factor):
    return tuple(max(0, min(255, round(c * factor))) for c in rgb)


def mix(rgb, other, t):
    return tuple(round(a + (b - a) * t) for a, b in zip(rgb, other))


def ground(lon, lat):
    # Degrés -> kilomètres (le cosinus corrige la longitude à la latitude d'Amiens), puis rotation.
    x = lon * math.cos(math.radians(49.89)) * 111.32
    y = lat * 111.32
    return (x * math.cos(ROTATION) - y * math.sin(ROTATION),
            x * math.sin(ROTATION) + y * math.cos(ROTATION))


def load_basemap(folder):
    image_path = os.path.join(folder, "amiens_osm.png")
    meta_path = os.path.join(folder, "amiens_osm.json")
    if not (os.path.exists(image_path) and os.path.exists(meta_path)):
        return None, None
    with open(meta_path, encoding="utf-8") as handle:
        return Image.open(image_path).convert("RGB"), json.load(handle)


def basemap_pixel(lon, lat, meta):
    # Position d'un point dans l'image des tuiles (projection Web Mercator).
    n = 2 ** meta["zoom"]
    tx = (lon + 180.0) / 360.0 * n
    ty = (1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n
    return (tx - meta["tile_x0"]) * meta["tile_size"], (ty - meta["tile_y0"]) * meta["tile_size"]


def styled(osm):
    """Passe la carte OSM en gris pour que seules les lignes de bus portent de la couleur.
    Niveaux fixes (pas d'auto-contraste) : le fond garde le même rendu quel que soit le zoom."""
    if STYLE == "couleur":
        # couleurs d'OpenStreetMap gardées à un tiers, et éclaircies : la carte reste en retrait
        soft = ImageEnhance.Color(osm).enhance(0.35)
        return Image.blend(soft, Image.new("RGB", soft.size, (250, 249, 246)), 0.25)
    gray = ImageOps.grayscale(osm)
    if STYLE == "jour":
        # rues blanches, îlots gris clair, eau et bâtiments un ton plus foncés
        return ImageOps.colorize(gray, black="#B4BCC6", white="#FBFAF7", blackpoint=170, whitepoint=255)
    # nuit : on inverse, les rues deviennent sombres et leurs bordures claires
    return ImageOps.colorize(ImageOps.invert(gray), black="#0B1119", white="#8FA3BA", blackpoint=0, whitepoint=90)


def tilted_basemap(project, basemap, meta):
    """Incline le fond de carte comme les tracés : une transformation affine suffit
    à l'échelle d'une ville (la déformation de Mercator y est négligeable)."""
    corners = [(meta["west"], meta["north"]), (meta["east"], meta["north"]), (meta["west"], meta["south"])]
    screen = np.array([[*project(lo, la), 1.0] for lo, la in corners])
    source = np.array([basemap_pixel(lo, la, meta) for lo, la in corners])
    # Vue d'ensemble : l'image source est 3 à 4 fois plus fine que l'écran. On la réduit
    # d'abord (moyenne de pixels), sinon les petites rues donnent un gris « bruité ».
    factor = int(np.linalg.norm(source[1] - source[0]) / np.linalg.norm(screen[1, :2] - screen[0, :2]))
    if factor >= 2:
        basemap = basemap.reduce(factor)
        source = source / factor
    # Pour chaque pixel de l'écran, PIL demande où lire dans l'image source.
    sx = np.linalg.solve(screen, source[:, 0])
    sy = np.linalg.solve(screen, source[:, 1])
    flat = basemap.transform((W, H), Image.AFFINE, (*sx, *sy), resample=Image.BILINEAR,
                             fillcolor=hex_to_rgb(BACKGROUND))
    flat = styled(flat)
    # Fondu vers le fond sur les bords et vers l'horizon, pour éviter un rectangle découpé.
    fade = Image.new("L", (W // 8, H // 8), 0)
    ImageDraw.Draw(fade).ellipse([W // 8 * 0.04, H // 8 * 0.10, W // 8 * 0.96, H // 8 * 1.02], fill=255)
    fade = fade.filter(ImageFilter.GaussianBlur(W // 80)).resize((W, H))
    result = Image.new("RGBA", (W, H), hex_to_rgb(BACKGROUND) + (255,))
    result.paste(flat, (0, 0), fade)
    return result


def draw(data, basemap=None, meta=None):
    image = Image.new("RGBA", (W, H), hex_to_rgb(BACKGROUND) + (255,))
    traces = data[data["layer"] == "trace"]
    stops = data[data["layer"] == "stop"]
    if traces.empty:
        return image

    # Cadrage automatique sur ce qui est affiché (tout le réseau ou une seule ligne).
    gx, gy = zip(*(ground(lo, la) for lo, la in zip(traces["longitude"], traces["latitude"])))
    x0, x1, y0, y1 = min(gx), max(gx), min(gy), max(gy)
    scale = min(W * 0.88 / max(x1 - x0, 0.1), H * 0.80 / max((y1 - y0) * TILT, 0.1))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2

    one_route = data["route_short_name"].nunique() == 1
    # Avec des colonnes, on descend le dessin pour leur laisser de la place en hauteur.
    centre_y = H * (0.62 if one_route else 0.50)

    def project(lon, lat, z=0.0):
        px, py = ground(lon, lat)
        return W / 2 + (px - cx) * scale, centre_y - (py - cy) * scale * TILT - z

    line_width = 6 if one_route else 4

    if basemap is not None:
        image = tilted_basemap(project, basemap, meta)

    # Tracés. Jour : un liseré blanc sous chaque trait, comme sur un plan imprimé.
    # Nuit : un halo flou dessiné en petit puis agrandi. Les liserés et halos sont tous posés
    # avant les traits de couleur, pour qu'aucun ne vienne masquer une autre ligne.
    shapes = []
    for (_, color), shape in traces.groupby(["feature_id", "route_color_hex"]):
        shape = shape.sort_values("point_sequence")
        line = [project(lo, la) for lo, la in zip(shape["longitude"], shape["latitude"])]
        if len(line) >= 2:
            shapes.append((hex_to_rgb(color), line))

    glow = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    sharp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sharp_draw = ImageDraw.Draw(sharp)
    for rgb, line in shapes:
        if STYLE != "nuit":
            sharp_draw.line(line, fill=(255, 255, 255, 255), width=line_width + 4, joint="curve")
        else:
            glow_draw.line([(x / 4, y / 4) for x, y in line], fill=rgb + (200,), width=3)
    for rgb, line in shapes:
        sharp_draw.line(line, fill=rgb + (255,), width=line_width, joint="curve")
    if STYLE == "nuit":
        image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(3)).resize((W, H)))
    image.alpha_composite(sharp)

    # Colonnes 3D, seulement quand une ligne est choisie : de l'arrière vers l'avant.
    if one_route and not stops.empty:
        canvas = ImageDraw.Draw(image)
        tallest = stops["departures_per_day"].max()
        # Colonnes plus fines quand la ligne a beaucoup d'arrêts (L, 9...), pour ne pas faire un mur.
        half = 7 if len(stops) <= 50 else 4
        columns = []
        for lon, lat, n, color in zip(stops["longitude"], stops["latitude"],
                                      stops["departures_per_day"], stops["route_color_hex"]):
            sx, sy = project(lon, lat)
            columns.append((sy, sx, hex_to_rgb(color), max(4.0, H * 0.24 * n / tallest)))
        for sy, sx, rgb, h in sorted(columns):
            left, front, right, back = (sx - half, sy), (sx, sy + half * TILT), (sx + half, sy), (sx, sy - half * TILT)
            up = lambda p: (p[0], p[1] - h)
            canvas.polygon([left, front, up(front), up(left)], fill=shade(rgb, 0.80))
            canvas.polygon([front, right, up(right), up(front)], fill=shade(rgb, 0.58))
            canvas.polygon([up(left), up(front), up(right), up(back)], fill=mix(rgb, (255, 255, 255), 0.30))
    return image


figure = plt.figure(figsize=(W / 100, H / 100), dpi=100)
figure.patch.set_facecolor(BACKGROUND)
axes = figure.add_axes([0, 0, 1, 1])
basemap_image, basemap_meta = load_basemap(BASEMAP_DIR)
axes.imshow(draw(dataset, basemap_image, basemap_meta))  # noqa: F821  (dataset est fourni par Power BI)
axes.axis("off")
if basemap_meta:
    axes.text(0.995, 0.01, basemap_meta["attribution"], transform=axes.transAxes,
              ha="right", va="bottom", fontsize=7, color="#7F8B99")
plt.show()
