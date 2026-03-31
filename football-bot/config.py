# ============================================================
#  CONFIG — Football Pronostics Bot
#  Remplis ces valeurs avant de lancer le bot
# ============================================================

# ── API-Football (RapidAPI) ──────────────────────────────────
RAPIDAPI_KEY = "VOTRE_CLE_RAPIDAPI_ICI"          # Clé RapidAPI
RAPIDAPI_HOST = "api-football-v1.p.rapidapi.com"

# ── Telegram ─────────────────────────────────────────────────
TELEGRAM_BOT_TOKEN = "VOTRE_TOKEN_TELEGRAM_ICI"   # Via @BotFather
TELEGRAM_CHANNEL_ID = "@votre_canal"              # Ex: @moncanal ou -1001234567890

# ── Paramètres du bot ────────────────────────────────────────
# Heure d'envoi quotidien des pronostics (format 24h, UTC)
SEND_HOUR = 8
SEND_MINUTE = 0

# Seuil de confiance minimum pour publier un pronostic (%)
MIN_CONFIDENCE = 65

# Ligues à inclure (laisser vide [] pour TOUT inclure)
# Exemples d'IDs : 39=Premier League, 61=Ligue 1, 135=Serie A
# 140=La Liga, 78=Bundesliga, 2=Champions League, 3=Europa League
LEAGUE_FILTER = []  # [] = toutes les ligues

# Pays à inclure (laisser vide [] pour TOUT inclure)
# Exemples : ["England", "France", "Germany", "Spain", "Italy"]
COUNTRY_FILTER = []  # [] = tous les pays

# Nombre maximum de pronostics par message
MAX_PRONOSTICS_PER_MESSAGE = 20

# Marchés à analyser
MARKETS = {
    "1N2": True,        # Résultat 1/N/2
    "over_under": True, # Over/Under 2.5
    "btts": True,       # Les deux équipes marquent
}
