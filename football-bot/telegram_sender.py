"""
telegram_sender.py — Envoi des messages Telegram
Formate et envoie les pronostics au canal configuré.
"""

import requests
from datetime import datetime
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHANNEL_ID

TELEGRAM_API = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"


def send_message(text: str, parse_mode: str = "HTML") -> bool:
    """Envoie un message au canal Telegram."""
    try:
        resp = requests.post(
            f"{TELEGRAM_API}/sendMessage",
            json={
                "chat_id": TELEGRAM_CHANNEL_ID,
                "text": text,
                "parse_mode": parse_mode,
                "disable_web_page_preview": True,
            },
            timeout=15,
        )
        data = resp.json()
        if not data.get("ok"):
            print(f"[TELEGRAM] Erreur : {data.get('description')}")
            return False
        return True
    except Exception as e:
        print(f"[TELEGRAM] Exception : {e}")
        return False


def confidence_emoji(conf: int) -> str:
    if conf >= 80:
        return "🔥"
    elif conf >= 70:
        return "✅"
    elif conf >= 65:
        return "⚡"
    return "❓"


def format_kick_off(iso_date: str) -> str:
    try:
        dt = datetime.fromisoformat(iso_date.replace("Z", "+00:00"))
        return dt.strftime("%H:%M")
    except:
        return "??:??"


def format_pronostic(pred: dict) -> str:
    """Formate un pronostic en message HTML Telegram."""
    emoji = confidence_emoji(pred["confidence"])
    ko = format_kick_off(pred["kick_off"])

    # Meilleur marché 1N2
    best_result = max(
        [("1", pred["p_home"], pred["home_name"]),
         ("N", pred["p_draw"], "Match Nul"),
         ("2", pred["p_away"], pred["away_name"])],
        key=lambda x: x[1]
    )

    # Meilleur marché Over/Under
    ou_label = "⬆️ Over 2.5" if pred["p_over25"] > pred["p_under25"] else "⬇️ Under 2.5"
    ou_pct = max(pred["p_over25"], pred["p_under25"])

    # BTTS
    btts_label = "✅ Oui" if pred["p_btts"] > pred["p_no_btts"] else "❌ Non"
    btts_pct = max(pred["p_btts"], pred["p_no_btts"])

    return (
        f"{emoji} <b>{pred['home_name']} vs {pred['away_name']}</b>\n"
        f"🏆 {pred['country']} · {pred['league_name']} · {ko}\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"📊 <b>1/N/2</b>\n"
        f"  🏠 {pred['home_name']}: <b>{pred['p_home']}%</b>\n"
        f"  🤝 Nul: <b>{pred['p_draw']}%</b>\n"
        f"  ✈️ {pred['away_name']}: <b>{pred['p_away']}%</b>\n"
        f"  👉 Favori: <b>{best_result[2]}</b> ({best_result[1]}%)\n"
        f"\n"
        f"⚽ <b>Over/Under 2.5</b>: {ou_label} ({ou_pct}%)\n"
        f"🎯 <b>BTTS</b>: {btts_label} ({btts_pct}%)\n"
        f"\n"
        f"📈 xG: {pred['xg_home']} – {pred['xg_away']}\n"
        f"🎰 Score probable: <b>{pred['best_score']}</b> ({pred['score_prob']}%)\n"
        f"💪 Confiance: <b>{pred['confidence']}%</b>\n"
    )


def send_daily_header(date_str: str, total: int, min_conf: int):
    """Envoie le message d'en-tête quotidien."""
    text = (
        f"🤖 <b>PRONOSTICS DU JOUR — {date_str}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📅 {total} matchs analysés\n"
        f"🎯 Confiance minimum : {min_conf}%\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"\n"
        f"⚠️ <i>Ces pronostics sont des estimations statistiques. "
        f"Le football reste imprévisible. Jouez de manière responsable.</i>"
    )
    return send_message(text)


def send_daily_footer(sent: int):
    """Envoie le message de pied de page."""
    text = (
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"✅ <b>{sent} pronostic(s) envoyé(s) aujourd'hui</b>\n"
        f"🔄 Prochain envoi demain à la même heure\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🤖 <i>Football Predict Bot — Modèle Poisson + ELO</i>"
    )
    return send_message(text)


def send_predictions(predictions: list, min_confidence: int, max_per_message: int = 20):
    """
    Filtre, trie et envoie tous les pronostics du jour.
    """
    # Filtrage par confiance
    filtered = [p for p in predictions if p["confidence"] >= min_confidence]

    # Tri par confiance décroissante
    filtered.sort(key=lambda x: x["confidence"], reverse=True)

    # Limite
    filtered = filtered[:max_per_message]

    if not filtered:
        send_message(
            "📭 <b>Aucun pronostic aujourd'hui</b>\n\n"
            f"Aucun match ne dépasse le seuil de confiance de {min_confidence}%.\n"
            "Réessayez demain !"
        )
        return 0

    date_str = datetime.now().strftime("%d/%m/%Y")
    send_daily_header(date_str, len(filtered), min_confidence)

    import time
    sent = 0
    for pred in filtered:
        msg = format_pronostic(pred)
        if send_message(msg):
            sent += 1
        time.sleep(0.5)  # Anti-spam Telegram

    send_daily_footer(sent)
    return sent
