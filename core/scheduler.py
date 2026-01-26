import asyncio
import random
import schedule
import logging
from datetime import datetime, timedelta

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("bot.log"),
        logging.StreamHandler(),
    ],
)

logger = logging.getLogger(__name__)


def run_async_task(coro_func):
    """Safely schedule an async function from sync context."""
    async def wrapper():
        try:
            await coro_func()
        except Exception as e:
            logger.error(f"❌ Scheduled task error: {e}", exc_info=True)

    try:
        loop = asyncio.get_running_loop()
        task = loop.create_task(wrapper())
        # Add callback to log any unhandled errors
        task.add_done_callback(lambda t: logger.error(f"Task failed: {t.exception()}") if t.exception() else None)
        return task
    except RuntimeError:
        logger.error("❌ No running event loop found!")
        return None


def get_random_times():
    start_time = 8
    end_time = 20

    # ✅ Generate first random time
    first_hour = random.randint(start_time, end_time - 1)
    first_minute = random.randint(0, 59)
    first_time = f"{first_hour:02d}:{first_minute:02d}"

    while True:
        # ✅ Generate second time
        second_hour = random.randint(start_time, end_time - 1)
        second_minute = random.randint(0, 59)
        second_time = f"{second_hour:02d}:{second_minute:02d}"

        # ✅ Ensure at least 5 hours difference
        if abs(second_hour - first_hour) >= 5:
            break  # Stop looping if condition is met

    return [first_time, second_time]


def schedule_random_times():
    """Only clears random tasks, not daily ones."""
    from handlers.scheduled import send_chess_fact

    schedule.clear(tag="random")  # ✅ Fix: Only remove random tasks

    first_time, second_time = get_random_times()
    logger.info(f"📅 Random hours set: {first_time}, {second_time}")

    schedule.every().day.at(first_time).do(
        lambda: run_async_task(send_chess_fact)
    ).tag("random")
    schedule.every().day.at(second_time).do(
        lambda: run_async_task(send_chess_fact)
    ).tag("random")

    logger.info(f"✅ Random chess fact tasks scheduled at {first_time} and {second_time}")


async def schedule_task():
    """Continuously checks for scheduled tasks and runs them."""

    # ✅ Ensure random hours are scheduled at startup
    logger.info("🕒 Initializing random hour scheduling...")
    try:
        schedule_random_times()
    except Exception as e:
        logger.error(f"❌ Failed to schedule random times: {e}", exc_info=True)

    next_midnight = datetime.combine(
        datetime.now().date() + timedelta(days=1), datetime.min.time()
    )

    logger.info(f"🚀 Scheduler loop started. Next midnight reset: {next_midnight}")
    logger.info(f"📋 Current scheduled jobs: {len(schedule.get_jobs())}")
    for job in schedule.get_jobs():
        logger.info(f"   - Job: {job}")

    while True:
        try:
            now = datetime.now()

            if now >= next_midnight:
                logger.info("🔄 At midnight the program is renewed...")
                schedule_random_times()
                next_midnight = datetime.combine(
                    now.date() + timedelta(days=1), datetime.min.time()
                )

            # Run pending scheduled tasks
            schedule.run_pending()

        except Exception as e:
            logger.error(f"❌ Scheduler loop error: {e}", exc_info=True)
            # Don't break the loop, continue running

        await asyncio.sleep(60)  # ✅ Check tasks every 60 seconds
