"""
predictor.py — Moteur de prédiction
Modèle de Poisson + ELO + forme récente + H2H
"""

import math
from api_football import (
    get_team_statistics,
    get_team_form,
    get_head_to_head,
    get_standings,
    get_current_season,
)


# ── Distribution de Poisson ──────────────────────────────────

def poisson_prob(lambda_: float, k: int) -> float:
    """P(X=k) pour X ~ Poisson(lambda)"""
    if lambda_ <= 0:
        return 1.0 if k == 0 else 0.0
    result = math.exp(-lambda_)
    for i in range(1, k + 1):
        result *= lambda_ / i
    return result


def poisson_matrix(lh: float, la: float, max_goals: int = 8) -> list:
    """Matrice de probabilités de scores [home][away]"""
    return [
        [poisson_prob(lh, h) * poisson_prob(la, a) for a in range(max_goals + 1)]
        for h in range(max_goals + 1)
    ]


# ── Extraction des statistiques depuis l'API ─────────────────

def extract_attack_defense(stats: dict) -> tuple:
    """Extrait att (buts marqués/match) et def (buts encaissés/match)."""
    try:
        goals_for = stats["goals"]["for"]["average"]["total"]
        goals_against = stats["goals"]["against"]["average"]["total"]
        att = float(goals_for) if goals_for else 1.3
        def_ = float(goals_against) if goals_against else 1.3
        return att, def_
    except (KeyError, TypeError):
        return 1.3, 1.3


def compute_form_score(recent_matches: list, team_id: int) -> float:
    """
    Score de forme sur les 10 derniers matchs.
    Victoire=3, Nul=1, Défaite=0 → normalisé entre 0.85 et 1.15
    """
    if not recent_matches:
        return 1.0

    points = 0
    total = 0
    for match in recent_matches[-10:]:
        home_id = match["teams"]["home"]["id"]
        home_goals = match["goals"]["home"] or 0
        away_goals = match["goals"]["away"] or 0

        if home_id == team_id:
            if home_goals > away_goals:
                points += 3
            elif home_goals == away_goals:
                points += 1
        else:
            if away_goals > home_goals:
                points += 3
            elif home_goals == away_goals:
                points += 1
        total += 3

    if total == 0:
        return 1.0

    ratio = points / total  # 0 à 1
    return 0.85 + ratio * 0.30  # entre 0.85 et 1.15


def compute_h2h_advantage(h2h: list, home_id: int, away_id: int) -> float:
    """
    Avantage historique en confrontations directes.
    Retourne un facteur entre 0.92 et 1.08
    """
    if not h2h:
        return 1.0

    home_wins = away_wins = draws = 0
    for match in h2h[-6:]:
        hg = match["goals"]["home"] or 0
        ag = match["goals"]["away"] or 0
        h_id = match["teams"]["home"]["id"]

        if hg > ag:
            if h_id == home_id:
                home_wins += 1
            else:
                away_wins += 1
        elif hg < ag:
            if h_id == away_id:
                away_wins += 1
            else:
                home_wins += 1
        else:
            draws += 1

    total = home_wins + away_wins + draws
    if total == 0:
        return 1.0

    home_ratio = home_wins / total
    return 0.92 + home_ratio * 0.16


def get_elo_from_standing(standings: list, team_id: int) -> int:
    """Estime un ELO basique à partir du classement."""
    if not standings:
        return 1600

    total = len(standings)
    for entry in standings:
        if entry["team"]["id"] == team_id:
            rank = entry["rank"]
            # Plus haut dans le classement = ELO plus élevé
            elo = 1900 - int((rank - 1) / total * 500)
            # Ajustement par forme récente
            form_str = entry.get("form", "") or ""
            wins = form_str.count("W")
            losses = form_str.count("L")
            elo += (wins - losses) * 10
            return max(1300, min(2000, elo))

    return 1600


# ── Prédiction principale ────────────────────────────────────

def predict_fixture(fixture: dict) -> dict | None:
    """
    Prédit le résultat d'un match à partir des données API.
    Retourne un dict avec toutes les probabilités, ou None si données insuffisantes.
    """
    try:
        league_id = fixture["league"]["id"]
        season = fixture["league"]["season"]
        home = fixture["teams"]["home"]
        away = fixture["teams"]["away"]
        home_id = home["id"]
        away_id = away["id"]
        home_name = home["name"]
        away_name = away["name"]
        fixture_id = fixture["fixture"]["id"]
        kick_off = fixture["fixture"]["date"]
        league_name = fixture["league"]["name"]
        country = fixture["league"]["country"]

        # ── Données API ──────────────────────────────────────
        home_stats = get_team_statistics(home_id, league_id, season)
        away_stats = get_team_statistics(away_id, league_id, season)
        home_form_matches = get_team_form(home_id, last=10)
        away_form_matches = get_team_form(away_id, last=10)
        h2h = get_head_to_head(home_id, away_id, last=6)
        standings = get_standings(league_id, season)

        # ── Stats attaque/défense ────────────────────────────
        home_att, home_def = extract_attack_defense(home_stats)
        away_att, away_def = extract_attack_defense(away_stats)

        league_avg = 1.35
        home_advantage = 1.12

        lambda_home = (home_att / league_avg) * (away_def / league_avg) * league_avg * home_advantage
        lambda_away = (away_att / league_avg) * (home_def / league_avg) * league_avg

        lambda_home = max(0.3, min(4.0, lambda_home))
        lambda_away = max(0.3, min(4.0, lambda_away))

        # ── Ajustements forme et H2H ─────────────────────────
        home_form = compute_form_score(home_form_matches, home_id)
        away_form = compute_form_score(away_form_matches, away_id)
        h2h_factor = compute_h2h_advantage(h2h, home_id, away_id)

        lambda_home *= home_form * h2h_factor
        lambda_away *= away_form

        # ── Matrice de scores ────────────────────────────────
        matrix = poisson_matrix(lambda_home, lambda_away)

        p_home = sum(matrix[h][a] for h in range(9) for a in range(9) if h > a)
        p_draw = sum(matrix[h][a] for h in range(9) for a in range(9) if h == a)
        p_away = sum(matrix[h][a] for h in range(9) for a in range(9) if h < a)

        # ── Ajustement ELO ───────────────────────────────────
        home_elo = get_elo_from_standing(standings, home_id)
        away_elo = get_elo_from_standing(standings, away_id)
        elo_diff = home_elo - away_elo
        elo_factor = 1 / (1 + 10 ** (-elo_diff / 400))
        elo_adj = (elo_factor - 0.5) * 0.12

        p_home = max(0.05, min(0.90, p_home + elo_adj))
        p_away = max(0.05, min(0.90, p_away - elo_adj))
        total = p_home + p_draw + p_away
        p_home /= total
        p_draw /= total
        p_away /= total

        # ── Over/Under & BTTS ────────────────────────────────
        exp_total = lambda_home + lambda_away
        p_under25 = sum(poisson_prob(exp_total, k) for k in range(3))
        p_over25 = 1 - p_under25
        p_btts = (1 - poisson_prob(lambda_home, 0)) * (1 - poisson_prob(lambda_away, 0))
        p_no_btts = 1 - p_btts

        # ── Score le plus probable ────────────────────────────
        best_score = (0, 0)
        best_prob = 0
        for h in range(9):
            for a in range(9):
                if matrix[h][a] > best_prob:
                    best_prob = matrix[h][a]
                    best_score = (h, a)

        # ── Confiance globale ─────────────────────────────────
        confidence = round(max(p_home, p_draw, p_away) * 100)

        return {
            "fixture_id": fixture_id,
            "kick_off": kick_off,
            "league_id": league_id,
            "league_name": league_name,
            "country": country,
            "home_name": home_name,
            "away_name": away_name,
            "p_home": round(p_home * 100),
            "p_draw": round(p_draw * 100),
            "p_away": round(p_away * 100),
            "p_over25": round(p_over25 * 100),
            "p_under25": round(p_under25 * 100),
            "p_btts": round(p_btts * 100),
            "p_no_btts": round(p_no_btts * 100),
            "xg_home": round(lambda_home, 2),
            "xg_away": round(lambda_away, 2),
            "best_score": f"{best_score[0]}-{best_score[1]}",
            "score_prob": round(best_prob * 100),
            "confidence": confidence,
            "winner": home_name if p_home > p_away and p_home > p_draw
                      else away_name if p_away > p_draw else "Nul",
            "home_elo": home_elo,
            "away_elo": away_elo,
        }

    except Exception as e:
        print(f"[PREDICTOR] Erreur sur fixture {fixture.get('fixture', {}).get('id')}: {e}")
        return None
