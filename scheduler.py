import asyncio
import database as db
import coingecko as cg
from config import CHECK_INTERVAL_SECONDS

async def check_alerts(bot):
    alerts = db.get_all_active_alerts()
    if not alerts:
        return

    coin_ids = list(set(a["coin_id"] for a in alerts))
    prices = cg.get_prices(coin_ids, force=True)

    for alert in alerts:
        current_price = prices.get(alert["coin_id"])
        if current_price is None:
            continue

        triggered = False
        if alert["direction"] == "above" and current_price >= alert["target_price"]:
            triggered = True
        elif alert["direction"] == "below" and current_price <= alert["target_price"]:
            triggered = True

        if triggered:
            direction_word = "📈 above" if alert["direction"] == "above" else "📉 below"
            try:
                await bot.send_message(
                    chat_id=alert["user_id"],
                    text=(
                        f"🚨 **ALERT TRIGGERED** 🚨\n\n"
                        f"{alert['coin_name']} is now **{direction_word}** your target!\n\n"
                        f"Target: **${alert['target_price']:,.2f}**\n"
                        f"Current: **${current_price:,.2f}**\n\n"
                        f"Remove with: `/remove {alert['id']}`"
                    ),
                    parse_mode="Markdown",
                )
            except Exception as e:
                print(f"[Scheduler] Failed to send alert {alert['id']}: {e}")

            db.deactivate_alert(alert["id"], alert["user_id"])

async def scheduler_loop(bot):
    while True:
        try:
            await check_alerts(bot)
        except Exception as e:
            print(f"[Scheduler] Error: {e}")
        await asyncio.sleep(CHECK_INTERVAL_SECONDS)
