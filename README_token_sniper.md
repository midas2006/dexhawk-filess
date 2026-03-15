# 🔫 OVIX TOKEN SNIPER ALERT BOT v1.0

Get in early. Every time.

Real-time token detection across 6 chains with instant Telegram alerts the moment a new token matches your filters. Built for speed — alerts hit your phone within 30 seconds of listing.

---

## ⚡ What It Does

- Monitors **6 chains simultaneously** — ETH, BSC, Solana, Base, Arbitrum, Polygon
- Detects **new token listings** within minutes of launch
- Filters out **rugs and low quality tokens** automatically
- Sends **instant Telegram alerts** with full token data
- Fully **configurable filters** — set your own liquidity, volume, and momentum thresholds
- **Anti-spam** — never alerts the same token twice within your cooldown window

---

## 📊 Alert Includes

Every alert gives you:

- Token name, symbol, and contract address
- Chain and DEX it launched on
- Time since listing
- Current price
- Liquidity in USD
- 5-minute and 1-hour volume
- 5-minute and 1-hour price change
- Buy vs sell transaction count
- Direct DEXScreener link

---

## 🔗 Chains Supported

| Chain | ID |
|-------|----|
| Ethereum | eth |
| BNB Smart Chain | bsc |
| Solana | solana |
| Base | base |
| Arbitrum | arbitrum |
| Polygon | polygon |

---

## 🛠️ Setup — 4 Steps

### Step 1 — Install Requirements
```bash
pip install requests python-telegram-bot schedule colorama
```

### Step 2 — Create Your Telegram Bot
1. Open Telegram and search for **@BotFather**
2. Send `/newbot`
3. Follow the prompts and copy your **bot token**
4. Search for **@userinfobot** and send `/start` to get your **chat ID**

### Step 3 — Configure the Bot
Open `token_sniper.py` and edit the `CONFIG` section at the top:

```python
CONFIG = {
    "TELEGRAM_BOT_TOKEN": "paste_your_token_here",
    "TELEGRAM_CHAT_ID":   "paste_your_chat_id_here",
    ...
}
```

### Step 4 — Run
```bash
python token_sniper.py
```

That's it. Alerts start flowing immediately.

---

## ⚙️ Filter Configuration

All filters are in the `CONFIG` section. Adjust to your strategy:

| Setting | Default | What It Does |
|---------|---------|-------------|
| `MIN_LIQUIDITY_USD` | $5,000 | Filters out tokens with too little liquidity |
| `MAX_TOKEN_AGE_MINUTES` | 10 | Only alerts on tokens listed in last X minutes |
| `MIN_VOLUME_5M_USD` | $1,000 | Minimum 5-minute trading volume |
| `MIN_PRICE_CHANGE_5M` | 5% | Minimum momentum to trigger alert |
| `MAX_PRICE_CHANGE_5M` | 500% | Filters extreme pumps already in progress |
| `MIN_TRANSACTIONS_5M` | 10 | Minimum transaction count |
| `CHECK_INTERVAL_SECONDS` | 30 | How often to scan |
| `ALERT_COOLDOWN_MINUTES` | 60 | Prevents duplicate alerts |
| `REQUIRE_SOCIAL` | False | Only alert tokens with website/socials |

---

## 💡 Recommended Filter Presets

**Conservative (fewer alerts, higher quality):**
```python
MIN_LIQUIDITY_USD:     10000
MIN_VOLUME_5M_USD:     3000
MIN_PRICE_CHANGE_5M:   10.0
MIN_TRANSACTIONS_5M:   20
```

**Aggressive (more alerts, catch early):**
```python
MIN_LIQUIDITY_USD:     3000
MIN_VOLUME_5M_USD:     500
MIN_PRICE_CHANGE_5M:   2.0
MIN_TRANSACTIONS_5M:   5
```

---

## ⚠️ Disclaimer

This tool is for informational purposes only. It is not financial advice. Always do your own research before trading any token. Crypto trading carries significant risk of loss. The developer is not responsible for any trading decisions made using this tool.

---

## 📦 What's Included

- `token_sniper.py` — Main bot script
- `README.md` — This setup guide

---

*Built by Ovix Tools. For support contact us on Discord.*
