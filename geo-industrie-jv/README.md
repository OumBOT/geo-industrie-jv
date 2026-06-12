# Géographie mondiale des studios de jeu vidéo

> Analyse spatiale d'une industrie créative mondialisée : où se produit le jeu vidéo, et pourquoi là.

L'industrie vidéoludique est l'un des secteurs culturels les plus mondialisés — mais sa production reste concentrée autour d'un nombre restreint de pôles métropolitains. Ce projet collecte, géolocalise et structure les données de studios issus de sources hétérogènes, pour interroger la répartition spatiale d'une industrie créative : **quels territoires produisent, quelles villes dominent, et comment ces pôles ont émergé dans le temps.**

**Démo en ligne :** _ajouter le lien Vercel ici après déploiement_

## Questions de recherche

- Où se concentrent les studios, et à quel point la production est-elle polarisée ?
- Quelles métropoles dominent (Tokyo, Montréal, Los Angeles, Londres, Séoul, Stockholm…), et avec quel poids relatif ?
- Comment la part de l'Europe, de l'Amérique du Nord et de l'Asie a-t-elle évolué décennie après décennie ?
- Comment une industrie créative s'ancre-t-elle dans les territoires (écosystèmes, fiscalité, formation) ?

## Pipeline

```
IGDB (API)          Wikidata (SPARQL)
univers des             sièges sociaux,
sociétés, volumes       villes, coordonnées
      │                     │
      └────► 03_build_dataset.py ◄────┘
             fusion · nettoyage · régions · décennies
                        │
        ┌───────────────┼───────────────────┐
   PostGIS          studios.geojson     web/data/*.json
   (clusters         (données           (classement villes,
    DBSCAN, SQL)      consolidées)       timeline)
                                              │
                                       web/index.html
                                       carte interactive MapLibre
```

```bash
pip install -r requirements.txt
python scripts/01_fetch_igdb.py      # nécessite des identifiants Twitch (.env)
python scripts/02_fetch_wikidata.py  # géolocalisation fine des sièges
python scripts/03_build_dataset.py   # consolidation + exports
```

Le dépôt inclut un **échantillon de 118 studios majeurs réels** (`data/raw/wikidata_studios.json`) permettant de faire tourner la chaîne et la carte sans identifiants. Lancer les scripts 01–02 remplace cet échantillon par les données exhaustives.

## Visualisations

1. **Carte des clusters** — agrégation spatiale dynamique des studios (MapLibre), couleur par grande région, zoom sur les pôles ;
2. **Classement des villes** — nombre de studios par métropole, cliquable pour voler vers le pôle ;
3. **Timeline** — créations de studios par décennie, empilées par région : la montée de l'Asie et de l'Europe du Nord se lit directement.

Filtrage croisé par région : désactiver une région recalcule la carte, les clusters, le classement et la timeline.

## Analyse spatiale (PostGIS)

`sql/analyses.sql` documente les requêtes d'analyse une fois les données chargées :
densité par pays, **détection de clusters par DBSCAN spatial** (`ST_ClusterDBSCAN`, rayon 50 km) qui fait émerger les pôles sans liste prédéfinie, dynamique régionale par décennie, et indice de concentration (part des 10 premières villes).

```bash
createdb geo_jv && psql geo_jv -c "CREATE EXTENSION postgis;"
ogr2ogr -f PostgreSQL PG:dbname=geo_jv data/processed/studios.geojson -nln studios -overwrite
psql geo_jv -f sql/analyses.sql
```

## Lancer la carte en local

```bash
cd web && python -m http.server 8000   # puis http://localhost:8000
```

## Stack

Python · API REST (IGDB) · SPARQL (Wikidata) · PostgreSQL/PostGIS · MapLibre GL JS · Chart.js

## Limites et pistes

- Le rapprochement IGDB×Wikidata par nom normalisé est imparfait (homonymies, filiales) — une réconciliation par identifiants externes Wikidata (P5794, id IGDB) l'améliorerait ;
- La maille « siège social » masque les studios multi-sites ;
- À venir : spécialisation par genre selon les régions, corrélation avec les dispositifs de crédit d'impôt (Québec, France, Royaume-Uni).

---

*Oumar Franck Surena — [Portfolio](https://3d-prompt-scope-portfolio-v13.vercel.app/) · [LinkedIn](https://www.linkedin.com/in/oumar-surena-78071a317) · [GitHub](https://github.com/OumBOT)*
