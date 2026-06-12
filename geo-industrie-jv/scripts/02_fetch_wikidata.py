#!/usr/bin/env python3
"""
02 — Géolocalisation via Wikidata : sièges, villes, coordonnées.

IGDB connaît le pays des sociétés, mais pas leur ville. Wikidata
référence les développeurs de jeux vidéo (Q210167) avec leur siège
social (P159) et ses coordonnées (P625) — la maille fine nécessaire
à l'analyse des clusters métropolitains.

Usage : python scripts/02_fetch_wikidata.py
Sortie : data/raw/wikidata_studios.json
"""

import json
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
ENDPOINT = "https://query.wikidata.org/sparql"

# Développeurs ET éditeurs de jeux vidéo, avec siège localisé
SPARQL = """
SELECT DISTINCT ?studio ?studioLabel ?cityLabel ?countryLabel
                ?coord ?inception WHERE {
  { ?studio wdt:P31/wdt:P279* wd:Q210167 . }     # video game developer
  UNION
  { ?studio wdt:P31/wdt:P279* wd:Q1137109 . }    # video game publisher
  ?studio wdt:P159 ?hq .
  ?hq wdt:P625 ?coord .
  OPTIONAL { ?studio wdt:P159 ?city . ?city rdfs:label ?cityLabel
             FILTER(LANG(?cityLabel) = "fr" || LANG(?cityLabel) = "en") }
  OPTIONAL { ?studio wdt:P17 ?country . ?country rdfs:label ?countryLabel
             FILTER(LANG(?countryLabel) = "fr") }
  OPTIONAL { ?studio wdt:P571 ?inception . }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "fr,en". }
}
"""


def main() -> None:
    print("Requête SPARQL Wikidata (peut prendre 1 à 2 minutes)…")
    r = requests.get(ENDPOINT, params={"query": SPARQL, "format": "json"},
                     headers={"User-Agent": "geo-industrie-jv/1.0 (portfolio)"},
                     timeout=300)
    r.raise_for_status()
    rows = r.json()["results"]["bindings"]

    studios = []
    for b in rows:
        coord = b.get("coord", {}).get("value", "")  # "Point(lon lat)"
        if not coord.startswith("Point("):
            continue
        lon, lat = map(float, coord[6:-1].split())
        studios.append({
            "wikidata": b["studio"]["value"].rsplit("/", 1)[-1],
            "nom": b.get("studioLabel", {}).get("value"),
            "ville": b.get("cityLabel", {}).get("value"),
            "pays": b.get("countryLabel", {}).get("value"),
            "lat": lat, "lon": lon,
            "creation": (b.get("inception", {}).get("value") or "")[:4] or None,
        })

    out = ROOT / "data" / "raw" / "wikidata_studios.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(studios, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print(f"{len(studios)} studios géolocalisés → {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
