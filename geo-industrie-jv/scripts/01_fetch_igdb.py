#!/usr/bin/env python3
"""
01 — Extraction IGDB : l'univers des sociétés de jeu vidéo.

Récupère l'ensemble des sociétés référencées par IGDB (nom, pays,
date de création, jeux développés), avec pagination et respect du
rate limit. Sortie brute, sans transformation.

Prérequis : un compte Twitch developer (https://dev.twitch.tv/console),
puis renseigner les identifiants dans un fichier .env à la racine :

    IGDB_CLIENT_ID=xxxx
    IGDB_CLIENT_SECRET=xxxx

Usage : python scripts/01_fetch_igdb.py
Sortie : data/raw/igdb_companies.json
"""

import json
import os
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent


def load_env() -> dict:
    env = {}
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    env.setdefault("IGDB_CLIENT_ID", os.environ.get("IGDB_CLIENT_ID", ""))
    env.setdefault("IGDB_CLIENT_SECRET", os.environ.get("IGDB_CLIENT_SECRET", ""))
    if not env["IGDB_CLIENT_ID"] or not env["IGDB_CLIENT_SECRET"]:
        raise SystemExit("Identifiants manquants : créer un fichier .env "
                         "(voir l'en-tête du script).")
    return env


def get_token(env: dict) -> str:
    r = requests.post("https://id.twitch.tv/oauth2/token", params={
        "client_id": env["IGDB_CLIENT_ID"],
        "client_secret": env["IGDB_CLIENT_SECRET"],
        "grant_type": "client_credentials",
    }, timeout=30)
    r.raise_for_status()
    return r.json()["access_token"]


def fetch_companies(env: dict, token: str) -> list:
    headers = {"Client-ID": env["IGDB_CLIENT_ID"],
               "Authorization": f"Bearer {token}"}
    out, offset, limit = [], 0, 500
    while True:
        body = (f"fields name, country, start_date, developed, url; "
                f"where developed != null; "
                f"limit {limit}; offset {offset};")
        r = requests.post("https://api.igdb.com/v4/companies",
                          headers=headers, data=body, timeout=60)
        r.raise_for_status()
        page = r.json()
        if not page:
            break
        out.extend(page)
        print(f"  {len(out)} sociétés récupérées…")
        offset += limit
        time.sleep(0.3)  # 4 req/s max
        if len(page) < limit:
            break
    return out


def main() -> None:
    env = load_env()
    token = get_token(env)
    companies = fetch_companies(env, token)

    out = ROOT / "data" / "raw" / "igdb_companies.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(companies, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print(f"\n{len(companies)} sociétés → {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
