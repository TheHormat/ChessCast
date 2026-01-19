"""
Scheduled Tasks - Daily puzzle, images, and facts.
"""

import asyncio
import logging
import schedule

from telegram import Bot
from config import BOT_TOKEN
from locales.messages import MESSAGES
from repositories.user_repo import get_all_user_ids, get_user_language
from api.lichess_api import get_lichess_daily_puzzle
from api.unsplash_api import get_chess_image
from api.gpt_api import get_chess_fact
from core.scheduler import schedule_task

logger = logging.getLogger(__name__)
bot = Bot(token=BOT_TOKEN)


async def send_daily_puzzle():
    """Send daily puzzle to all users."""
    users = await get_all_user_ids()
    if not users:
        logger.info("No users found.")
        return

    puzzle = get_lichess_daily_puzzle()
    if not puzzle:
        logger.info("Could not retrieve daily puzzle.")
        return

    for user_id in users:
        try:
            user_lang = await get_user_language(user_id)
            message = MESSAGES[user_lang]["puzzle_message"].format(
                url=puzzle["url"], rating=puzzle["rating"], plays=puzzle["plays"]
            )
            await bot.send_message(
                chat_id=user_id,
                text=message,
                parse_mode="Markdown",
                disable_web_page_preview=True,
            )
            logger.info(f"Daily puzzle sent to {user_id}")
        except Exception as e:
            logger.error(f"Failed to send puzzle to {user_id}: {e}")


async def send_daily_chess_images():
    """Send chess images to all users."""
    users = await get_all_user_ids()
    if not users:
        return

    desktop_images = [get_chess_image("landscape") for _ in range(2)]
    mobile_images = [get_chess_image("portrait") for _ in range(3)]
    all_images = desktop_images + mobile_images

    for image_url in all_images:
        if not image_url:
            continue
        for user_id in users:
            try:
                user_lang = await get_user_language(user_id)
                await bot.send_photo(
                    chat_id=user_id,
                    photo=image_url,
                    caption=MESSAGES[user_lang]["daily_chess_images"],
                )
            except Exception as e:
                logger.error(f"Failed to send image to {user_id}: {e}")


async def send_chess_fact():
    """Send GPT-generated chess fact to all users."""
    users = await get_all_user_ids()
    if not users:
        return

    for user_id in users:
        try:
            user_lang = await get_user_language(user_id)
            await bot.send_message(
                chat_id=user_id,
                text=MESSAGES[user_lang]["intro_gpt_message"],
                parse_mode="Markdown",
            )
            fact = await get_chess_fact(user_id)
            await bot.send_message(chat_id=user_id, text=fact, parse_mode="Markdown")
        except Exception as e:
            logger.error(f"Failed to send fact to {user_id}: {e}")


async def setup_schedulers():
    """Set up daily scheduled tasks."""
    if schedule.get_jobs():
        logger.info("Scheduler already initialized.")
        return

    schedule.every().day.at("09:00").do(lambda: asyncio.create_task(send_daily_puzzle()))
    schedule.every().day.at("18:00").do(lambda: asyncio.create_task(send_daily_chess_images()))

    logger.info("Scheduled daily tasks at 09:00 and 18:00")
    await schedule_task()
