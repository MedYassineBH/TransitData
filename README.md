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

## Le même pipeline, quatre réseaux

Le pipeline n'est pas écrit pour Amiens : chaque réseau n'a besoin que d'un fichier `config/<réseau>.json`. Il tourne aujourd'hui sur quatre réseaux de taille comparable, chacun testé par la CI.

| | Amiens | Besançon | Dijon | Metz |
|---|---:|---:|---:|---:|
| Courses par jour (moyenne) | 1 171 | 2 173 | 2 931 | 2 289 |
| Lignes régulières | 19 | 117 | 37 | 55 |
| Lignes fortes | 4 Nemo (bus) | 2 trams | 2 trams | 2 Mettis (bus) |
| Attente médiane, lignes fortes, en semaine | 12 min | 11 min | 7 min | 10 min |
| Attente médiane, lignes fortes, le dimanche | 60 min | 20 min | 14 min | 31 min |
| Offre du dimanche face à la semaine (réseau régulier) | -79 % | -83 % | -71 % | -72 % |
| Jours analysés | 182 | 56 | 56 | 31 |

Amiens se distingue le dimanche : ses lignes fortes passent toutes les heures, quand les trams de Dijon et de Besançon gardent un passage toutes les 15 à 20 minutes. Les périodes analysées diffèrent (voir les limites).

Ce que les nouveaux réseaux ont obligé à rendre générique :

- **Familles de service.** Ametis code la famille dans `service_id` (`AMI:`, `SCO:`, `RSG:`), Ginko marque le transport à la demande par le type de ligne 715. Une table de règles par réseau (`dbt/seeds/service_family_rules.csv`) classe chaque course en Régulier, Scolaire ou À la demande.
- **Colonnes facultatives.** Divia ne publie pas `route_text_color` : l'extraction ajoute les colonnes absentes et les modèles appliquent la valeur par défaut de la norme GTFS.
- **Calendriers.** Ginko, Divia et Le Met' n'utilisent que `calendar_dates`.
- **Courses en double.** Ginko publie la même course sous deux services actifs le même jour (22 000 doublons). Un test dbt l'a détectée : l'attente tombait à 0 minute. Les copies venant de services différents sont maintenant écartées.
- **Période complète.** Le GTFS Ginko couvre neuf mois, mais seules huit semaines contiennent toutes les lignes. La période d'analyse se règle dans la configuration du réseau.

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
- **Testé.** 89 modèles et tests dbt : clés uniques, relations, horaires chronologiques, et tests de non-régression qui comparent les sorties aux chiffres vérifiés à la main. À chaque modification, GitHub Actions rejoue tout le pipeline sur une machine neuve, à partir de l'archive GTFS conservée dans `sources/` et vérifiée par son empreinte.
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

python scripts\run_pipeline.py                     # les quatre réseaux
python scripts\run_pipeline.py config\ametis.json  # un seul réseau
python scripts\fetch_basemap.py                    # fond de carte d'Amiens

python -m unittest discover -s tests -v
```

Pour chaque réseau, `run_pipeline.py` vérifie l'archive, l'enregistre en Bronze, extrait les tables, lance `dbt build` dans une base DuckDB propre au réseau (`data/<réseau>.duckdb`) et exporte la couche Gold. Les archives analysées sont fournies dans `sources/`, car les producteurs remplacent leurs fichiers en ligne : l'adresse d'origine de l'archive Ametis renvoie déjà une erreur 404.

## Limites et suite

- Une seule version du GTFS est analysée par réseau : le projet ne suit pas encore l'évolution de l'offre dans le temps.
- Les périodes ne se recouvrent pas toutes : six mois pour Amiens, huit semaines pour Besançon et Dijon, un mois de vacances de Noël compris pour Metz. Les médianes de Metz sont donc plus fragiles.
- Seul Amiens distingue ses services scolaires dans le GTFS ; ailleurs, ils comptent dans le réseau régulier.
- Le tableau de bord Power BI ne montre encore qu'Amiens.

## Source des données

Ametis, jeu de données [AMETIS](https://www.data.gouv.fr/datasets/ametis) sur data.gouv.fr, publication du 2 novembre 2026, [Licence Ouverte 2.0](https://github.com/etalab/licence-ouverte/blob/master/LO.md). Fond de carte © OpenStreetMap contributors. Analyse personnelle, sans lien avec le producteur.
