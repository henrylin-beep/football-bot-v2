"""
api_football.py — Wrapper pour API-Football (RapidAPI)
Gère tous les appels à l'API avec cache et gestion d'erreurs.
"""

import requests
import time
import json
import os
from datetime import datetime, timedelta
from config import RAPIDAPI_KEY, RAPIDAPI_HOST

BASE_URL = "https://api-football-v1.p.rapidapi.com/v3"
HEADERS = {
    "X-RapidAPI-Key": RAPIDAPI_KEY,
    "X-RapidAPI-Host": RAPIDAPI_HOST,
}

CACHE_DIR = ".cache"
os.makedirs(CACHE_DIR, exist_ok=True)


def _cache_path(key: str) -> str:
    safe = key.replace("/", "_").replace("?", "_").replace("&", "_")
    return os.path.join(CACHE_DIR, f"{safe}.json")


def _load_cache(key: str, ttl_minutes: int = 60):
    path = _cache_path(key)
    if not os.path.exists(path):
        return None
    modified = datetime.fromtimestamp(os.path.getmtime(path))
    if datetime.now() - modified > timedelta(minutes=ttl_minutes):
        return None
    with open(path) as f:
        return json.load(f)


def _save_cache(key: str, data):
    with open(_cache_path(key), "w") as f:
        json.dump(data, f)


def _get(endpoint: str, params: dict = None, cache_ttl: int = 60):
    """Appel GET avec cache et retry automatique."""
    cache_key = endpoint + str(sorted((params or {}).items()))
    cached = _load_cache(cache_key, cache_ttl)
    if cached:
        return cached

    for attempt in range(3):
        try:
            resp = requests.get(
                f"{BASE_URL}/{endpoint}",
                headers=HEADERS,
                params=params,
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()
            _save_cache(cache_key, data)
            return data
        except requests.exceptions.RequestException as e:
            print(f"[API] Erreur tentative {attempt+1}/3 : {e}")
            time.sleep(2 ** attempt)

    return None


# ── Fonctions publiques ──────────────────────────────────────

def get_fixtures_today(league_ids: list = None, country: str = None) -> list:
    """Récupère tous les matchs du jour."""
    today = datetime.now().strftime("%Y-%m-%d")
    params = {"date": today, "timezone": "Europe/Paris"}

    if league_ids:
        # API-Football ne supporte qu'une ligue à la fois par appel
        all_fixtures = []
        for lid in league_ids:
            params["league"] = lid
            data = _get("fixtures", params, cache_ttl=30)
            if data and data.get("response"):
                all_fixtures.extend(data["response"])
        return all_fixtures
    else:
        data = _get("fixtures", params, cache_ttl=30)
        return data.get("response", []) if data else []


def get_team_statistics(team_id: int, league_id: int, season: int) -> dict:
    """Stats de la saison pour une équipe."""
    data = _get("teams/statistics", {
        "team": team_id,
        "league": league_id,
        "season": season,
    }, cache_ttl=360)
    return data.get("response", {}) if data else {}


def get_head_to_head(team1_id: int, team2_id: int, last: int = 10) -> list:
    """Historique des confrontations directes."""
    data = _get("fixtures/headtohead", {
        "h2h": f"{team1_id}-{team2_id}",
        "last": last,
    }, cache_ttl=1440)
    return data.get("response", []) if data else []


def get_team_form(team_id: int, last: int = 10) -> list:
    """Derniers matchs d'une équipe."""
    data = _get("fixtures", {
        "team": team_id,
        "last": last,
        "status": "FT",
    }, cache_ttl=120)
    return data.get("response", []) if data else []


def get_standings(league_id: int, season: int) -> list:
    """Classement d'une ligue."""
    data = _get("standings", {
        "league": league_id,
        "season": season,
    }, cache_ttl=720)
    if not data or not data.get("response"):
        return []
    try:
        return data["response"][0]["league"]["standings"][0]
    except (IndexError, KeyError):
        return []


def get_leagues(country: str = None) -> list:
    """Liste de toutes les ligues disponibles."""
    params = {}
    if country:
        params["country"] = country
    data = _get("leagues", params, cache_ttl=1440 * 7)
    return data.get("response", []) if data else []


def get_current_season(league_id: int) -> int:
    """Retourne la saison en cours pour une ligue."""
    data = _get("leagues", {"id": league_id, "current": "true"}, cache_ttl=1440)
    if data and data.get("response"):
        seasons = data["response"][0].get("seasons", [])
        for s in seasons:
            if s.get("current"):
                return s["year"]
    return datetime.now().year
