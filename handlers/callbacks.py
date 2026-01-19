"""
Callback Handlers - Handles inline button callbacks.
"""

import logging
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import CallbackQueryHandler, CallbackContext

from locales.messages import MESSAGES
from keyboards.menus import (
    get_main_menu_keyboard, get_profile_submenu_keyboard,
    get_settings_submenu_keyboard, get_back_button
)
from repositories.user_repo import (
    get_user_language, update_user_language, is_user_registered,
    remove_user, get_top_players
)
from repositories.streak_repo import update_puzzle_streak, get_user_streak
from repositories.rating_repo import get_rating_stats
from services.achievements import (
    check_puzzle_achievements, get_user_achievements_with_details,
    format_achievement_notification
)
from api.lichess_api import get_lichess_daily_puzzle
from utils.helpers import get_language_from_callback

logger = logging.getLogger(__name__)


def register_callback_handlers(app):
    """Register all callback query handlers."""
    app.add_handler(CallbackQueryHandler(language_callback, pattern="^set_lang_"))
    app.add_handler(CallbackQueryHandler(menu_callback, pattern="^menu_"))


async def language_callback(update: Update, context: CallbackContext) -> None:
    """Handle language selection callbacks."""
    query = update.callback_query
    user_id = query.from_user.id

    new_lang = get_language_from_callback(query.data)
    if not new_lang:
        return

    await update_user_language(user_id, new_lang)
    await query.answer()
    await query.edit_message_text(MESSAGES[new_lang]["language_set"])
    logger.info(f"User {user_id} changed language to {new_lang}")


async def menu_callback(update: Update, context: CallbackContext) -> None:
    """Handle menu button callbacks."""
    query = update.callback_query
    user_id = query.from_user.id
    user_lang = await get_user_language(user_id)
    action = query.data

    await query.answer()

    if action == "menu_puzzle":
        await handle_puzzle_callback(query, user_id, user_lang)

    elif action == "menu_streak":
        streak_data = await get_user_streak(user_id)
        message = MESSAGES[user_lang]["streak_message"].format(
            streak=streak_data["streak_count"],
            max_streak=streak_data["max_streak"],
            puzzles_solved=streak_data["puzzles_solved"],
        )
        await query.edit_message_text(message, parse_mode="Markdown", reply_markup=get_back_button())

    elif action == "menu_progress":
        await handle_progress_callback(query, user_id, user_lang)

    elif action == "menu_achievements":
        await handle_achievements_callback(query, user_id, user_lang)

    elif action == "menu_profile":
        await query.edit_message_text(
            MESSAGES[user_lang]["profile_menu"],
            reply_markup=get_profile_submenu_keyboard(user_lang),
            parse_mode="Markdown",
        )

    elif action == "menu_tournaments":
        await query.edit_message_text(MESSAGES[user_lang]["tournaments_prompt"], parse_mode="Markdown")
        await query.message.reply_text(
            MESSAGES[user_lang]["main_menu"],
            reply_markup=get_main_menu_keyboard(user_lang),
            parse_mode="Markdown",
        )

    elif action == "menu_settings":
        await query.edit_message_text(
            MESSAGES[user_lang]["settings_menu"],
            reply_markup=get_settings_submenu_keyboard(user_lang),
            parse_mode="Markdown",
        )

    elif action in ["menu_lichess_profile", "menu_chess_profile", "menu_setrating"]:
        msg_key = {
            "menu_lichess_profile": "lichess_profile_usage",
            "menu_chess_profile": "chess_profile_usage",
            "menu_setrating": "set_rating_usage",
        }[action]
        await query.edit_message_text(MESSAGES[user_lang][msg_key], parse_mode="Markdown")
        await query.message.reply_text(
            MESSAGES[user_lang]["main_menu"],
            reply_markup=get_main_menu_keyboard(user_lang),
            parse_mode="Markdown",
        )

    elif action == "menu_topplayers":
        top_players = await get_top_players(limit=10)
        if not top_players:
            message = MESSAGES[user_lang]["topplayers_no_data"]
        else:
            message = f"🏆 **{MESSAGES[user_lang]['topplayers_header']}**\n\n"
            for i, p in enumerate(top_players, start=1):
                message += f"{i}. **{p.get('chess_username', 'Unknown')}** - {p.get('user_rating', 'N/A')} Elo\n"
        await query.edit_message_text(message, parse_mode="Markdown", reply_markup=get_back_button("menu_profile"))

    elif action == "menu_language":
        keyboard = [
            [InlineKeyboardButton("🇦🇿 Azərbaycan", callback_data="set_lang_az"),
             InlineKeyboardButton("🇬🇧 English", callback_data="set_lang_en")],
            [InlineKeyboardButton("🇷🇺 Русский", callback_data="set_lang_ru"),
             InlineKeyboardButton("🇹🇷 Türkçe", callback_data="set_lang_tr")],
            [InlineKeyboardButton("◀️", callback_data="menu_settings")],
        ]
        await query.edit_message_text(
            MESSAGES[user_lang]["select_language"],
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown",
        )

    elif action == "menu_about":
        await query.edit_message_text(
            MESSAGES[user_lang]["about"],
            reply_markup=get_back_button("menu_settings"),
            parse_mode="Markdown",
            disable_web_page_preview=True,
        )

    elif action == "menu_donate":
        await query.edit_message_text(
            MESSAGES[user_lang]["donate_message"],
            reply_markup=get_back_button("menu_settings"),
            parse_mode="Markdown",
            disable_web_page_preview=True,
        )

    elif action == "menu_unsubscribe":
        if await is_user_registered(user_id):
            await remove_user(user_id)
            await query.edit_message_text(MESSAGES[user_lang]["unsubscribe_success"])
        else:
            await query.edit_message_text(MESSAGES[user_lang]["unsubscribe_already"])

    elif action == "menu_back":
        await query.edit_message_text(
            MESSAGES[user_lang]["main_menu"],
            reply_markup=get_main_menu_keyboard(user_lang),
            parse_mode="Markdown",
        )


async def handle_puzzle_callback(query, user_id, user_lang):
    """Handle puzzle menu callback."""
    puzzle = get_lichess_daily_puzzle()
    if not puzzle:
        await query.edit_message_text(MESSAGES[user_lang]["puzzle_error"])
        return

    message = MESSAGES[user_lang]["puzzle_message"].format(
        url=puzzle["url"], rating=puzzle["rating"], plays=puzzle["plays"]
    )
    await query.edit_message_text(message, parse_mode="Markdown", disable_web_page_preview=True)

    streak, _, streak_continued, streak_lost = await update_puzzle_streak(user_id)

    if streak_lost:
        await query.message.reply_text(MESSAGES[user_lang]["streak_lost"], parse_mode="Markdown")
    elif streak_continued and streak > 1:
        await query.message.reply_text(
            MESSAGES[user_lang]["streak_continued"].format(streak=streak),
            parse_mode="Markdown",
        )

    new_achievements = await check_puzzle_achievements(user_id, user_lang)
    for aid in new_achievements:
        notification = format_achievement_notification(aid, user_lang)
        if notification:
            await query.message.reply_text(
                MESSAGES[user_lang]["achievement_unlocked"] + notification,
                parse_mode="Markdown",
            )

    await query.message.reply_text(
        MESSAGES[user_lang]["main_menu"],
        reply_markup=get_main_menu_keyboard(user_lang),
        parse_mode="Markdown",
    )


async def handle_progress_callback(query, user_id, user_lang):
    """Handle progress menu callback."""
    stats = await get_rating_stats(user_id)
    if stats["total_records"] == 0:
        message = MESSAGES[user_lang]["no_rating_history"]
    else:
        message = MESSAGES[user_lang]["progress_header"]
        if stats["latest_rating"]:
            message += MESSAGES[user_lang]["progress_current"].format(rating=stats["latest_rating"])
        if stats["week_change"] is not None:
            change = MESSAGES[user_lang]["rating_change_positive" if stats["week_change"] >= 0 else "rating_change_negative"].format(change=stats["week_change"])
            message += MESSAGES[user_lang]["progress_week"].format(change=change)
        if stats["month_change"] is not None:
            change = MESSAGES[user_lang]["rating_change_positive" if stats["month_change"] >= 0 else "rating_change_negative"].format(change=stats["month_change"])
            message += MESSAGES[user_lang]["progress_month"].format(change=change)
        if stats["max_rating"]:
            message += MESSAGES[user_lang]["progress_highest"].format(rating=stats["max_rating"])
        if stats["min_rating"]:
            message += MESSAGES[user_lang]["progress_lowest"].format(rating=stats["min_rating"])

    await query.edit_message_text(message, parse_mode="Markdown", reply_markup=get_back_button())


async def handle_achievements_callback(query, user_id, user_lang):
    """Handle achievements menu callback."""
    data = await get_user_achievements_with_details(user_id, user_lang)
    if not data["earned"] and not data["unearned"]:
        message = MESSAGES[user_lang]["no_achievements"]
    else:
        message = MESSAGES[user_lang]["achievements_header"]
        if data["earned"]:
            message += MESSAGES[user_lang]["achievements_earned"]
            for a in data["earned"]:
                message += f"{a['icon']} **{a['title']}** - {a['description']}\n"
        if data["unearned"]:
            message += MESSAGES[user_lang]["achievements_unearned"]
            for a in data["unearned"]:
                message += f"🔒 ~~{a['title']}~~ - {a['description']}\n"

    await query.edit_message_text(message, parse_mode="Markdown", reply_markup=get_back_button())
