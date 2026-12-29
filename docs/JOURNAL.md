# Journal de construction

Le détail étape par étape du projet, avec les commandes, les choix et les vérifications. La présentation du projet est dans le [README](../README.md).

## Étape 1 — Identifier et inspecter la source

Objectif : retrouver exactement l’archive auditée, vérifier son intégrité et inventorier ses fichiers avant les transformations.

Depuis le dossier transitdata, exécuter :

```powershell
python scripts/inspect_source.py
```

Python 3.13.7 a été détecté. Cette étape utilise uniquement sa bibliothèque standard.

Le fichier config/ametis.json contient la provenance, la licence, l’URL de la publication du 2 novembre 2026 et son empreinte attendue. Le chemin local est résolu par rapport au fichier de configuration. Il pointe vers la copie déjà téléchargée dans le dossier parent du projet. Pour reproduire ailleurs, télécharger cette URL et adapter local_archive à l’emplacement choisi.

Le script vérifie l’empreinte SHA-256, la présence des fichiers centraux et d’au moins un calendrier, puis lit les CSV contenus dans le ZIP. Il affiche un inventaire JSON. Une erreur produit un message et un code de sortie 1. Il lit directement l’archive sans extraction.

Résultats attendus sur cette copie : 42 lignes, 7 174 modèles de courses, 1 452 entrées d’arrêts et 239 531 enregistrements horaires. Les arrêts comprennent des points d’arrêt et des stations parentes. Les courses doivent ensuite être associées aux dates de service pour obtenir une offre journalière.

Limites de cette étape : contrôle structurel et empreinte de la copie auditée. Les relations, calendriers et règles métier seront traités dans les étapes suivantes. Le script impose les fichiers à la racine du ZIP, conformément au périmètre initial.

## Étape 2 — Enregistrer une version Bronze

Depuis le dossier transitdata :

```powershell
python scripts/ingest_bronze.py
python -m unittest discover -s tests -v
```

Cette étape réutilise la copie locale auditée. Le script copie le ZIP dans un dossier temporaire, vérifie cette copie avec la logique de l’étape 1, puis écrit son manifeste. Le dossier est renommé vers sa destination finale une fois ces deux fichiers prêts.

Organisation des données produites :

```text
data/bronze/<source_id>/<sha256>/
    archive.zip
    manifest.json
```

Le SHA-256 identifie le contenu exact. Une relance sur la même archive vérifie le dossier existant et conserve le manifeste d’origine. Une copie existante altérée déclenche une erreur. Le chemin de sortie est indépendant du répertoire courant et peut être choisi avec --output. Le chemin de l’archive source reste relatif au fichier de configuration.

Le manifeste contient la source, le producteur, les URL, la licence, la date de publication déclarée, l’empreinte, la taille et l’inventaire mesurés. ingested_at_utc est l’heure d’enregistrement dans Bronze fournie par l’horloge système. Cette heure est distincte de la publication du producteur et du téléchargement initial. ingestion_method indique local_copy.

Les tests ciblent la relance sans modification, le refus d’une source modifiée, la détection d’une copie Bronze altérée, l’échec de publication et un identifiant de source invalide. Ils utilisent de petites archives synthétiques pour tester le stockage. La conformité métier GTFS sera contrôlée dans les étapes suivantes.

Pour comprendre le code, lire ingest_bronze dans scripts/ingest_bronze.py, puis inspect_archive dans scripts/inspect_source.py. Le premier organise la conservation de la version et le second contrôle le ZIP et produit son inventaire. Le dossier data est ignoré par Git.

Limite actuelle : l’archive doit déjà être disponible localement. Le téléchargement automatisé et l’historisation de nouvelles publications seront ajoutés dans une étape ultérieure. Les transformations dbt et les restitutions appartiennent aux étapes suivantes.

## Étape 3 — Tables Parquet et modèles dbt

Objectif : remplacer le calcul date par date par un modèle dbt qui calcule l'offre programmée pour toutes les dates du GTFS, avec des tests automatiques.

Installer les dépendances puis lancer, depuis le dossier transitdata :

```powershell
python -m pip install -r requirements.txt
python scripts/extract_tables.py
cd dbt
dbt build
cd ..
```

`extract_tables.py` lit l'instantané Bronze et écrit une table Parquet par fichier GTFS utile dans `data/tables/<source_id>/<sha256>/`. Toutes les colonnes restent en texte. Le nombre de lignes de chaque table est comparé au manifeste Bronze. L'écriture passe par un dossier temporaire, remplacé seulement si tout a réussi.

`dbt build` crée la base `data/transitdata.duckdb`, construit les modèles et lance les tests :

```text
dbt/models/
    staging/        stg_routes, stg_trips, stg_calendar, stg_calendar_dates : typage et renommage
    intermediate/   int_service_dates : dates de circulation de chaque service
    marts/          fct_daily_route_offer : courses programmées par date et par ligne
```

`int_service_dates` applique la règle GTFS : jours cochés dans calendar sur la période de validité, plus les ajouts de calendar_dates, moins les retraits.

Tests : unicité et non-nullité des identifiants, lien course → ligne, valeurs autorisées, une seule ligne par date et par ligne dans la table finale. Le test `assert_daily_offer_matches_exploration` vérifie que dbt retrouve les chiffres publiés plus bas (1 450, 1 436, 1 016 et 315 courses). Résultat sur cette version : 6 modèles et 19 tests réussis.

La table finale couvre 182 dates, du 1er novembre 2026 au 1er mai 2027. Exemple visible grâce aux exceptions : le mercredi 11 novembre 2026, férié, présente 315 courses sur 14 lignes, comme un dimanche, au lieu d'environ 1 450 un mercredi ordinaire.

Les scripts `explore_calendars.py` et `compare_days.py` restent disponibles comme trace de l'exploration. La base DuckDB, `data/tables` et les dossiers `dbt/target` et `dbt/logs` sont générés et ne doivent pas être versionnés.

Limite : l'instantané analysé est fixé par `source_id` et `snapshot_sha` dans `dbt/dbt_project.yml`. Les six indicateurs et l'usage de stop_times viennent à l'étape suivante.

## Étape 4a — Horaires, premiers et derniers départs

Objectif : lire `stop_times` et calculer les deux premiers indicateurs, par date, par ligne et par famille de service.

```powershell
cd dbt
dbt build
cd ..
```

Nouveaux éléments :

- `macros/gtfs_time.sql` : `gtfs_time_to_seconds` convertit `HH:MM:SS` en secondes depuis minuit du jour de service. Un horaire GTFS peut dépasser 24 h (`24:37:00` = 0 h 37 le lendemain, pour une course du jour précédent). `seconds_to_hhmm` le réaffiche en conservant les heures supérieures à 24.
- `stg_stop_times` : un passage d'une course à un arrêt, horaires en secondes.
- `int_trips` : une ligne par course avec son premier départ et sa dernière arrivée.
- `fct_daily_route_span` : grain date × ligne × famille de service. Courses programmées, premier et dernier départ.

Familles déduites du préfixe de `service_id` : `AMI` réseau régulier, `SCO` scolaire, `RSG` transport à la demande (mention TAD). Les courses à la demande figurent dans les horaires mais ne circulent que sur réservation : elles sont séparées pour ne pas surestimer l'offre.

Nouveaux tests : chaque passage appartient à une course existante, les horaires d'une course sont chronologiques, et la somme des courses par famille est égale à `fct_daily_route_offer` pour chaque date et chaque ligne. Résultat : 37 modèles et tests réussis.

Exemple, mardi 3 novembre 2026 : 1 279 courses régulières (AMI) sur 20 lignes, 140 courses à la demande (RSG) et 31 courses scolaires (SCO). Les 1 450 courses publiées plus haut regroupent ces trois familles. Premier départ régulier à 03:42 et dernier à 24:04, sur la ligne N2.

## Étape 4b — Intervalles, passages par heure et desserte en soirée

```powershell
cd dbt
dbt build
cd ..
```

Nouveaux modèles :

- `stg_stops` : arrêts typés. `location_type` 0 = point d'arrêt, 1 = station regroupant plusieurs points.
- `int_stop_departures` : une ligne par course, jour et arrêt où la montée est possible sans réservation (`pickup_type = 0`).
- `fct_route_headways` (indicateur 3) : intervalle médian et maximal entre deux départs, par date, ligne et sens, de 07:00 à 19:00, réseau régulier. Mesuré à l'arrêt de référence, c'est-à-dire l'arrêt le plus desservi de la ligne dans ce sens ce jour-là.
- `fct_hourly_departures` (indicateur 5) : courses qui démarrent à chaque heure, par date, ligne et famille.
- `fct_evening_stop_coverage` (indicateur 6) : part des points d'arrêt du réseau régulier desservis au moins une fois après 21:00, parmi ceux desservis ce jour-là.

Tests ajoutés : intervalles positifs et médian inférieur ou égal au maximal, répartition horaire cohérente avec `fct_daily_route_span`, part comprise entre 0 et 1, une ligne par date dans la couverture du soir. Résultat : 51 modèles et tests réussis.

Exemples sur la version du 2 novembre 2026 :

- Ligne N2 : un bus toutes les 12 minutes (médiane) le mardi 3 novembre, 15 minutes le samedi 7 et 60 minutes le dimanche 8.
- Soirée : 382 des 741 points d'arrêt desservis le mardi le sont encore après 21:00 (51,6 %). Le dimanche, la part monte à 57,6 %, mais sur 457 points seulement : la part dépend du dénominateur choisi.

Limites : l'arrêt de référence peut changer d'un jour à l'autre ; la fenêtre 07:00-19:00 et le seuil de 21:00 sont des choix documentés, modifiables en tête des modèles.

## Étape 4c — Évolution de l'offre le week-end

`fct_route_daytype_offer` (indicateur 4) : pour chaque ligne et chaque famille, le nombre médian de courses en semaine, le samedi et le dimanche sur toute la période, et la variation du week-end par rapport à la semaine.

- La médiane rend la comparaison robuste aux jours fériés et aux vacances.
- Une ligne absente un jour compte pour 0 course ce jour-là : un produit cartésien dates × lignes complète les jours sans service avant le calcul.
- La variation est vide quand la ligne ne roule pas en semaine.

Tests ajoutés : une ligne par ligne de bus et par famille, aucune baisse inférieure à -100 %. Résultat : 55 modèles et tests réussis.

Réseau régulier (AMI), somme des médianes par ligne : 1 279 courses en semaine, 931 le samedi (-27 %) et 263 le dimanche (-79 %). Neuf lignes régulières ne circulent pas le dimanche : 8, 9, 10, 11, 12, 14, 15, 16 et CDV.

Les six indicateurs prévus sont désormais calculés.

## Étape 5 — Couche Gold et tableau de bord Power BI

```powershell
cd dbt
dbt build
cd ..
python scripts/export_gold.py
```

dbt ajoute deux dimensions : `dim_routes` (libellés et couleur de chaque ligne) et `dim_dates` (jour, type de jour et mois en français). `export_gold.py` ouvre la base en lecture seule et exporte les dimensions et les tables de faits en Parquet dans `data/gold/<source_id>/<sha256>/`. Power BI lit ces fichiers sans pilote supplémentaire. Résultat : 61 modèles et tests réussis, 7 tables exportées.

Modèle Power BI en étoile :

```text
dim_dates (service_date) 1 ──* fct_daily_route_span, fct_route_headways,
                               fct_hourly_departures, fct_evening_stop_coverage
dim_routes (route_id)    1 ──* fct_daily_route_span, fct_route_headways,
                               fct_hourly_departures, fct_route_daytype_offer
```

Le fichier `.pbix` n'est pas versionné tant qu'il n'est pas finalisé ; les mesures DAX sont documentées ci-dessous.

```DAX
Courses = SUM ( fct_daily_route_span[trip_count] )
Courses par jour = DIVIDE ( [Courses], DISTINCTCOUNT ( dim_dates[service_date] ) )
Attente médiane (min) = MEDIAN ( fct_route_headways[median_headway_minutes] )
Attente max (min) = MAX ( fct_route_headways[max_headway_minutes] )
Arrêts desservis = SUM ( fct_evening_stop_coverage[stops_served] )
Arrêts desservis après 21 h = SUM ( fct_evening_stop_coverage[stops_served_evening] )
Part desservie en soirée = DIVIDE ( [Arrêts desservis après 21 h], [Arrêts desservis] )
```

`Courses par jour` divise par le nombre de jours de la période filtrée, y compris les jours sans course.

## Étape 5b — Données de la carte du réseau

```powershell
python scripts/extract_tables.py
cd dbt
dbt build
cd ..
python scripts/export_gold.py
```

`extract_tables.py` extrait désormais aussi `shapes.txt`, le tracé GPS des lignes. dbt ajoute :

- `stg_shapes` : points GPS ordonnés de chaque tracé.
- `dim_stops` : points d'arrêt avec latitude, longitude et station de rattachement.
- `fct_route_shape_points` : points des tracés rattachés à leur ligne, pour la couche de tracés du visuel Azure Maps (chemin = `shape_id`, ordre = `point_sequence`).
- `fct_stop_daily_departures` : départs par date, point d'arrêt et famille, pour les colonnes 3D.

Un test a détecté des points en double : un même tracé sert au réseau régulier et au transport à la demande. La famille a donc été retirée de `fct_route_shape_points`. Résultat : 72 modèles et tests réussis, 10 tables exportées.

Arrêts les plus desservis par le réseau régulier, en moyenne sur la période : Alsace Lorraine (554 départs par jour), Otages (413), Résidence du Thil (378).

## Étape 5c — Couleurs des lignes et carte en relief

But : quand on choisit une ligne dans un segment (par exemple N2), tout le rapport prend la
couleur officielle de cette ligne (rouge pour N2, vert pour N3…), et la carte montre ses arrêts
en colonnes 3D.

Ce qui change dans les données :

- `dim_routes` gagne trois colonnes, calculées à partir du GTFS :
  - `route_text_color_hex` : couleur de texte lisible sur la ligne (champ `route_text_color` du GTFS) ;
  - `route_color_soft_hex` : la couleur de la ligne éclaircie (55 % de blanc), pour le week-end ;
  - `route_label` : « N2 · La Paix <> IUT P+R ».
- Nouveau modèle `fct_stop_route_departures` : départs par date, arrêt **et ligne**. Relié à
  `dim_routes`, il permet au segment Ligne de filtrer la carte.
- Nouveau test `assert_stop_route_departures_match` : détailler par ligne ne perd ni n'invente
  aucun départ (la somme par ligne égale `fct_stop_daily_departures`).
- `export_gold.py` exporte 11 tables.

Commandes (depuis `transitdata\`, venv activé) :

```powershell
python scripts\extract_tables.py
cd dbt
dbt build          # attendu : PASS=78
cd ..
python scripts\export_gold.py
```

Dans Power BI : Accueil > Actualiser, puis charger `fct_stop_route_departures.parquet` comme les
autres tables, et la relier à `dim_routes` (route_id), `dim_stops` (stop_id) et `dim_dates` (service_date).

Mesures DAX (à créer dans la table `dim_routes`) :

```DAX
Couleur ligne =
COALESCE ( SELECTEDVALUE ( dim_routes[route_color_hex] ), "#22364F" )

Couleur ligne douce =
COALESCE ( SELECTEDVALUE ( dim_routes[route_color_soft_hex] ), "#9AA9BC" )

Couleur texte ligne =
COALESCE ( SELECTEDVALUE ( dim_routes[route_text_color_hex] ), "#FFFFFF" )

Couleur barre jour =
IF ( SELECTEDVALUE ( dim_dates[day_type] ) = "Semaine", [Couleur ligne], [Couleur ligne douce] )

Ligne choisie =
IF ( HASONEVALUE ( dim_routes[route_short_name] ), SELECTEDVALUE ( dim_routes[route_short_name] ), "Toutes les lignes" )

Parcours choisi =
IF ( HASONEVALUE ( dim_routes[route_short_name] ), SELECTEDVALUE ( dim_routes[route_long_name] ), "Choisissez une ligne" )

Arrêt le plus desservi =
VAR top_stop =
    TOPN ( 1, VALUES ( dim_stops[stop_name] ),
           CALCULATE ( SUM ( fct_stop_route_departures[departure_count] ) ) )
RETURN CONCATENATEX ( top_stop, dim_stops[stop_name], ", " )
```

`SELECTEDVALUE` ne renvoie la couleur que lorsqu'une seule ligne est dans le contexte : une ligne
choisie dans le segment, ou une barre d'un graphique par ligne. Sinon, la couleur par défaut
(bleu nuit `#22364F`) s'applique. Les couleurs se posent avec le bouton **fx** :
Mettre en forme > Colonnes (ou Barres, Valeur de légende, Arrière-plan) > fx >
Style de format : **Valeur du champ** > champ : la mesure.

Carte Azure Maps : style **Nuit**, inclinaison 45°. Couche des tracés depuis
`fct_route_shape_points`, couche « Graphique à barres 3D » depuis `dim_stops` (latitude, longitude)
avec la hauteur = somme de `departure_count` de `fct_stop_route_departures`, couleur fx = [Couleur ligne].

## Parcours prévu

1. Configuration et inspection de la source.
2. Ingestion Bronze avec archive et manifeste de provenance.
3. Transformations SQL/dbt et stockage Parquet avec DuckDB.
4. Calcul et vérification des six indicateurs retenus.
5. Restitution BI et démonstration publique.
6. Vérifications automatiques et épreuve de réutilisabilité sur un second GTFS audité.

Les six indicateurs retenus sont les courses programmées, les premiers et derniers départs, les intervalles médians et maximaux, l’évolution de l’offre le week-end, les passages par heure et la part des points d’arrêt desservis en soirée.

## Source des données

Ametis, jeu de données AMETIS sur data.gouv.fr, Licence Ouverte 2.0. Publication du 2 novembre 2026, copie initialement téléchargée le 5 novembre 2026. Analyse personnelle sans caution du producteur.

- https://www.data.gouv.fr/datasets/ametis
- https://github.com/etalab/licence-ouverte/blob/master/LO.md

## Premiers résultats : offre programmée Ametis

Source : archive GTFS Ametis publiée le 2 novembre 2026.
Analyse des courses programmées, toutes catégories de services confondues.

| Date | Courses programmées | Lignes actives |
|---|---:|---:|
| 2026-11-03 | 1450 | 39 |
| 2026-11-04 | 1436 | 39 |
| 2026-11-07 | 1016 | 29 |
| 2026-11-08 | 315 | 14 |

Par rapport au mardi 3 novembre :
- Le samedi présente 29,93 % de courses en moins.
- Le dimanche présente 78,28 % de courses en moins.
- Le samedi, 12 lignes actives le mardi sont absentes,
  tandis que 2 autres lignes sont actives : 39 - 12 + 2 = 29.

Ces résultats concernent les dates étudiées et cette version du GTFS.
Ils ne mesurent ni la fréquentation, ni la ponctualité,
ni les courses réellement effectuées.
Une seule comparaison ne permet pas de généraliser à tous les week-ends.

### Reproduire une comparaison

Générer les exports :

    python scripts/explore_calendars.py --date 20261103
    python scripts/explore_calendars.py --date 20261107

Comparer les journées :

    python scripts/compare_days.py --reference 20261103 --comparison 20261107

Exécuter les tests :

    python -m unittest discover -s tests -v

Ces commandes sont à lancer depuis le dossier transitdata,
avec l'environnement virtuel activé.
## Étapes 5d à 5g — Rapport final et carte

- **5d** : `fct_route_evening_coverage` (date × ligne, arrêts desservis et desservis après 21 h), pour que la part du soir réagisse au segment Ligne sans double comptage.
- **5e** : `fct_map_points`, une seule table pour la carte : les tracés des 19 lignes régulières et leurs arrêts. Visuel Python `powerbi/carte_relief.py` (matplotlib + Pillow) : vue inclinée, colonnes 3D quand une ligne est choisie. Azure Maps exige un compte professionnel Microsoft, d'où ce choix.
- **5f** : `scripts/fetch_basemap.py` télécharge une fois les tuiles OpenStreetMap (zoom 14) du périmètre du réseau, avec cache local et reprises. Le fond est incliné sous les tracés par une transformation affine.
- **5g** : les quais d'un même arrêt sont fusionnés par nom de station (712 arrêts au lieu de quais doublés), pour que les colonnes ne se chevauchent plus.

Résultat : 86 modèles et tests dbt réussis, 13 tables Gold exportées.

## Étape 6 — Intégration continue et trois nouveaux réseaux

**6a.** `.github/workflows/pipeline.yml` rejoue tout le pipeline sur une machine neuve à chaque modification. Premier constat : l'adresse data.gouv de l'archive Ametis du 2 novembre 2026 renvoie 404, car le producteur a remplacé son fichier. Les archives analysées sont donc conservées dans `sources/`, avec leur empreinte.

**6b et 6c.** Trois réseaux sous Licence Ouverte 2.0 ont été ajoutés : Ginko (Besançon), Divia (Dijon) et Le Met' (Metz). Twisto (Caen) a été écarté : jeu de données archivé, licence non précisée.

- `scripts/run_pipeline.py` enchaîne les étapes pour un ou plusieurs fichiers `config/<réseau>.json`, avec une base DuckDB par réseau (variable `TRANSITDATA_DUCKDB` lue par `dbt/profiles.yml`).
- `dbt/seeds/service_family_rules.csv` : familles de service par réseau (préfixe de `service_id` ou type de ligne). Valeurs : Régulier, Scolaire, À la demande. Les modèles filtrent sur « Régulier » au lieu de « AMI ».
- `extract_tables.py` ajoute les colonnes facultatives absentes ; les modèles de staging appliquent les valeurs par défaut de la norme (`pickup_type` vide = 0, `location_type` vide = 0).
- `int_trip_dates` : une ligne par course et par jour. Les copies d'une même course publiées sous deux services actifs le même jour (Ginko) sont écartées ; deux courses identiques d'un même service restent (renfort scolaire T39 à Amiens).
- `fct_route_headways` mesure l'écart entre heures de passage distinctes : deux bus à la même minute ne réduisent pas l'attente (ligne D403 à Besançon).
- `dim_dates` ne garde que les jours où au moins une course circule (Divia déclare un service fictif du 1er décembre au 1er mars).
- Période d'analyse facultative par réseau (`analysis_start`, `analysis_end`) : Ginko n'est complet que du 21 décembre 2026 au 14 février 2027.
- Le test de non-régression sur les chiffres d'Amiens ne s'exécute que pour Ametis.

Résultat : 89 modèles et tests pour Amiens, 88 pour chacun des trois autres réseaux, tous réussis. Les chiffres d'Amiens sont inchangés.
