"""
Helper utilities for the bot.
"""

from repositories.user_repo import get_user_language
from locales.messages import MESSAGES


async def get_message(user_id: int, key: str) -> str:
    """Get a localized message for a user."""
    user_lang = await get_user_language(user_id)
    return MESSAGES.get(user_lang, MESSAGES["en"]).get(key, "Message not found")


def get_language_from_callback(data: str) -> str:
    """Extract language code from callback data."""
    lang_map = {
        "set_lang_az": "az",
        "set_lang_en": "en",
        "set_lang_ru": "ru",
        "set_lang_tr": "tr",
    }
    return lang_map.get(data)
