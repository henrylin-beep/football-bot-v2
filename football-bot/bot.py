"""
bot.py — Bot Telegram connecté au backend Render
Appelle ton backend déployé pour récupérer les prédictions.

Usage :
  python bot.py        → Mode automatique (envoi quotidien)
  python bot.py --now  → Envoie immédiatement (test)
"""

import sys
import time
import schedule
import requests
from datetime import datetime

# ══════════════════════════════════════════════════════════════
#  ⚠️  REMPLIS CES 3 VALEURS AVANT DE LANCER
# ══════════════════════════════════════════════════════════════
BACKEND_URL      = "https://football-predict-backend.onrender.com"
TELEGRAM_TOKEN   = "8772901591:AAEiFT4cY6Nv4XXk0t478eg8jsx2DWJiqYU"
TELEGRAM_CHANNEL = "@One predict"
# ══════════════════════════════════════════════════════════════

SEND_HOUR      = 8
SEND_MINUTE    = 0
MIN_CONFIDENCE = 65
MAX_PRONOSTICS = 20
COUNTRY_FILTER = []   # Ex: ["France","England"] ou [] pour tout

TELEGRAM_API = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"


def send_telegram(text: str) -> bool:
    try:
        r = requests.post(f"{TELEGRAM_API}/sendMessage", json={
            "chat_id": TELEGRAM_CHANNEL,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }, timeout=15)
        return r.json().get("ok", False)
    except Exception as e:
        print(f"[TELEGRAM] Erreur : {e}")
        return False


def fetch_predictions() -> list:
    try:
        url = f"{BACKEND_URL}/fixtures/today"
        if COUNTRY_FILTER:
            all_f = []
            for country in COUNTRY_FILTER:
                r = requests.get(url, params={"country": country}, timeout=40)
                r.raise_for_status()
                all_f.extend(r.json().get("fixtures", []))
            return all_f
        r = requests.get(url, timeout=40)
        r.raise_for_status()
        return r.json().get("fixtures", [])
    except Exception as e:
        print(f"[BOT] Erreur fetch : {e}")
        return []


def conf_emoji(conf: int) -> str:
    if conf >= 80: return "🔥"
    if conf >= 70: return "✅"
    return "⚡"


def format_prediction(fix: dict) -> str:
    p       = fix.get("prediction", {})
    home    = fix["teams"]["home"]["name"]
    away    = fix["teams"]["away"]["name"]
    league  = fix["league"]["name"]
    country = fix["league"]["country"]
    try:
        time_str = datetime.fromisoformat(
            fix["fixture"]["date"].replace("Z", "+00:00")
        ).strftime("%H:%M")
    except Exception:
        time_str = "--:--"

    ph, pd, pa = p.get("ph", 0), p.get("pd", 0), p.get("pa", 0)
    best     = home if ph >= pd and ph >= pa else away if pa >= pd else "Nul"
    best_pct = max(ph, pd, pa)
    over     = p.get("over25", 0)
    btts     = p.get("btts", 0)
    ou_str   = f"⬆️ Over ({over}%)" if over > 50 else f"⬇️ Under ({100-over}%)"
    btts_str = f"✅ Oui ({btts}%)" if btts > 50 else f"❌ Non ({100-btts}%)"
    conf     = p.get("conf", 0)

    return (
        f"{conf_emoji(conf)} <b>{home} vs {away}</b>\n"
        f"🏆 {country} · {league} · {time_str}\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"📊 <b>1N2</b> : 🏠{ph}% · 🤝{pd}% · ✈️{pa}%\n"
        f"   👉 Favori : <b>{best}</b> ({best_pct}%)\n"
        f"⚽ <b>O/U 2.5</b> : {ou_str}\n"
        f"🎯 <b>BTTS</b> : {btts_str}\n"
        f"📈 xG : {p.get('xgh','?')} – {p.get('xga','?')}\n"
        f"🎰 Score probable : <b>{p.get('score','?-?')}</b>\n"
        f"💪 Confiance : <b>{conf}%</b>\n"
    )


def run_daily():
    print(f"\n[BOT] ════════════════════════════════")
    print(f"[BOT] {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    print(f"[BOT] ════════════════════════════════")

    # Réveil du backend (plan gratuit Render = serveur endormi)
    print("[BOT] ⏳ Réveil du backend Render...")
    try:
        requests.get(f"{BACKEND_URL}/health", timeout=40)
        print("[BOT] ✅ Backend actif")
    except Exception as e:
        print(f"[BOT] ⚠️ Backend lent : {e}")

    print("[BOT] 📡 Récupération des matchs...")
    fixtures = fetch_predictions()

    if not fixtures:
        send_telegram("📭 <b>Aucun match trouvé aujourd'hui.</b>")
        return

    filtered = [f for f in fixtures if f.get("prediction", {}).get("conf", 0) >= MIN_CONFIDENCE]
    filtered.sort(key=lambda x: x.get("prediction", {}).get("conf", 0), reverse=True)
    filtered = filtered[:MAX_PRONOSTICS]

    print(f"[BOT] {len(fixtures)} matchs → {len(filtered)} retenus (conf ≥ {MIN_CONFIDENCE}%)")

    if not filtered:
        send_telegram(
            f"📭 <b>Aucun pronostic aujourd'hui</b>\n\n"
            f"Aucun match ne dépasse {MIN_CONFIDENCE}% de confiance."
        )
        return

    date_str = datetime.now().strftime("%d/%m/%Y")
    send_telegram(
        f"🤖 <b>PRONOSTICS DU JOUR — {date_str}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📅 {len(filtered)} match(s) sélectionné(s)\n"
        f"🎯 Confiance minimum : {MIN_CONFIDENCE}%\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"⚠️ <i>Estimations statistiques. Jouez responsable.</i>"
    )

    sent = 0
    for fix in filtered:
        if send_telegram(format_prediction(fix)):
            sent += 1
        time.sleep(0.6)

    send_telegram(
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"✅ <b>{sent} pronostic(s) envoyé(s)</b>\n"
        f"🔄 Prochain envoi demain à {SEND_HOUR:02d}h{SEND_MINUTE:02d}\n"
        f"🤖 <i>Football Predict Bot · Poisson + ELO</i>"
    )
    print(f"[BOT] ✅ {sent} pronostic(s) envoyé(s)")


def main():
    if "--now" in sys.argv:
        print("[BOT] Mode test — envoi immédiat")
        run_daily()
        return

    schedule_time = f"{SEND_HOUR:02d}:{SEND_MINUTE:02d}"
    print(f"[BOT] 🤖 Football Predict Bot démarré")
    print(f"[BOT] ⏰ Envoi quotidien à {schedule_time} UTC")
    print(f"[BOT] 🎯 Confiance minimum : {MIN_CONFIDENCE}%")
    print(f"[BOT] 🔗 Backend : {BACKEND_URL}")
    print(f"[BOT] Ctrl+C pour arrêter\n")

    schedule.every().day.at(schedule_time).do(run_daily)
    while True:
        schedule.run_pending()
        time.sleep(30)


if __name__ == "__main__":
    main()
