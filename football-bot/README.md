# 🤖 Football Predict Bot — Guide d'installation

## Prérequis
- Python 3.9+
- Un compte RapidAPI avec API-Football (plan Pro recommandé)
- Un bot Telegram créé via @BotFather

---

## Étape 1 — Créer ton bot Telegram

1. Ouvre Telegram et cherche **@BotFather**
2. Envoie `/newbot`
3. Donne un nom à ton bot (ex: "Football Predict")
4. Donne un username (ex: "football_predict_bot")
5. BotFather t'envoie un **token** → copie-le

6. Crée un canal Telegram public ou privé
7. Ajoute ton bot comme **administrateur** du canal
8. Note l'ID du canal :
   - Canal public : `@ton_canal`
   - Canal privé : utilise @userinfobot pour trouver l'ID (ex: -1001234567890)

---

## Étape 2 — Obtenir la clé API-Football

1. Va sur **rapidapi.com**
2. Crée un compte
3. Cherche "API-Football" → souscris au plan **Pro** (~30€/mois)
4. Va dans l'onglet **Endpoints** → copie ta **X-RapidAPI-Key**

---

## Étape 3 — Configurer le bot

Ouvre `config.py` et remplis :

```python
RAPIDAPI_KEY = "ta_cle_ici"
TELEGRAM_BOT_TOKEN = "ton_token_ici"
TELEGRAM_CHANNEL_ID = "@ton_canal"
```

### Filtrer par ligues (optionnel)
Lance d'abord :
```bash
python bot.py --leagues
```
Copie les IDs des ligues qui t'intéressent dans `LEAGUE_FILTER` :
```python
LEAGUE_FILTER = [39, 61, 135, 140, 78, 2, 3]  # PL, L1, SerieA, LaLiga, BL, UCL, UEL
```

### Filtrer par pays (optionnel)
```python
COUNTRY_FILTER = ["England", "France", "Germany", "Spain", "Italy"]
```

---

## Étape 4 — Installer et lancer

```bash
# Installer les dépendances
pip install -r requirements.txt

# Tester immédiatement (envoi manuel)
python bot.py --now

# Lancer en mode automatique (envoi chaque jour à 8h UTC)
python bot.py
```

---

## Étape 5 — Déployer en continu (optionnel)

Pour que le bot tourne 24h/24, déploie-le sur un serveur :

### Option A — VPS (recommandé, ~5€/mois)
```bash
# Sur ton VPS (Ubuntu)
screen -S football-bot
python bot.py
# Ctrl+A puis D pour détacher
```

### Option B — Render.com (gratuit)
1. Pousse le code sur GitHub
2. Crée un "Background Worker" sur render.com
3. Commande de démarrage : `python bot.py`

### Option C — Railway.app (~5$/mois)
1. Connecte ton repo GitHub
2. Déploie automatiquement

---

## Comprendre les résultats

### Emojis de confiance
| Emoji | Confiance | Signification |
|-------|-----------|---------------|
| 🔥    | ≥ 80%     | Très forte confiance |
| ✅    | ≥ 70%     | Bonne confiance |
| ⚡    | ≥ 65%     | Confiance correcte |

### Marchés prédits
- **1/N/2** : Victoire domicile / Nul / Victoire extérieur
- **Over/Under 2.5** : Plus ou moins de 2.5 buts
- **BTTS** : Les deux équipes marquent (oui/non)

### xG (Expected Goals)
Les buts attendus selon les statistiques. xG > 1.5 = attaque dangereuse.

---

## Personnalisation

### Changer l'heure d'envoi
Dans `config.py` :
```python
SEND_HOUR = 7    # 7h du matin UTC
SEND_MINUTE = 30
```

### Changer le seuil de confiance
```python
MIN_CONFIDENCE = 70  # Seulement les pronostics à ≥ 70%
```

### Limiter le nombre de pronostics
```python
MAX_PRONOSTICS_PER_MESSAGE = 10  # Max 10 pronostics par jour
```

---

## Dépannage

**"Aucun match trouvé"** → Vérifiez votre clé API et votre connexion internet

**"Telegram error"** → Vérifiez que le bot est admin du canal et que le token est correct

**"Rate limit"** → Vous avez dépassé la limite journalière de l'API → Passez au plan supérieur

---

## Architecture du projet

```
football-bot/
├── config.py          # ⚙️  Configuration (clés API, filtres, horaires)
├── api_football.py    # 📡  Wrapper API-Football avec cache
├── predictor.py       # 🧠  Moteur de prédiction (Poisson + ELO)
├── telegram_sender.py # 📤  Envoi et formatage des messages Telegram
├── bot.py             # 🤖  Script principal + planificateur
├── requirements.txt   # 📦  Dépendances Python
└── .cache/            # 💾  Cache des appels API (créé automatiquement)
```
