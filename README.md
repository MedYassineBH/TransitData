# TransitData

[![Pipeline](https://github.com/MedYassineBH/transitdata/actions/workflows/pipeline.yml/badge.svg)](https://github.com/MedYassineBH/transitdata/actions/workflows/pipeline.yml)

**Le réseau de bus d'Amiens, en données.** Un pipeline reproductible transforme les horaires publiés par Ametis (format GTFS) en indicateurs testés, puis en tableau de bord Power BI.

![Page d'accueil du tableau de bord](docs/captures/0-accueil.png)

`Python` · `DuckDB` · `dbt` · `SQL` · `Power BI` · `DAX` · `Parquet` · `GTFS`

## Ce que montrent les données

Sur 182 jours d'horaires (du 1er novembre 2026 au 1er mai 2027) :

- **1 171 courses par jour** en moyenne sur l'ensemble du réseau.
- **Le dimanche, le réseau régulier garde environ un cinquième de son offre** : 263 courses contre 1 279 en semaine (somme des médianes par ligne). Neuf lignes régulières ne roulent pas du tout le dimanche.
- **Sur la ligne N2, un bus toutes les 12 minutes en semaine, toutes les 60 minutes le dimanche** (attente médiane entre 7 h et 19 h).
- **Environ un arrêt sur deux est encore desservi après 21 h.** La part monte le dimanche, mais parce que moins d'arrêts sont desservis dans la journée : le choix du dénominateur compte.
- **Alsace Lorraine est l'arrêt le plus desservi**, avec 567 départs par jour en moyenne.

Ces chiffres décrivent l'offre **programmée**. Ils ne mesurent ni la fréquentation, ni la ponctualité.

## Le tableau de bord

Quatre pages, une question par page. Choisir une ligne dans le segment colore tout le rapport à sa couleur officielle.

| Réseau | Lignes |
|---|---|
| ![Vue d'ensemble du réseau](docs/captures/1-reseau.png) | ![Offre de chaque ligne en semaine et le week-end](docs/captures/2-lignes.png) |
| **Attente & soirée** | **Carte du réseau** |
| ![Attente entre deux bus et desserte du soir](docs/captures/3-attente-soiree.png) | ![Carte des tracés de toutes les lignes](docs/captures/4-carte.png) |

Avec une ligne choisie, la carte dresse ses arrêts en colonnes : plus la colonne monte, plus il y a de départs.

![Carte en relief de la ligne N2](docs/captures/5-carte-N2.png)

## Comment c'est construit

```text
GTFS Ametis (ZIP, data.gouv.fr)
  │  inspect_source.py   empreinte SHA-256, inventaire des fichiers
  ▼
Bronze        data/bronze/<source>/<sha256>/   archive + manifeste de provenance
  │  extract_tables.py
  ▼
Tables        data/tables/...                   un Parquet par fichier GTFS
  │  dbt + DuckDB
  ▼
staging → intermediate → marts                  typage, dates de service, indicateurs
  │  export_gold.py
  ▼
Gold          data/gold/...                     13 tables Parquet (modèle en étoile)
  │
  ▼
Power BI      4 pages, mesures DAX, carte en visuel Python
```

Quelques choix de conception :

- **Reproductible.** Chaque version du GTFS est rangée sous son empreinte SHA-256, avec un manifeste. Relancer le pipeline sur la même archive donne exactement les mêmes tables.
- **Testé.** 86 modèles et tests dbt : clés uniques, relations, horaires chronologiques, et tests de non-régression qui comparent les sorties aux chiffres vérifiés à la main. À chaque modification, GitHub Actions rejoue tout le pipeline sur une machine neuve, à partir de l'archive GTFS conservée dans `sources/` et vérifiée par son empreinte.
- **Fidèle à la règle GTFS.** Les dates de service combinent `calendar` et les exceptions de `calendar_dates`. Un jour férié en semaine ressort donc avec une offre de dimanche.
- **Honnête sur l'offre.** Le transport à la demande et les services scolaires sont séparés du réseau régulier pour ne pas gonfler les chiffres. Les attentes utilisent la médiane, plus robuste aux vacances que la moyenne.
- **Sans compte payant.** La carte est un visuel Python (matplotlib et Pillow) posé sur un fond OpenStreetMap incliné, au lieu d'Azure Maps.

Le détail des étapes, des commandes et des vérifications est dans le [journal de construction](docs/JOURNAL.md).

## Reproduire

Prérequis : Windows ou Linux, Python 3.13, Power BI Desktop pour le rapport. Les commandes se lancent depuis le dossier `transitdata`.

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt

python scripts\ingest_bronze.py
python scripts\extract_tables.py
cd dbt
dbt build
cd ..
python scripts\export_gold.py
python scripts\fetch_basemap.py

python -m unittest discover -s tests -v
```

L'archive GTFS analysée est fournie dans `sources/` : le producteur a depuis remplacé ce fichier en ligne. Son chemin et son empreinte attendue sont dans `config/ametis.json`.

## Limites et suite

- Une seule version du GTFS est analysée : le projet ne suit pas encore l'évolution de l'offre dans le temps.
- Les familles de service (régulier, scolaire, à la demande) sont lues dans les codes `service_id` propres à Ametis.
- Prochaine étape : rendre ces règles génériques et ajouter un second réseau de taille comparable.

## Source des données

Ametis, jeu de données [AMETIS](https://www.data.gouv.fr/datasets/ametis) sur data.gouv.fr, publication du 2 novembre 2026, [Licence Ouverte 2.0](https://github.com/etalab/licence-ouverte/blob/master/LO.md). Fond de carte © OpenStreetMap contributors. Analyse personnelle, sans lien avec le producteur.
