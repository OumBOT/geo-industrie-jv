#!/usr/bin/env python3
"""
03 — Consolidation : fusion IGDB × Wikidata, nettoyage, indicateurs.

- Rapproche les deux sources par nom normalisé ;
- Conserve la géolocalisation fine de Wikidata, enrichie du volume
  de production IGDB (nombre de jeux développés) quand le
  rapprochement aboutit ;
- Dérive les champs d'analyse : région mondiale, décennie de création ;
- Produit les fichiers prêts pour PostGIS et pour le web :
      data/processed/studios.geojson
      web/data/studios.geojson      (copie front)
      web/data/villes.json          (classement des villes)
      web/data/timeline.json        (créations par décennie et région)

Usage : python scripts/03_build_dataset.py
"""

import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REGIONS = {
    "Europe": ["France", "Royaume-Uni", "Allemagne", "Suède", "Finlande",
               "Pologne", "Espagne", "Italie", "Pays-Bas", "Danemark",
               "Norvège", "Belgique", "Autriche", "Suisse", "Tchéquie",
               "République tchèque", "Ukraine", "Russie", "Hongrie",
               "Roumanie", "Irlande", "Portugal", "Croatie", "Serbie",
               "Slovaquie", "Lituanie", "Estonie", "Lettonie", "Bulgarie",
               "Grèce", "Islande", "Biélorussie", "Slovénie"],
    "Amérique du Nord": ["États-Unis", "Canada", "Mexique",
                         "États-Unis d'Amérique"],
    "Asie": ["Japon", "Chine", "Corée du Sud", "Taïwan", "Inde",
             "Singapour", "Hong Kong", "Indonésie", "Malaisie", "Thaïlande",
             "Viêt Nam", "Vietnam", "Philippines"],
}


def region_of(pays: str | None) -> str:
    for region, liste in REGIONS.items():
        if pays in liste:
            return region
    return "Autres"


def norm(name: str | None) -> str:
    if not name:
        return ""
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    s = re.sub(r"\b(inc|ltd|llc|gmbh|co|corp|corporation|sa|sas|kk|kabushiki"
               r"|games?|studios?|entertainment|interactive|software)\b",
               "", s.lower())
    return re.sub(r"[^a-z0-9]", "", s)


def main() -> None:
    raw = ROOT / "data" / "raw"
    wikidata = json.loads((raw / "wikidata_studios.json").read_text())
    igdb_path = raw / "igdb_companies.json"
    igdb = json.loads(igdb_path.read_text()) if igdb_path.exists() else []
    igdb_by_name = {norm(c.get("name")): c for c in igdb}
    print(f"Wikidata : {len(wikidata)} studios géolocalisés")
    print(f"IGDB     : {len(igdb)} sociétés ({'fusion activée' if igdb else 'absent, fusion ignorée'})")

    # --- fusion + dédoublonnage par entité Wikidata -------------------------
    seen, feats = set(), []
    matched = 0
    for s in wikidata:
        if not s["nom"] or s["wikidata"] in seen:
            continue
        seen.add(s["wikidata"])
        ig = igdb_by_name.get(norm(s["nom"]))
        if ig:
            matched += 1
        annee = int(s["creation"]) if s["creation"] else None
        feats.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [s["lon"], s["lat"]]},
            "properties": {
                "nom": s["nom"],
                "ville": s["ville"],
                "pays": s["pays"],
                "region": region_of(s["pays"]),
                "creation": annee,
                "decennie": (annee // 10 * 10) if annee else None,
                "nb_jeux": len(ig.get("developed", [])) if ig else None,
                "wikidata": s["wikidata"],
            },
        })
    print(f"Fusion IGDB×Wikidata : {matched} rapprochements par nom")

    geo = {"type": "FeatureCollection", "features": feats}
    out = ROOT / "data" / "processed" / "studios.geojson"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(geo, ensure_ascii=False), encoding="utf-8")

    web = ROOT / "web" / "data"
    web.mkdir(parents=True, exist_ok=True)
    (web / "studios.geojson").write_text(json.dumps(geo, ensure_ascii=False),
                                         encoding="utf-8")

    # --- classement des villes ----------------------------------------------
    villes = defaultdict(lambda: {"n": 0, "pays": Counter(), "region": Counter()})
    for f in feats:
        p = f["properties"]
        if not p["ville"]:
            continue
        v = villes[p["ville"]]
        v["n"] += 1
        v["pays"][p["pays"]] += 1
        v["region"][p["region"]] += 1
    ranking = sorted(
        ({"ville": k, "studios": v["n"],
          "pays": v["pays"].most_common(1)[0][0] if v["pays"] else None,
          "region": v["region"].most_common(1)[0][0] if v["region"] else None}
         for k, v in villes.items()),
        key=lambda x: -x["studios"])
    (web / "villes.json").write_text(
        json.dumps(ranking[:40], ensure_ascii=False, indent=1), encoding="utf-8")

    # --- timeline : créations par décennie et région ------------------------
    timeline = defaultdict(Counter)
    for f in feats:
        p = f["properties"]
        if p["decennie"] and 1950 <= p["decennie"] <= 2020:
            timeline[p["decennie"]][p["region"]] += 1
    serie = [{"decennie": d, **dict(timeline[d])}
             for d in sorted(timeline)]
    (web / "timeline.json").write_text(
        json.dumps(serie, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"\n{len(feats)} studios consolidés")
    print(f"Top 5 villes : {[r['ville'] for r in ranking[:5]]}")
    print("Exports : data/processed/studios.geojson · web/data/*.json")


if __name__ == "__main__":
    main()
