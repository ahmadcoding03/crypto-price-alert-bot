from telegram import Update
from telegram.ext import ContextTypes
import database as db
import coingecko as cg

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db.ensure_user(user.id, user.username)
    text = (
        f"👋 Welcome, {user.first_name}!\n\n"
        "I monitor crypto prices and alert you when they hit your targets.\n\n"
        "Commands:\n"
        "`/add bitcoin 50000 above` — alert when BTC > $50k\n"
        "`/remove 1` — remove alert #1\n"
        "`/list` — your alerts\n"
        "`/search bitcoin` — find a coin\n"
        "`/top` — top 10 coins\n"
        "`/help` — full help"
    )
    await update.message.reply_text(text, parse_mode="Markdown")

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "**Commands:**\n\n"
        "`/add <coin> <price> <above|below>`\n"
        "  e.g. /add bitcoin 50000 above\n\n"
        "`/remove <id>`\n"
        "  e.g. /remove 2\n\n"
        "`/list` — show all your active alerts\n\n"
        "`/search <coin>` — find a coin's correct ID\n"
        "`/top` — top 10 coins by market cap\n\n"
        "**Coin names**: use CoinGecko IDs (e.g. `bitcoin`, `ethereum`, `solana`)\n"
        "Use `/search bitcoin` if unsure."
    )
    await update.message.reply_text(text, parse_mode="Markdown")

async def add_alert(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db.ensure_user(user.id, user.username)

    args = context.args
    if len(args) < 3:
        await update.message.reply_text(
            "Usage: `/add <coin> <price> <above|below>`\n"
            "Example: `/add bitcoin 50000 above`",
            parse_mode="Markdown",
        )
        return

    coin_query = args[0].lower()
    try:
        target_price = float(args[1])
    except ValueError:
        await update.message.reply_text("❌ Price must be a number.")
        return

    direction = args[2].lower()
    if direction not in ("above", "below"):
        await update.message.reply_text("❌ Direction must be `above` or `below`.", parse_mode="Markdown")
        return

    coin_info = cg.search_coin(coin_query)
    if not coin_info:
        await update.message.reply_text(
            f"❌ Could not find coin `{coin_query}`. Try `/search {coin_query}`.",
            parse_mode="Markdown",
        )
        return

    db.add_alert(user.id, coin_info["id"], coin_info["name"], target_price, direction)

    current_price = cg.get_prices([coin_info["id"]]).get(coin_info["id"], "?")
    price_str = f"${current_price:,.2f}" if isinstance(current_price, (int, float)) else "N/A"

    await update.message.reply_text(
        f"✅ Alert created!\n\n"
        f"Coin: {coin_info['name']} ({coin_info['symbol'].upper()})\n"
        f"Target: ${target_price:,.2f} ({direction})\n"
        f"Current: {price_str}"
    )

async def remove_alert(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    args = context.args
    if not args:
        await update.message.reply_text("Usage: `/remove <alert_id>`", parse_mode="Markdown")
        return
    try:
        alert_id = int(args[0])
    except ValueError:
        await update.message.reply_text("❌ Alert ID must be a number.")
        return

    if db.remove_alert(alert_id, user.id):
        await update.message.reply_text(f"✅ Alert #{alert_id} removed.")
    else:
        await update.message.reply_text("❌ Alert not found or not yours.")

async def list_alerts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    alerts = db.get_user_alerts(user.id)
    if not alerts:
        await update.message.reply_text("📭 No active alerts. Add one with `/add`.", parse_mode="Markdown")
        return

    lines = ["**Your Active Alerts:**\n"]
    prices = cg.get_prices([a["coin_id"] for a in alerts])
    for a in alerts:
        cur = prices.get(a["coin_id"])
        cur_str = f"${cur:,.2f}" if cur else "N/A"
        lines.append(
            f"`#{a['id']}` **{a['coin_name']}** — "
            f"${a['target_price']:,.2f} ({a['direction']}) "
            f"┃ Current: {cur_str}"
        )
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

async def search_coin_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        await update.message.reply_text("Usage: `/search bitcoin`", parse_mode="Markdown")
        return
    query = " ".join(args)
    coin = cg.search_coin(query)
    if coin:
        price = cg.get_prices([coin["id"]]).get(coin["id"])
        price_str = f"${price:,.2f}" if price else "N/A"
        await update.message.reply_text(
            f"**{coin['name']}** ({coin['symbol'].upper()})\n"
            f"ID: `{coin['id']}`\nPrice: {price_str}",
            parse_mode="Markdown",
        )
    else:
        await update.message.reply_text(f"❌ No coin found for `{query}`.", parse_mode="Markdown")

async def top_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    coins = cg.get_top_coins(10)
    if not coins:
        await update.message.reply_text("❌ Could not fetch top coins.")
        return
    prices = cg.get_prices([c["id"] for c in coins])
    lines = ["**🏆 Top 10 Coins**\n"]
    for i, c in enumerate(coins, 1):
        price = prices.get(c["id"])
        price_str = f"${price:,.2f}" if price else "N/A"
        lines.append(f"{i}. {c['name']} ({c['symbol']}) — {price_str}")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")
