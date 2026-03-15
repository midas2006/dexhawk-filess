#!/usr/bin/env python3
"""
╔═══════════════════════════════════════════════════════════════╗
║           OVIX TOKEN SNIPER ALERT BOT v1.0                   ║
║           Built for Whop — by Ovix Tools                     ║
╚═══════════════════════════════════════════════════════════════╝

Monitors new token listings in real time across multiple chains.
Sends instant Telegram alerts when new tokens match your filters.
Helps you get in early before the crowd.

SETUP:
1. Install requirements:  pip install requests python-telegram-bot schedule colorama
2. Create a Telegram bot via @BotFather and get your token
3. Get your Telegram chat ID via @userinfobot
4. Fill in your config below
5. Run: python token_sniper.py

CHAINS SUPPORTED:
- Ethereum (eth)
- BNB Smart Chain (bsc)
- Solana (solana)
- Base (base)
- Arbitrum (arbitrum)
- Polygon (polygon)
"""

import requests
import time
import json
import schedule
import os
from datetime import datetime, timezone
from colorama import Fore, Style, init

init(autoreset=True)

# ─────────────────────────────────────────────────────────────
# ⚙️  USER CONFIGURATION — EDIT THIS SECTION
# ─────────────────────────────────────────────────────────────
CONFIG = {
    # Telegram Bot Settings
    "TELEGRAM_BOT_TOKEN": "YOUR_BOT_TOKEN_HERE",     # From @BotFather
    "TELEGRAM_CHAT_ID":   "YOUR_CHAT_ID_HERE",       # From @userinfobot

    # Chains to monitor (comment out any you don't want)
    "CHAINS": [
        "eth",
        "bsc",
        "solana",
        "base",
        "arbitrum",
        "polygon",
    ],

    # Filter Settings — tokens must meet ALL of these to trigger alert
    "MIN_LIQUIDITY_USD":     5000,      # Minimum liquidity in USD (filters rugs)
    "MAX_TOKEN_AGE_MINUTES": 10,        # Only alert on tokens listed within X minutes
    "MIN_VOLUME_5M_USD":     1000,      # Minimum 5-minute volume in USD
    "MIN_PRICE_CHANGE_5M":   5.0,       # Minimum 5-minute price change % (momentum filter)
    "MAX_PRICE_CHANGE_5M":   500.0,     # Maximum 5-minute price change % (avoids extreme pumps)

    # Alert Settings
    "CHECK_INTERVAL_SECONDS": 30,       # How often to check for new tokens (seconds)
    "ALERT_COOLDOWN_MINUTES": 60,       # Don't re-alert same token within X minutes

    # Optional Filters
    "REQUIRE_SOCIAL":        False,     # Only alert if token has website or social links
    "MIN_TRANSACTIONS_5M":   10,        # Minimum transactions in 5 minutes
}
# ─────────────────────────────────────────────────────────────

DEXSCREENER_API  = "https://api.dexscreener.com/latest/dex/tokens"
DEXSCREENER_NEW  = "https://api.dexscreener.com/token-profiles/latest/v1"
DEXSCREENER_PAIR = "https://api.dexscreener.com/latest/dex/search"

alerted_tokens = {}  # Tracks already alerted tokens to prevent spam
stats = {"total_scanned": 0, "total_alerted": 0, "started": datetime.now()}

def log(msg, color=Fore.WHITE):
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"{Fore.CYAN}[{timestamp}]{Style.RESET_ALL} {color}{msg}{Style.RESET_ALL}")

def banner():
    print(f"""
{Fore.YELLOW}╔═══════════════════════════════════════════════════════════════╗
║           OVIX TOKEN SNIPER ALERT BOT v1.0                   ║
║           Monitoring {len(CONFIG['CHAINS'])} chains — Real Time                  ║
╚═══════════════════════════════════════════════════════════════╝{Style.RESET_ALL}
""")
    print(f"{Fore.GREEN}✓ Chains:{Style.RESET_ALL}         {', '.join(CONFIG['CHAINS'])}")
    print(f"{Fore.GREEN}✓ Min Liquidity:{Style.RESET_ALL}  ${CONFIG['MIN_LIQUIDITY_USD']:,}")
    print(f"{Fore.GREEN}✓ Max Age:{Style.RESET_ALL}        {CONFIG['MAX_TOKEN_AGE_MINUTES']} minutes")
    print(f"{Fore.GREEN}✓ Check Interval:{Style.RESET_ALL} {CONFIG['CHECK_INTERVAL_SECONDS']} seconds")
    print(f"{Fore.GREEN}✓ Telegram:{Style.RESET_ALL}       {'Configured' if CONFIG['TELEGRAM_BOT_TOKEN'] != 'YOUR_BOT_TOKEN_HERE' else 'NOT CONFIGURED'}")
    print(f"\n{Fore.YELLOW}Starting scan...{Style.RESET_ALL}\n")

def send_telegram(message):
    """Send alert message to Telegram."""
    if CONFIG["TELEGRAM_BOT_TOKEN"] == "YOUR_BOT_TOKEN_HERE":
        log("⚠️  Telegram not configured — printing to console only", Fore.YELLOW)
        print(message)
        return

    url = f"https://api.telegram.org/bot{CONFIG['TELEGRAM_BOT_TOKEN']}/sendMessage"
    payload = {
        "chat_id":    CONFIG["TELEGRAM_CHAT_ID"],
        "text":       message,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    try:
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code == 200:
            log("✅ Telegram alert sent", Fore.GREEN)
        else:
            log(f"❌ Telegram error: {response.status_code} — {response.text}", Fore.RED)
    except Exception as e:
        log(f"❌ Telegram connection error: {e}", Fore.RED)

def format_number(num):
    """Format large numbers readably."""
    if num >= 1_000_000:
        return f"${num/1_000_000:.2f}M"
    elif num >= 1_000:
        return f"${num/1_000:.1f}K"
    else:
        return f"${num:.2f}"

def format_price(price):
    """Format token price with appropriate decimals."""
    if price < 0.000001:
        return f"${price:.10f}"
    elif price < 0.001:
        return f"${price:.8f}"
    elif price < 1:
        return f"${price:.6f}"
    else:
        return f"${price:.4f}"

def get_chain_emoji(chain):
    emojis = {
        "eth":      "⟠",
        "bsc":      "🟡",
        "solana":   "◎",
        "base":     "🔵",
        "arbitrum": "🔷",
        "polygon":  "🟣",
    }
    return emojis.get(chain.lower(), "🔗")

def get_new_tokens():
    """Fetch latest token listings from DEXScreener."""
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(DEXSCREENER_NEW, headers=headers, timeout=15)
        if response.status_code == 200:
            return response.json()
        else:
            log(f"API error {response.status_code}", Fore.RED)
            return []
    except Exception as e:
        log(f"Error fetching tokens: {e}", Fore.RED)
        return []

def get_token_pairs(token_address, chain):
    """Get detailed pair data for a specific token."""
    try:
        url = f"{DEXSCREENER_PAIR}?q={token_address}"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            pairs = data.get("pairs", [])
            # Filter to matching chain
            chain_pairs = [p for p in pairs if p.get("chainId", "").lower() == chain.lower()]
            return chain_pairs
        return []
    except:
        return []

def is_token_new(pair):
    """Check if token was listed within configured time window."""
    try:
        pair_created = pair.get("pairCreatedAt")
        if not pair_created:
            return False
        created_time = datetime.fromtimestamp(pair_created / 1000, tz=timezone.utc)
        now = datetime.now(tz=timezone.utc)
        age_minutes = (now - created_time).total_seconds() / 60
        return age_minutes <= CONFIG["MAX_TOKEN_AGE_MINUTES"]
    except:
        return False

def passes_filters(pair):
    """Check if token pair passes all configured filters."""
    try:
        liquidity   = pair.get("liquidity", {}).get("usd", 0) or 0
        volume_5m   = pair.get("volume", {}).get("m5", 0) or 0
        price_5m    = pair.get("priceChange", {}).get("m5", 0) or 0
        txns_5m     = pair.get("txns", {}).get("m5", {})
        total_txns  = (txns_5m.get("buys", 0) or 0) + (txns_5m.get("sells", 0) or 0)

        if liquidity < CONFIG["MIN_LIQUIDITY_USD"]:
            return False, f"Low liquidity: {format_number(liquidity)}"
        if volume_5m < CONFIG["MIN_VOLUME_5M_USD"]:
            return False, f"Low volume: {format_number(volume_5m)}"
        if price_5m < CONFIG["MIN_PRICE_CHANGE_5M"]:
            return False, f"Low momentum: {price_5m:.1f}%"
        if price_5m > CONFIG["MAX_PRICE_CHANGE_5M"]:
            return False, f"Extreme pump: {price_5m:.1f}%"
        if total_txns < CONFIG["MIN_TRANSACTIONS_5M"]:
            return False, f"Low transactions: {total_txns}"

        if CONFIG["REQUIRE_SOCIAL"]:
            info = pair.get("info", {})
            has_website = bool(info.get("websites"))
            has_social  = bool(info.get("socials"))
            if not has_website and not has_social:
                return False, "No social/website"

        return True, "All filters passed"
    except Exception as e:
        return False, f"Filter error: {e}"

def was_recently_alerted(token_address):
    """Check if we've already alerted this token recently."""
    if token_address in alerted_tokens:
        last_alert = alerted_tokens[token_address]
        minutes_ago = (time.time() - last_alert) / 60
        if minutes_ago < CONFIG["ALERT_COOLDOWN_MINUTES"]:
            return True
    return False

def build_alert_message(pair, chain):
    """Build formatted Telegram alert message."""
    base_token  = pair.get("baseToken", {})
    quote_token = pair.get("quoteToken", {})
    name        = base_token.get("name", "Unknown")
    symbol      = base_token.get("symbol", "???")
    address     = base_token.get("address", "")
    price_usd   = float(pair.get("priceUsd", 0) or 0)
    liquidity   = pair.get("liquidity", {}).get("usd", 0) or 0
    volume_5m   = pair.get("volume", {}).get("m5", 0) or 0
    volume_1h   = pair.get("volume", {}).get("h1", 0) or 0
    price_5m    = pair.get("priceChange", {}).get("m5", 0) or 0
    price_1h    = pair.get("priceChange", {}).get("h1", 0) or 0
    dex_id      = pair.get("dexId", "Unknown DEX").upper()
    pair_url    = pair.get("url", "")
    txns_5m     = pair.get("txns", {}).get("m5", {})
    buys_5m     = txns_5m.get("buys", 0) or 0
    sells_5m    = txns_5m.get("sells", 0) or 0
    chain_emoji = get_chain_emoji(chain)

    # Pair created time
    pair_created = pair.get("pairCreatedAt")
    if pair_created:
        created_time = datetime.fromtimestamp(pair_created / 1000, tz=timezone.utc)
        now = datetime.now(tz=timezone.utc)
        age_minutes = int((now - created_time).total_seconds() / 60)
        age_str = f"{age_minutes}m ago"
    else:
        age_str = "Unknown"

    price_emoji = "🚀" if price_5m >= 20 else "📈" if price_5m >= 5 else "➡️"
    chain_name  = chain.upper()

    message = f"""🔫 <b>TOKEN SNIPER ALERT</b>

{chain_emoji} <b>{name} (${symbol})</b>
⛓ Chain: <b>{chain_name}</b> | DEX: <b>{dex_id}</b>
⏰ Listed: <b>{age_str}</b>

💵 <b>Price:</b> {format_price(price_usd)}
💧 <b>Liquidity:</b> {format_number(liquidity)}
📊 <b>Volume (5m):</b> {format_number(volume_5m)}
📊 <b>Volume (1h):</b> {format_number(volume_1h)}

{price_emoji} <b>Price Change (5m):</b> {price_5m:+.2f}%
📈 <b>Price Change (1h):</b> {price_1h:+.2f}%

🟢 Buys (5m): <b>{buys_5m}</b> | 🔴 Sells (5m): <b>{sells_5m}</b>

📋 <b>Contract:</b>
<code>{address}</code>

🔗 <a href="{pair_url}">View on DEXScreener</a>

⚠️ <i>DYOR — Not financial advice. Always verify contract before trading.</i>"""

    return message

def scan_for_new_tokens():
    """Main scanning function — runs on schedule."""
    stats["total_scanned"] += 1
    log(f"Scanning... (scan #{stats['total_scanned']})", Fore.CYAN)

    new_tokens = get_new_tokens()
    if not new_tokens:
        log("No data returned from API", Fore.YELLOW)
        return

    alerts_this_scan = 0

    for token_profile in new_tokens:
        try:
            chain   = token_profile.get("chainId", "").lower()
            address = token_profile.get("tokenAddress", "")

            if not chain or not address:
                continue
            if chain not in CONFIG["CHAINS"]:
                continue
            if was_recently_alerted(address):
                continue

            pairs = get_token_pairs(address, chain)
            if not pairs:
                continue

            for pair in pairs:
                if not is_token_new(pair):
                    continue

                passes, reason = passes_filters(pair)
                if not passes:
                    symbol = pair.get("baseToken", {}).get("symbol", "???")
                    log(f"  Filtered out ${symbol}: {reason}", Fore.YELLOW)
                    continue

                symbol  = pair.get("baseToken", {}).get("symbol", "???")
                name    = pair.get("baseToken", {}).get("name", "Unknown")
                price_5m = pair.get("priceChange", {}).get("m5", 0) or 0

                log(f"  🚨 ALERT: {name} (${symbol}) on {chain.upper()} | +{price_5m:.1f}% | Sending...", Fore.GREEN)

                message = build_alert_message(pair, chain)
                send_telegram(message)

                alerted_tokens[address] = time.time()
                stats["total_alerted"] += 1
                alerts_this_scan += 1

                time.sleep(1)  # Rate limit between alerts
                break  # One alert per token address

        except Exception as e:
            log(f"Error processing token: {e}", Fore.RED)
            continue

    if alerts_this_scan == 0:
        log(f"No new tokens passed filters this scan", Fore.WHITE)
    else:
        log(f"✅ {alerts_this_scan} alert(s) sent this scan", Fore.GREEN)

    # Print running stats every 10 scans
    if stats["total_scanned"] % 10 == 0:
        runtime = (datetime.now() - stats["started"]).seconds // 60
        log(f"📊 Stats: {stats['total_scanned']} scans | {stats['total_alerted']} alerts | {runtime}m runtime", Fore.MAGENTA)

def main():
    banner()

    # Validate config
    if CONFIG["TELEGRAM_BOT_TOKEN"] == "YOUR_BOT_TOKEN_HERE":
        log("⚠️  WARNING: Telegram not configured. Alerts will print to console only.", Fore.YELLOW)
        log("    Edit CONFIG at the top of this file to add your bot token.\n", Fore.YELLOW)

    # Run immediately on start
    scan_for_new_tokens()

    # Schedule recurring scans
    schedule.every(CONFIG["CHECK_INTERVAL_SECONDS"]).seconds.do(scan_for_new_tokens)

    log(f"🔄 Scheduled scan every {CONFIG['CHECK_INTERVAL_SECONDS']} seconds. Press Ctrl+C to stop.\n", Fore.CYAN)

    while True:
        try:
            schedule.run_pending()
            time.sleep(1)
        except KeyboardInterrupt:
            print(f"\n{Fore.YELLOW}Stopping bot...{Style.RESET_ALL}")
            print(f"{Fore.GREEN}Final stats: {stats['total_scanned']} scans | {stats['total_alerted']} total alerts{Style.RESET_ALL}")
            break
        except Exception as e:
            log(f"Unexpected error: {e}", Fore.RED)
            time.sleep(5)

if __name__ == "__main__":
    main()
