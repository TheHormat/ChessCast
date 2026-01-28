"""
Command Handlers - All /command handlers for the bot.
"""

import random
import logging
from telegram import Update
from telegram.ext import CommandHandler, CallbackContext

from locales.messages import MESSAGES
from core.static_facts import CHESS_FACTS
from keyboards.menus import get_main_menu_keyboard
from repositories.user_repo import (
    add_user, get_user_language, is_user_registered, remove_user,
    get_user_data, update_user_language, update_user_rating, get_top_players
)
from repositories.streak_repo import update_puzzle_streak, get_user_streak
from repositories.rating_repo import add_rating_history, get_rating_stats
from services.achievements import (
    check_puzzle_achievements, check_rating_achievements,
    get_user_achievements_with_details, format_achievement_notification
)
from api.lichess_api import (
    get_lichess_daily_puzzle, get_lichess_profile, get_lichess_rating,
    get_lichess_tournaments, filter_tournaments_by_rating
)
from api.chess_com_api import (
    get_chess_com_profile, get_chess_com_rating, get_chess_com_stats
)

logger = logging.getLogger(__name__)


def register_command_handlers(app):
    """Register all command handlers."""
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("menu", menu_command))
    app.add_handler(CommandHandler("language", language_command))
    app.add_handler(CommandHandler("about", about_command))
    app.add_handler(CommandHandler("puzzle", puzzle_command))
    app.add_handler(CommandHandler("streak", streak_command))
    app.add_handler(CommandHandler("progress", progress_command))
    app.add_handler(CommandHandler("achievements", achievements_command))
    app.add_handler(CommandHandler("setrating", set_rating_command))
    app.add_handler(CommandHandler("topplayers", topplayers_command))
    app.add_handler(CommandHandler("lichessarena", lichess_arena_command))
    app.add_handler(CommandHandler("lichessprofile", lichess_profile_command))
    app.add_handler(CommandHandler("chessprofile", chess_profile_command))
    app.add_handler(CommandHandler("donate", donate_command))
    app.add_handler(CommandHandler("unsubscribe", unsubscribe_command))
    app.add_handler(CommandHandler("testscheduler", test_scheduler_command))


async def start_command(update: Update, context: CallbackContext) -> None:
    """Handle /start command."""
    user_id = update.effective_chat.id
    user_lang = await get_user_language(user_id)

    if not await is_user_registered(user_id):
        await add_user(user_id)
        await update.message.reply_text(MESSAGES[user_lang]["start_welcome"])
        fact_list = CHESS_FACTS.get(user_lang, CHESS_FACTS["en"])
        fact = random.choice(fact_list)
        await update.message.reply_text(fact, parse_mode="Markdown")
    else:
        await update.message.reply_text(MESSAGES[user_lang]["start_already_registered"])

    await update.message.reply_text(
        MESSAGES[user_lang]["main_menu"],
        reply_markup=get_main_menu_keyboard(user_lang),
        parse_mode="Markdown",
    )


async def menu_command(update: Update, context: CallbackContext) -> None:
    """Handle /menu command."""
    user_id = update.effective_chat.id
    user_lang = await get_user_language(user_id)

    await update.message.reply_text(
        MESSAGES[user_lang]["main_menu"],
        reply_markup=get_main_menu_keyboard(user_lang),
        parse_mode="Markdown",
    )


async def language_command(update: Update, context: CallbackContext) -> None:
    """Handle /language command."""
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup

    user_id = update.effective_chat.id
    user_data = await get_user_data(user_id, ["language"])
    user_lang = user_data.get("language", "en") if user_data else "en"

    keyboard = [
        [
            InlineKeyboardButton("🇦🇿 Azərbaycan", callback_data="set_lang_az"),
            InlineKeyboardButton("🇬🇧 English", callback_data="set_lang_en"),
        ],
        [
            InlineKeyboardButton("🇷🇺 Русский", callback_data="set_lang_ru"),
            InlineKeyboardButton("🇹🇷 Türkçe", callback_data="set_lang_tr"),
        ],
    ]

    await update.message.reply_text(
        MESSAGES[user_lang]["select_language"],
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown",
    )


async def about_command(update: Update, context: CallbackContext) -> None:
    """Handle /about command."""
    user_id = update.effective_chat.id
    user_lang = await get_user_language(user_id)

    await update.message.reply_text(
        MESSAGES[user_lang]["about"],
        parse_mode="Markdown",
        disable_web_page_preview=True,
    )


async def puzzle_command(update: Update, context: CallbackContext) -> None:
    """Handle /puzzle command - sends daily puzzle and updates streak."""
    user_id = update.effective_chat.id
    user_lang = await get_user_language(user_id)

    puzzle = get_lichess_daily_puzzle()
    if not puzzle:
        await update.message.reply_text(MESSAGES[user_lang]["puzzle_error"])
        return

    message = MESSAGES[user_lang]["puzzle_message"].format(
        url=puzzle["url"], rating=puzzle["rating"], plays=puzzle["plays"]
    )
    await update.message.reply_text(message, parse_mode="Markdown", disable_web_page_preview=True)

    # Update streak
    streak, max_streak, streak_continued, streak_lost = await update_puzzle_streak(user_id)

    if streak_lost:
        await update.message.reply_text(MESSAGES[user_lang]["streak_lost"], parse_mode="Markdown")
    elif streak_continued and streak > 1:
        await update.message.reply_text(
            MESSAGES[user_lang]["streak_continued"].format(streak=streak),
            parse_mode="Markdown",
        )

    # Check achievements
    new_achievements = await check_puzzle_achievements(user_id, user_lang)
    for achievement_id in new_achievements:
        notification = format_achievement_notification(achievement_id, user_lang)
        if notification:
            await update.message.reply_text(
                MESSAGES[user_lang]["achievement_unlocked"] + notification,
                parse_mode="Markdown",
            )


async def streak_command(update: Update, context: CallbackContext) -> None:
    """Handle /streak command."""
    user_id = update.effective_chat.id
    user_lang = await get_user_language(user_id)

    streak_data = await get_user_streak(user_id)
    message = MESSAGES[user_lang]["streak_message"].format(
        streak=streak_data["streak_count"],
        max_streak=streak_data["max_streak"],
        puzzles_solved=streak_data["puzzles_solved"],
    )
    await update.message.reply_text(message, parse_mode="Markdown")


async def progress_command(update: Update, context: CallbackContext) -> None:
    """Handle /progress command."""
    user_id = update.effective_chat.id
    user_lang = await get_user_language(user_id)

    stats = await get_rating_stats(user_id)
    if stats["total_records"] == 0:
        await update.message.reply_text(MESSAGES[user_lang]["no_rating_history"], parse_mode="Markdown")
        return

    message = MESSAGES[user_lang]["progress_header"]
    if stats["latest_rating"]:
        message += MESSAGES[user_lang]["progress_current"].format(rating=stats["latest_rating"])
    if stats["week_change"] is not None:
        change_str = (
            MESSAGES[user_lang]["rating_change_positive"].format(change=stats["week_change"])
            if stats["week_change"] >= 0
            else MESSAGES[user_lang]["rating_change_negative"].format(change=stats["week_change"])
        )
        message += MESSAGES[user_lang]["progress_week"].format(change=change_str)
    if stats["month_change"] is not None:
        change_str = (
            MESSAGES[user_lang]["rating_change_positive"].format(change=stats["month_change"])
            if stats["month_change"] >= 0
            else MESSAGES[user_lang]["rating_change_negative"].format(change=stats["month_change"])
        )
        message += MESSAGES[user_lang]["progress_month"].format(change=change_str)
    if stats["max_rating"]:
        message += MESSAGES[user_lang]["progress_highest"].format(rating=stats["max_rating"])
    if stats["min_rating"]:
        message += MESSAGES[user_lang]["progress_lowest"].format(rating=stats["min_rating"])

    await update.message.reply_text(message, parse_mode="Markdown")


async def achievements_command(update: Update, context: CallbackContext) -> None:
    """Handle /achievements command."""
    user_id = update.effective_chat.id
    user_lang = await get_user_language(user_id)

    achievements_data = await get_user_achievements_with_details(user_id, user_lang)
    if not achievements_data["earned"] and not achievements_data["unearned"]:
        await update.message.reply_text(MESSAGES[user_lang]["no_achievements"], parse_mode="Markdown")
        return

    message = MESSAGES[user_lang]["achievements_header"]
    if achievements_data["earned"]:
        message += MESSAGES[user_lang]["achievements_earned"]
        for a in achievements_data["earned"]:
            message += f"{a['icon']} **{a['title']}** - {a['description']}\n"
    if achievements_data["unearned"]:
        message += MESSAGES[user_lang]["achievements_unearned"]
        for a in achievements_data["unearned"]:
            message += f"🔒 ~~{a['title']}~~ - {a['description']}\n"

    await update.message.reply_text(message, parse_mode="Markdown")


async def set_rating_command(update: Update, context: CallbackContext) -> None:
    """Handle /setrating command."""
    user_id = update.effective_chat.id
    user_lang = await get_user_language(user_id)

    if not context.args:
        await update.message.reply_text(MESSAGES[user_lang]["set_rating_usage"], parse_mode="Markdown")
        return

    username = context.args[0]
    lichess_rating = await get_lichess_rating(username)
    chesscom_rating = await get_chess_com_rating(username)

    if lichess_rating is None and chesscom_rating is None:
        await update.message.reply_text(
            MESSAGES[user_lang]["set_rating_not_found"].format(username=username),
            parse_mode="Markdown",
        )
        return

    max_rating = max(filter(None, [lichess_rating, chesscom_rating]))
    await update_user_rating(user_id, max_rating, username)
    await add_rating_history(user_id, max_rating)

    await update.message.reply_text(
        MESSAGES[user_lang]["set_rating_success"].format(username=username, rating=max_rating),
        parse_mode="Markdown",
    )

    # Check achievements
    new_achievements = await check_rating_achievements(user_id, max_rating)
    for achievement_id in new_achievements:
        notification = format_achievement_notification(achievement_id, user_lang)
        if notification:
            await update.message.reply_text(
                MESSAGES[user_lang]["achievement_unlocked"] + notification,
                parse_mode="Markdown",
            )


async def topplayers_command(update: Update, context: CallbackContext) -> None:
    """Handle /topplayers command."""
    user_id = update.effective_chat.id
    user_lang = await get_user_language(user_id)

    top_players = await get_top_players(limit=10)
    if not top_players:
        await update.message.reply_text(MESSAGES[user_lang]["topplayers_no_data"])
        return

    message = f"<b>🏆 {MESSAGES[user_lang]['topplayers_header']}</b>\n\n"
    for index, player in enumerate(top_players, start=1):
        username = player.get("chess_username", "Unknown")
        rating = player.get("user_rating", "N/A")
        message += f"{index}. <b>{username}</b> - {rating} Elo\n"

    await update.message.reply_text(message, parse_mode="HTML")


async def lichess_arena_command(update: Update, context: CallbackContext) -> None:
    """Handle /lichessarena command."""
    user_id = update.effective_chat.id
    user_lang = await get_user_language(user_id)

    user_input = context.args
    if user_input and not user_input[0].isdigit():
        await update.message.reply_text(MESSAGES[user_lang]["lichess_arena_error"], parse_mode="Markdown")
        return

    user_rating = int(user_input[0]) if user_input else None
    tournaments = get_lichess_tournaments()
    if not tournaments:
        await update.message.reply_text(MESSAGES[user_lang]["lichess_arena_no_data"])
        return

    message = filter_tournaments_by_rating(tournaments, user_rating, user_lang)
    await update.message.reply_text(message, parse_mode="Markdown", disable_web_page_preview=True)


async def lichess_profile_command(update: Update, context: CallbackContext) -> None:
    """Handle /lichessprofile command."""
    user_id = update.effective_chat.id
    user_lang = await get_user_language(user_id)

    if not context.args:
        await update.message.reply_text(MESSAGES[user_lang]["lichess_profile_usage"], parse_mode="Markdown")
        return

    username = context.args[0]
    profile = get_lichess_profile(username)
    if not profile:
        await update.message.reply_text(
            MESSAGES[user_lang]["lichess_profile_not_found"].format(username),
            parse_mode="Markdown",
        )
        return

    # Build profile message
    rating_blitz = profile.get("perfs", {}).get("blitz", {}).get("rating", "Unknown")
    rating_bullet = profile.get("perfs", {}).get("bullet", {}).get("rating", "Unknown")
    rating_rapid = profile.get("perfs", {}).get("rapid", {}).get("rating", "Unknown")
    games_played = profile.get("count", {}).get("all", "Unknown")
    games_won = profile.get("count", {}).get("win", 0)
    games_lost = profile.get("count", {}).get("loss", 0)
    games_drawn = profile.get("count", {}).get("draw", 0)
    win_percentage = round((games_won / games_played) * 100, 2) if isinstance(games_played, int) and games_played > 0 else "Unknown"

    message = (
        MESSAGES[user_lang]["lichess_profile_header"].format(username) +
        MESSAGES[user_lang]["rating_bullet"].format(rating_bullet) + "\n" +
        MESSAGES[user_lang]["rating_blitz"].format(rating_blitz) + "\n" +
        MESSAGES[user_lang]["rating_rapid"].format(rating_rapid) + "\n\n" +
        MESSAGES[user_lang]["total_games"].format(games_played) + "\n\n" +
        MESSAGES[user_lang]["games_won"].format(games_won, win_percentage) + "\n\n" +
        MESSAGES[user_lang]["games_lost"].format(games_lost) + "\n\n" +
        MESSAGES[user_lang]["games_drawn"].format(games_drawn) + "\n\n" +
        MESSAGES[user_lang]["view_profile"].format(f"https://lichess.org/@/{username}")
    )

    await update.message.reply_text(message, parse_mode="Markdown", disable_web_page_preview=True)


async def chess_profile_command(update: Update, context: CallbackContext) -> None:
    """Handle /chessprofile command."""
    user_id = update.effective_chat.id
    user_lang = await get_user_language(user_id)

    if not context.args:
        await update.message.reply_text(MESSAGES[user_lang]["chess_profile_usage"], parse_mode="Markdown")
        return

    username = context.args[0]
    profile = get_chess_com_profile(username)
    if not profile:
        await update.message.reply_text(
            MESSAGES[user_lang]["chess_profile_not_found"].format(username),
            parse_mode="Markdown",
        )
        return

    stats = get_chess_com_stats(username)
    game_modes = ["chess_blitz", "chess_bullet", "chess_rapid", "chess_daily"]
    total_wins, total_losses, total_draws = 0, 0, 0
    ratings = {}

    for mode in game_modes:
        mode_data = stats.get(mode, {})
        ratings[mode] = mode_data.get("last", {}).get("rating", "Unknown")
        record = mode_data.get("record", {})
        total_wins += record.get("win", 0)
        total_losses += record.get("loss", 0)
        total_draws += record.get("draw", 0)

    total_games = total_wins + total_losses + total_draws
    win_percentage = round((total_wins / total_games) * 100, 2) if total_games > 0 else "Unknown"

    message = (
        MESSAGES[user_lang]["chess_profile_header"].format(username) +
        MESSAGES[user_lang]["rating_bullet"].format(ratings["chess_bullet"]) + "\n" +
        MESSAGES[user_lang]["rating_blitz"].format(ratings["chess_blitz"]) + "\n" +
        MESSAGES[user_lang]["rating_rapid"].format(ratings["chess_rapid"]) + "\n" +
        MESSAGES[user_lang]["rating_daily"].format(ratings["chess_daily"]) + "\n\n" +
        MESSAGES[user_lang]["total_games"].format(total_games) + "\n\n" +
        MESSAGES[user_lang]["games_won"].format(total_wins, win_percentage) + "\n\n" +
        MESSAGES[user_lang]["games_lost"].format(total_losses) + "\n\n" +
        MESSAGES[user_lang]["games_drawn"].format(total_draws) + "\n\n" +
        MESSAGES[user_lang]["view_profile"].format(f"https://www.chess.com/member/{username}")
    )

    profile_picture = profile.get("avatar")
    if profile_picture:
        await update.message.reply_photo(photo=profile_picture, caption=message, parse_mode="Markdown")
    else:
        await update.message.reply_text(message, parse_mode="Markdown", disable_web_page_preview=True)


async def donate_command(update: Update, context: CallbackContext) -> None:
    """Handle /donate command."""
    user_id = update.effective_chat.id
    user_lang = await get_user_language(user_id)
    await update.message.reply_text(MESSAGES[user_lang]["donate_message"], parse_mode="Markdown", disable_web_page_preview=True)


async def unsubscribe_command(update: Update, context: CallbackContext) -> None:
    """Handle /unsubscribe command."""
    user_id = update.effective_chat.id
    user_lang = await get_user_language(user_id)

    if await is_user_registered(user_id):
        await remove_user(user_id)
        await update.message.reply_text(MESSAGES[user_lang]["unsubscribe_success"])
    else:
        await update.message.reply_text(MESSAGES[user_lang]["unsubscribe_already"])


async def test_scheduler_command(update: Update, context: CallbackContext) -> None:
    """Handle /testscheduler command - Test scheduled tasks manually."""
    import schedule
    from handlers.scheduled import send_daily_puzzle, send_daily_chess_images, send_chess_fact
    from api.gpt_api import test_api_connection, get_chess_fact as get_gpt_fact

    user_id = update.effective_chat.id

    # Check if user is admin (you can add your admin ID here)
    # ADMIN_IDS = [your_telegram_id]
    # if user_id not in ADMIN_IDS:
    #     await update.message.reply_text("⛔ Admin only command")
    #     return

    if not context.args:
        jobs = schedule.get_jobs()
        job_info = "\n".join([f"  - {job}" for job in jobs]) if jobs else "  No jobs scheduled"
        await update.message.reply_text(
            f"📋 **Scheduler Status**\n\n"
            f"Active jobs: {len(jobs)}\n"
            f"{job_info}\n\n"
            f"**Usage:**\n"
            f"`/testscheduler puzzle` - Test daily puzzle\n"
            f"`/testscheduler images` - Test daily images\n"
            f"`/testscheduler fact` - Test chess fact (all users)\n"
            f"`/testscheduler gpt` - Test GPT API connection\n"
            f"`/testscheduler myfact` - Get a fact just for you",
            parse_mode="Markdown"
        )
        return

    task = context.args[0].lower()

    if task == "puzzle":
        await update.message.reply_text("🧩 Testing daily puzzle...")
        await send_daily_puzzle()
        await update.message.reply_text("✅ Daily puzzle test completed. Check logs for details.")

    elif task == "images":
        await update.message.reply_text("🖼️ Testing daily images...")
        await send_daily_chess_images()
        await update.message.reply_text("✅ Daily images test completed. Check logs for details.")

    elif task == "fact":
        await update.message.reply_text("💡 Testing chess fact (sending to all users)...")
        await send_chess_fact()
        await update.message.reply_text("✅ Chess fact test completed. Check logs for details.")

    elif task == "gpt":
        await update.message.reply_text("🤖 Testing GPT API connection...")
        success = await test_api_connection()
        if success:
            await update.message.reply_text("✅ GPT API connection is working!")
        else:
            await update.message.reply_text("❌ GPT API connection failed. Check your API key and logs.")

    elif task == "myfact":
        await update.message.reply_text("🤖 Getting a chess fact just for you...")
        fact = await get_gpt_fact(user_id)
        await update.message.reply_text(fact, parse_mode="Markdown")

    else:
        await update.message.reply_text(
            f"❌ Unknown task: {task}\n\n"
            f"Available: puzzle, images, fact, gpt, myfact"
        )
