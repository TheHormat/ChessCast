"""
Scheduled Tasks - Daily puzzle, images, and facts.
"""

import asyncio
import logging
import schedule

from telegram import Bot
from config import BOT_TOKEN
from locales.messages import MESSAGES
from repositories.user_repo import get_all_user_ids, get_user_language, remove_user
from api.lichess_api import get_lichess_daily_puzzle
from api.unsplash_api import get_chess_image
from api.gpt_api import get_chess_fact
from core.scheduler import schedule_task, run_async_task

logger = logging.getLogger(__name__)
bot = Bot(token=BOT_TOKEN)


async def send_daily_puzzle():
    """Send daily puzzle to all users."""
    logger.info("📤 Starting send_daily_puzzle task...")

    try:
        users = await get_all_user_ids()
        if not users:
            logger.info("No users found for daily puzzle.")
            return

        logger.info(f"📋 Found {len(users)} users for daily puzzle")

        puzzle = get_lichess_daily_puzzle()
        if not puzzle:
            logger.error("❌ Could not retrieve daily puzzle from Lichess API.")
            return

        logger.info(f"🧩 Puzzle retrieved: rating={puzzle.get('rating')}")

        success_count = 0
        blocked_users = []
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
                success_count += 1
                logger.info(f"Daily puzzle sent to {user_id}")
            except Exception as e:
                error_str = str(e).lower()
                if "blocked" in error_str or "deactivated" in error_str:
                    blocked_users.append(user_id)
                    logger.warning(f"User {user_id} blocked/deactivated, will be removed")
                else:
                    logger.error(f"Failed to send puzzle to {user_id}: {e}")

        # Remove blocked users from database
        for user_id in blocked_users:
            await remove_user(user_id)
            logger.info(f"🗑️ Removed blocked user {user_id} from database")

        logger.info(f"✅ Daily puzzle task completed: {success_count}/{len(users)} sent, {len(blocked_users)} blocked users removed")

    except Exception as e:
        logger.error(f"❌ send_daily_puzzle failed: {e}", exc_info=True)


async def send_daily_chess_images():
    """Send chess images to all users."""
    logger.info("📤 Starting send_daily_chess_images task...")

    try:
        users = await get_all_user_ids()
        if not users:
            logger.info("No users found for daily images.")
            return

        logger.info(f"📋 Found {len(users)} users for daily images")

        desktop_images = [get_chess_image("landscape") for _ in range(2)]
        mobile_images = [get_chess_image("portrait") for _ in range(3)]
        all_images = desktop_images + mobile_images

        valid_images = [img for img in all_images if img]
        logger.info(f"🖼️ Retrieved {len(valid_images)}/5 images from Unsplash")

        if not valid_images:
            logger.error("❌ No images retrieved from Unsplash API")
            return

        success_count = 0
        blocked_users = set()
        for image_url in valid_images:
            for user_id in users:
                if user_id in blocked_users:
                    continue  # Skip already blocked users
                try:
                    user_lang = await get_user_language(user_id)
                    await bot.send_photo(
                        chat_id=user_id,
                        photo=image_url,
                        caption=MESSAGES[user_lang]["daily_chess_images"],
                    )
                    success_count += 1
                except Exception as e:
                    error_str = str(e).lower()
                    if "blocked" in error_str or "deactivated" in error_str:
                        blocked_users.add(user_id)
                        logger.warning(f"User {user_id} blocked/deactivated, will be removed")
                    else:
                        logger.error(f"Failed to send image to {user_id}: {e}")

        # Remove blocked users from database
        for user_id in blocked_users:
            await remove_user(user_id)
            logger.info(f"🗑️ Removed blocked user {user_id} from database")

        logger.info(f"✅ Daily images task completed: {success_count} images sent, {len(blocked_users)} blocked users removed")

    except Exception as e:
        logger.error(f"❌ send_daily_chess_images failed: {e}", exc_info=True)


async def send_chess_fact():
    """Send GPT-generated chess fact to all users."""
    logger.info("📤 Starting send_chess_fact task...")

    try:
        users = await get_all_user_ids()
        if not users:
            logger.info("No users found for chess fact.")
            return

        logger.info(f"📋 Found {len(users)} users for chess fact")

        success_count = 0
        blocked_users = []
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
                success_count += 1
                logger.info(f"Chess fact sent to {user_id}")
            except Exception as e:
                error_str = str(e).lower()
                if "blocked" in error_str or "deactivated" in error_str:
                    blocked_users.append(user_id)
                    logger.warning(f"User {user_id} blocked/deactivated, will be removed")
                else:
                    logger.error(f"Failed to send fact to {user_id}: {e}")

        # Remove blocked users from database
        for user_id in blocked_users:
            await remove_user(user_id)
            logger.info(f"🗑️ Removed blocked user {user_id} from database")

        logger.info(f"✅ Chess fact task completed: {success_count}/{len(users)} sent, {len(blocked_users)} blocked users removed")

    except Exception as e:
        logger.error(f"❌ send_chess_fact failed: {e}", exc_info=True)


async def setup_schedulers():
    """Set up daily scheduled tasks."""
    logger.info("🔧 Setting up schedulers...")

    if schedule.get_jobs():
        logger.info("⚠️ Scheduler already initialized, skipping setup.")
        return

    # Schedule daily puzzle at 09:00
    schedule.every().day.at("09:00").do(
        lambda: run_async_task(send_daily_puzzle)
    ).tag("daily")

    # Schedule daily chess images at 18:00
    schedule.every().day.at("18:00").do(
        lambda: run_async_task(send_daily_chess_images)
    ).tag("daily")

    logger.info("✅ Scheduled daily tasks: puzzle at 09:00, images at 18:00")

    # Start the scheduler loop (this runs forever)
    await schedule_task()
