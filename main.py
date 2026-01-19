"""
ChessCast Bot - Main Entry Point

A Telegram bot for chess enthusiasts featuring:
- Daily puzzles with streak tracking
- Rating tracking and progress reports
- Achievement system
- Lichess and Chess.com profile integration
"""

import asyncio
import logging
import nest_asyncio

from telegram import Bot
from telegram.ext import Application

from config import BOT_TOKEN, setup_logging
from core.database import init_db, create_tables, migrate_users_table

# Apply nest_asyncio for Jupyter/nested event loops
nest_asyncio.apply()

# Setup logging
logger = setup_logging()


async def main():
    """Main entry point for the bot."""
    # Initialize database
    await init_db()
    await create_tables()
    await migrate_users_table()
    logger.info("Database initialized successfully")

    # Build application
    app = Application.builder().token(BOT_TOKEN).build()

    # Register handlers
    from handlers.commands import register_command_handlers
    from handlers.callbacks import register_callback_handlers
    from handlers.scheduled import setup_schedulers

    register_command_handlers(app)
    register_callback_handlers(app)

    logger.info("Bot starting... ")

    try:
        # Start scheduler in background
        asyncio.create_task(setup_schedulers())

        # Run the bot
        await app.run_polling(drop_pending_updates=True)
    finally:
        await app.shutdown()


if __name__ == "__main__":
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    loop.run_until_complete(main())
