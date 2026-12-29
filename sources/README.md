# Archives GTFS sources

Copie exacte des archives analysées, pour que le pipeline reste reproductible
même quand le producteur remplace son fichier en ligne (l'adresse d'origine
de l'archive Ametis du 2 novembre 2026 renvoie désormais une erreur 404).

| Fichier | Producteur | Publication | SHA-256 |
|---|---|---|---|
| `ametis/gtfs-2026-11-02.zip` | Ametis (Amiens) | 2 novembre 2026 | `ce3bde49251e52c2aed992b85ae7ffc935f7d70d8263eaec2957f659bc100444` |
| `ginko/gtfs-2026-12-29.zip` | Ginko (Besançon) | 29 décembre 2026 | `8138cad2b34dfb7bf433b598cce672dbd3db5e39ac47f9b741c8c2a6f42a1448` |
| `divia/gtfs-2026-12-21.zip` | DiviaMobilités (Dijon) | 21 décembre 2026 | `a7115208fa70aeb10d09879926d75a07909c6dbe19e2cf5f8f540c8142b13437` |
| `lemet/gtfs-2026-12-28.zip` | LE MET' (Metz) | 28 décembre 2026 | `e541a8a715e30e08c933cb832cb45405526fe96cc3a9bd626bc1a5f6494de44f` |

Données publiées sur data.gouv.fr (liens dans `config/<réseau>.json`) sous
[Licence Ouverte 2.0](https://github.com/etalab/licence-ouverte/blob/master/LO.md),
qui autorise leur rediffusion avec mention de la source. Fichiers non modifiés.
