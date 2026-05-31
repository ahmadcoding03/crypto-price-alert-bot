from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, LabeledPrice
from telegram.ext import ContextTypes
import database as db
import coingecko as cg
from config import FREE_TIER_LIMIT, STRIPE_PROVIDER_TOKEN, SUBSCRIPTION_PLANS

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db.ensure_user(user.id, user.username)
    text = (
        f"👋 Welcome, {user.first_name}!\n\n"
        "I monitor crypto prices and alert you when they hit your targets.\n\n"
        "**Free**: 3 alerts • **Basic** ($5/mo): Unlimited • **Pro** ($15/mo): +Portfolio\n\n"
        "Commands:\n"
        "`/add bitcoin 50000 above` — alert when BTC > $50k\n"
        "`/remove 1` — remove alert #1\n"
        "`/list` — your alerts\n"
        "`/subscribe` — upgrade\n"
        "`/portfolio btc,eth,sol` — track portfolio\n"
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
        "`/subscribe` — upgrade to paid tier\n\n"
        "`/portfolio <coins>` — set tracked coins\n"
        "  e.g. /portfolio bitcoin,ethereum,solana\n"
        "`/portfolio` — view current portfolio\n\n"
        "**Coin names**: use CoinGecko IDs (e.g. `bitcoin`, `ethereum`, `solana`, `dogecoin`)\n"
        "Use `/search bitcoin` to find the right ID."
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

    tier = db.get_user_tier(user.id)
    if tier == "free":
        count = db.get_active_alert_count(user.id)
        if count >= FREE_TIER_LIMIT:
            await update.message.reply_text(
                f"❌ Free tier limit: {FREE_TIER_LIMIT} alerts. "
                "Upgrade with `/subscribe` for unlimited.",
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
        f"Current: {price_str}\n"
        f"ID: #{db.get_active_alert_count(user.id)}"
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

async def subscribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not STRIPE_PROVIDER_TOKEN:
        keyboard = [
            [InlineKeyboardButton("Basic - $5/mo (Unlimited Alerts)", callback_data="sub_basic")],
            [InlineKeyboardButton("Pro - $15/mo (Alerts + Portfolio)", callback_data="sub_pro")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(
            "**Choose a plan:**\n\n"
            "🎯 **Basic** ($5/mo) — Unlimited price alerts\n"
            "📊 **Pro** ($15/mo) — Unlimited alerts + portfolio tracking\n\n"
            "_Set STRIPE_PROVIDER_TOKEN env var to enable real payments._",
            parse_mode="Markdown",
            reply_markup=reply_markup,
        )
        return

    keyboard = [
        [InlineKeyboardButton("Basic - $5/mo", callback_data="pay_basic")],
        [InlineKeyboardButton("Pro - $15/mo", callback_data="pay_pro")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "**Choose a plan:**\n\n"
        "🎯 **Basic** ($5/mo) — Unlimited price alerts\n"
        "📊 **Pro** ($15/mo) — Unlimited alerts + portfolio tracking",
        parse_mode="Markdown",
        reply_markup=reply_markup,
    )

async def invoice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user

    plan_key = query.data.replace("pay_", "")
    plan = SUBSCRIPTION_PLANS.get(plan_key)
    if not plan:
        await query.edit_message_text("❌ Unknown plan.")
        return

    prices = [LabeledPrice(plan["label"], plan["price"])]
    payload = f"{user.id}:{plan_key}"

    await context.bot.send_invoice(
        chat_id=user.id,
        title=plan["title"],
        description=plan["description"],
        payload=payload,
        provider_token=STRIPE_PROVIDER_TOKEN,
        currency="USD",
        prices=prices,
        start_parameter="subscribe",
    )

async def pre_checkout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.pre_checkout_query
    if query.invoice_payload:
        await query.answer(ok=True)
    else:
        await query.answer(ok=False, error_message="Invalid invoice.")

async def successful_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    payload = update.message.successful_payment.invoice_payload
    _, plan_key = payload.split(":")

    db.ensure_user(user.id, user.username)
    db.set_subscription(user.id, plan_key)

    plan_label = SUBSCRIPTION_PLANS[plan_key]["label"]
    await update.message.reply_text(
        f"✅ **Payment successful!**\n\n"
        f"You're now on **{plan_label}** for 30 days.\n"
        f"All features unlocked — enjoy! 🚀",
        parse_mode="Markdown",
    )

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user

    if query.data in ("pay_basic", "pay_pro"):
        await invoice(update, context)
        return

    if query.data == "sub_basic":
        db.ensure_user(user.id, user.username)
        db.set_subscription(user.id, "basic")
        await query.edit_message_text(
            "✅ You're now on **Basic** tier! Unlimited alerts enabled.\n\n"
            "*Demo mode — set STRIPE_PROVIDER_TOKEN for real payments.*",
            parse_mode="Markdown",
        )
    elif query.data == "sub_pro":
        db.ensure_user(user.id, user.username)
        db.set_subscription(user.id, "pro")
        await query.edit_message_text(
            "✅ You're now on **Pro** tier! Unlimited alerts + portfolio tracking.\n\n"
            "*Demo mode — set STRIPE_PROVIDER_TOKEN for real payments.*",
            parse_mode="Markdown",
        )

async def portfolio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db.ensure_user(user.id, user.username)

    tier = db.get_user_tier(user.id)
    if tier not in ("pro",):
        await update.message.reply_text(
            "📊 Portfolio tracking is a **Pro** feature ($15/mo).\n"
            "Upgrade with `/subscribe`.",
            parse_mode="Markdown",
        )
        return

    args = context.args
    if args:
        coins = ",".join(a.lower() for a in args)
        db.set_portfolio(user.id, coins)
        await update.message.reply_text(f"✅ Portfolio set to: `{coins}`", parse_mode="Markdown")
        return

    portfolio_data = db.get_portfolio(user.id)
    if not portfolio_data:
        await update.message.reply_text(
            "No portfolio set. Usage: `/portfolio bitcoin,ethereum,solana`",
            parse_mode="Markdown",
        )
        return

    coin_ids = [c.strip() for c in portfolio_data["coins"].split(",") if c.strip()]
    prices = cg.get_prices(coin_ids)

    lines = ["**📊 Your Portfolio:**\n"]
    total = 0
    for cid in coin_ids:
        price = prices.get(cid)
        if price:
            formatted_name = cid.replace("_", " ").title()
            lines.append(f"• {formatted_name}: **${price:,.2f}**")
            total += price
    if total:
        lines.append(f"\nTotal: **${total:,.2f}**")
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
