# Crypto Price Alert Bot

A Telegram bot that monitors cryptocurrency prices in real-time and sends instant alerts when prices hit user-defined thresholds.

## Features

- **Free Tier**: 3 alerts per user
- **Paid Tier**: Unlimited alerts + portfolio tracking
- Real-time price monitoring via CoinGecko API (free)
- SQLite database (no setup required)
- Background scheduler checks prices every 60 seconds
- Supports all coins available on CoinGecko

## Commands

| Command | Description |
|---------|-------------|
| `/start` | Welcome message + usage info |
| `/add <coin> <price> <above|below>` | Add a price alert |
| `/remove <id>` | Remove an alert by ID |
| `/list` | List all your active alerts |
| `/subscribe` | Upgrade to paid tier (unlimited alerts) |
| `/portfolio <coins>` | Set portfolio (e.g. `bitcoin,ethereum,solana`) |
| `/portfolio` | View portfolio values |
| `/help` | Show help |

## Pricing Model

| Tier | Price | Features |
|------|-------|----------|
| Free | $0 | 3 alerts |
| Basic | $5/mo | Unlimited alerts |
| Pro | $15/mo | Unlimited alerts + portfolio tracking |

## Setup

### 1. Get a Telegram Bot Token

Talk to [@BotFather](https://t.me/BotFather) on Telegram and create a new bot. Copy the token.

### 2. Clone & Install

```bash
git clone <repo-url>
cd crypto-price-alert-bot
pip install -r requirements.txt
```

### 3. Set your Bot Token

**Option A — Environment variable (recommended):**
```bash
export BOT_TOKEN="your_token_here"
python main.py
```

**Option B — .env file:**
```bash
cp .env.example .env
# Edit .env and paste your token
python main.py
```

### 4. Run

```bash
python main.py
```

### 5. Deploy (VPS / Cloud)

```bash
# VPS
nohup python main.py &

# Railway / Render / Fly.io
# Just set BOT_TOKEN as an environment variable and run: python main.py
```

## Tech Stack

- Python 3.10+
- python-telegram-bot v20.x
- CoinGecko API (free, no API key)
- SQLite
- asyncio / apscheduler

## Project Structure

```
crypto-price-alert-bot/
├── main.py          # Entry point
├── config.py        # Configuration
├── database.py      # SQLite DB layer
├── coingecko.py     # Crypto price API client
├── bot.py           # Telegram command handlers
├── scheduler.py     # Background price checker
├── requirements.txt # Dependencies
└── README.md        # This file
```
