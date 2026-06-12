-- ============================================================
--  Analyse spatiale de l'industrie vidéoludique mondiale
--  Schéma PostGIS + requêtes d'analyse
--
--  Chargement (depuis la racine du projet) :
--    createdb geo_jv && psql geo_jv -c "CREATE EXTENSION postgis;"
--    ogr2ogr -f PostgreSQL PG:dbname=geo_jv \
--      data/processed/studios.geojson -nln studios -overwrite
-- ============================================================

-- 1. Densité par pays -----------------------------------------------------
SELECT pays, COUNT(*) AS studios
FROM studios
GROUP BY pays
ORDER BY studios DESC
LIMIT 20;

-- 2. Clusters métropolitains (DBSCAN spatial) ------------------------------
--    eps = 50 km en mètres (géographie), minpoints = 8 :
--    fait émerger les grands pôles (Tokyo, Montréal, Los Angeles…)
--    sans paramétrage par ville — la concentration parle d'elle-même.
WITH clusters AS (
  SELECT nom, ville, pays, region, wkb_geometry,
         ST_ClusterDBSCAN(ST_Transform(wkb_geometry, 3857), 50000, 8)
           OVER () AS cluster_id
  FROM studios
)
SELECT cluster_id,
       COUNT(*)                                   AS studios,
       MODE() WITHIN GROUP (ORDER BY ville)       AS ville_dominante,
       MODE() WITHIN GROUP (ORDER BY pays)        AS pays,
       ST_AsText(ST_Centroid(ST_Collect(wkb_geometry))) AS centre
FROM clusters
WHERE cluster_id IS NOT NULL
GROUP BY cluster_id
ORDER BY studios DESC
LIMIT 15;

-- 3. Poids régional par décennie (dynamique de l'industrie) ----------------
SELECT decennie, region, COUNT(*) AS creations
FROM studios
WHERE decennie BETWEEN 1950 AND 2020
GROUP BY decennie, region
ORDER BY decennie, creations DESC;

-- 4. Indice de concentration : part des 10 premières villes -----------------
WITH par_ville AS (
  SELECT ville, COUNT(*) AS n FROM studios
  WHERE ville IS NOT NULL GROUP BY ville
)
SELECT ROUND(100.0 * SUM(n) FILTER (WHERE rang <= 10) / SUM(n), 1)
         AS part_top10_villes_pct
FROM (SELECT n, RANK() OVER (ORDER BY n DESC) AS rang FROM par_ville) t;

-- 5. Distance moyenne au pôle le plus proche (isolement des studios) -------
--    Mesure la polarisation : un studio moyen est-il proche d'un hub ?
WITH hubs AS (
  SELECT ST_Centroid(ST_Collect(wkb_geometry)) AS geom
  FROM studios
  WHERE ville IN ('Tokyo','Montréal','Los Angeles','Londres','Paris',
                  'Séoul','Stockholm','San Francisco')
  GROUP BY ville
)
SELECT ROUND(AVG(d.km)::numeric, 0) AS distance_moyenne_km
FROM (
  SELECT (SELECT MIN(ST_DistanceSphere(s.wkb_geometry, h.geom)) / 1000
          FROM hubs h) AS km
  FROM studios s
) d;
