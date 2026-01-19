"""
Menu Keyboards - Inline keyboard builders for bot menus.
"""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup


# Menu text translations
MENU_TEXTS = {
    "az": {
        "puzzle": "🧩 Puzzle",
        "streak": "🔥 Streak",
        "progress": "📈 İrəliləyiş",
        "achievements": "🏆 Başarılar",
        "profile": "👤 Profil",
        "tournaments": "⚔️ Turnirlər",
        "settings": "⚙️ Ayarlar",
        "lichess": "♞ Lichess",
        "chesscom": "♟ Chess.com",
        "setrating": "📊 Rating Qeyd Et",
        "top": "🏆 Top Oyunçular",
        "back": "◀️ Geri",
        "language": "🌍 Dil",
        "about": "ℹ️ Haqqında",
        "donate": "☕ Dəstək",
        "unsubscribe": "🚫 Abunəlikdən Çıx",
    },
    "en": {
        "puzzle": "🧩 Puzzle",
        "streak": "🔥 Streak",
        "progress": "📈 Progress",
        "achievements": "🏆 Achievements",
        "profile": "👤 Profile",
        "tournaments": "⚔️ Tournaments",
        "settings": "⚙️ Settings",
        "lichess": "♞ Lichess",
        "chesscom": "♟ Chess.com",
        "setrating": "📊 Set Rating",
        "top": "🏆 Top Players",
        "back": "◀️ Back",
        "language": "🌍 Language",
        "about": "ℹ️ About",
        "donate": "☕ Donate",
        "unsubscribe": "🚫 Unsubscribe",
    },
    "ru": {
        "puzzle": "🧩 Головоломка",
        "streak": "🔥 Серия",
        "progress": "📈 Прогресс",
        "achievements": "🏆 Достижения",
        "profile": "👤 Профиль",
        "tournaments": "⚔️ Турниры",
        "settings": "⚙️ Настройки",
        "lichess": "♞ Lichess",
        "chesscom": "♟ Chess.com",
        "setrating": "📊 Установить Рейтинг",
        "top": "🏆 Топ Игроки",
        "back": "◀️ Назад",
        "language": "🌍 Язык",
        "about": "ℹ️ О боте",
        "donate": "☕ Поддержать",
        "unsubscribe": "🚫 Отписаться",
    },
    "tr": {
        "puzzle": "🧩 Bulmaca",
        "streak": "🔥 Seri",
        "progress": "📈 İlerleme",
        "achievements": "🏆 Başarılar",
        "profile": "👤 Profil",
        "tournaments": "⚔️ Turnuvalar",
        "settings": "⚙️ Ayarlar",
        "lichess": "♞ Lichess",
        "chesscom": "♟ Chess.com",
        "setrating": "📊 Reyting Belirle",
        "top": "🏆 Top Oyuncular",
        "back": "◀️ Geri",
        "language": "🌍 Dil",
        "about": "ℹ️ Hakkında",
        "donate": "☕ Destek",
        "unsubscribe": "🚫 Abonelikten Çık",
    },
}


def get_texts(lang: str) -> dict:
    """Get menu texts for a language."""
    return MENU_TEXTS.get(lang, MENU_TEXTS["en"])


def get_main_menu_keyboard(lang: str = "en") -> InlineKeyboardMarkup:
    """Returns the main menu inline keyboard."""
    t = get_texts(lang)

    keyboard = [
        [
            InlineKeyboardButton(t["puzzle"], callback_data="menu_puzzle"),
            InlineKeyboardButton(t["streak"], callback_data="menu_streak"),
        ],
        [
            InlineKeyboardButton(t["progress"], callback_data="menu_progress"),
            InlineKeyboardButton(t["achievements"], callback_data="menu_achievements"),
        ],
        [
            InlineKeyboardButton(t["profile"], callback_data="menu_profile"),
            InlineKeyboardButton(t["tournaments"], callback_data="menu_tournaments"),
        ],
        [
            InlineKeyboardButton(t["settings"], callback_data="menu_settings"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_profile_submenu_keyboard(lang: str = "en") -> InlineKeyboardMarkup:
    """Returns profile submenu keyboard."""
    t = get_texts(lang)

    keyboard = [
        [
            InlineKeyboardButton(t["lichess"], callback_data="menu_lichess_profile"),
            InlineKeyboardButton(t["chesscom"], callback_data="menu_chess_profile"),
        ],
        [
            InlineKeyboardButton(t["setrating"], callback_data="menu_setrating"),
            InlineKeyboardButton(t["top"], callback_data="menu_topplayers"),
        ],
        [InlineKeyboardButton(t["back"], callback_data="menu_back")],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_settings_submenu_keyboard(lang: str = "en") -> InlineKeyboardMarkup:
    """Returns settings submenu keyboard."""
    t = get_texts(lang)

    keyboard = [
        [
            InlineKeyboardButton(t["language"], callback_data="menu_language"),
            InlineKeyboardButton(t["about"], callback_data="menu_about"),
        ],
        [
            InlineKeyboardButton(t["donate"], callback_data="menu_donate"),
            InlineKeyboardButton(t["unsubscribe"], callback_data="menu_unsubscribe"),
        ],
        [InlineKeyboardButton(t["back"], callback_data="menu_back")],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_language_keyboard(back_callback: str = "menu_settings") -> InlineKeyboardMarkup:
    """Returns language selection keyboard."""
    keyboard = [
        [
            InlineKeyboardButton("🇦🇿 Azərbaycan", callback_data="set_lang_az"),
            InlineKeyboardButton("🇬🇧 English", callback_data="set_lang_en"),
        ],
        [
            InlineKeyboardButton("🇷🇺 Русский", callback_data="set_lang_ru"),
            InlineKeyboardButton("🇹🇷 Türkçe", callback_data="set_lang_tr"),
        ],
        [InlineKeyboardButton("◀️", callback_data=back_callback)],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_back_button(callback_data: str = "menu_back") -> InlineKeyboardMarkup:
    """Returns a simple back button keyboard."""
    return InlineKeyboardMarkup([[InlineKeyboardButton("◀️", callback_data=callback_data)]])
