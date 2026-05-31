import asyncio
import signal
import sys
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, PreCheckoutQueryHandler, MessageHandler, filters
from telegram import Bot

import database as db
from config import BOT_TOKEN
from bot import start, help_cmd, add_alert, remove_alert, list_alerts
from bot import subscribe, button_callback, portfolio, search_coin_cmd, top_cmd
from bot import pre_checkout, successful_payment
from scheduler import scheduler_loop

def main():
    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("ERROR: Set your BOT_TOKEN environment variable")
        print("Get one from @BotFather on Telegram")
        sys.exit(1)

    db.init_db()

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("add", add_alert))
    app.add_handler(CommandHandler("remove", remove_alert))
    app.add_handler(CommandHandler("list", list_alerts))
    app.add_handler(CommandHandler("subscribe", subscribe))
    app.add_handler(CommandHandler("portfolio", portfolio))
    app.add_handler(CommandHandler("search", search_coin_cmd))
    app.add_handler(CommandHandler("top", top_cmd))
    app.add_handler(CallbackQueryHandler(button_callback))
    app.add_handler(PreCheckoutQueryHandler(pre_checkout))
    app.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, successful_payment))

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    bot = Bot(token=BOT_TOKEN)

    def shutdown():
        print("\nShutting down...")
        loop.stop()
        sys.exit(0)

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, shutdown)
        except NotImplementedError:
            pass

    async def run():
        task = asyncio.create_task(scheduler_loop(bot))
        await app.run_polling(skip_pending=True)
        task.cancel()

    try:
        loop.run_until_complete(run())
    except KeyboardInterrupt:
        shutdown()

if __name__ == "__main__":
    main()
