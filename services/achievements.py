"""
Achievement Service - Business logic for achievements.
"""

from repositories.achievement_repo import add_achievement, get_achievements, has_achievement
from repositories.streak_repo import get_user_streak

# Achievement definitions with translations
ACHIEVEMENTS = {
    "first_puzzle": {
        "az": {"title": "İlk Addım", "description": "İlk puzzle həll et"},
        "en": {"title": "First Step", "description": "Solve your first puzzle"},
        "ru": {"title": "Первый Шаг", "description": "Решите первую головоломку"},
        "tr": {"title": "İlk Adım", "description": "İlk bulmacayı çöz"},
        "icon": "🎯",
    },
    "streak_7": {
        "az": {"title": "Həftəlik Döyüşçü", "description": "7 gün ardıcıl streak"},
        "en": {"title": "Weekly Warrior", "description": "7 day streak"},
        "ru": {"title": "Недельный Воин", "description": "7 дней подряд"},
        "tr": {"title": "Haftalık Savaşçı", "description": "7 gün streak"},
        "icon": "🔥",
    },
    "streak_30": {
        "az": {"title": "Aylıq Şampiyon", "description": "30 gün ardıcıl streak"},
        "en": {"title": "Monthly Champion", "description": "30 day streak"},
        "ru": {"title": "Месячный Чемпион", "description": "30 дней подряд"},
        "tr": {"title": "Aylık Şampiyon", "description": "30 gün streak"},
        "icon": "🏆",
    },
    "streak_100": {
        "az": {"title": "Əfsanə", "description": "100 gün ardıcıl streak"},
        "en": {"title": "Legend", "description": "100 day streak"},
        "ru": {"title": "Легенда", "description": "100 дней подряд"},
        "tr": {"title": "Efsane", "description": "100 gün streak"},
        "icon": "👑",
    },
    "puzzles_10": {
        "az": {"title": "Tapmaca Ovçusu", "description": "10 puzzle həll et"},
        "en": {"title": "Puzzle Hunter", "description": "Solve 10 puzzles"},
        "ru": {"title": "Охотник за Головоломками", "description": "Решите 10 головоломок"},
        "tr": {"title": "Bulmaca Avcısı", "description": "10 bulmaca çöz"},
        "icon": "🎲",
    },
    "puzzles_50": {
        "az": {"title": "Tapmaca Ustası", "description": "50 puzzle həll et"},
        "en": {"title": "Puzzle Master", "description": "Solve 50 puzzles"},
        "ru": {"title": "Мастер Головоломок", "description": "Решите 50 головоломок"},
        "tr": {"title": "Bulmaca Ustası", "description": "50 bulmaca çöz"},
        "icon": "🧩",
    },
    "puzzles_100": {
        "az": {"title": "Tapmaca Əfsanəsi", "description": "100 puzzle həll et"},
        "en": {"title": "Puzzle Legend", "description": "Solve 100 puzzles"},
        "ru": {"title": "Легенда Головоломок", "description": "Решите 100 головоломок"},
        "tr": {"title": "Bulmaca Efsanesi", "description": "100 bulmaca çöz"},
        "icon": "💎",
    },
    "rating_1500": {
        "az": {"title": "Yüksələn Ulduz", "description": "1500+ rating əldə et"},
        "en": {"title": "Rising Star", "description": "Reach 1500+ rating"},
        "ru": {"title": "Восходящая Звезда", "description": "Достигните рейтинга 1500+"},
        "tr": {"title": "Yükselen Yıldız", "description": "1500+ reyting elde et"},
        "icon": "⭐",
    },
    "rating_1800": {
        "az": {"title": "Güclü Oyunçu", "description": "1800+ rating əldə et"},
        "en": {"title": "Strong Player", "description": "Reach 1800+ rating"},
        "ru": {"title": "Сильный Игрок", "description": "Достигните рейтинга 1800+"},
        "tr": {"title": "Güçlü Oyuncu", "description": "1800+ reyting elde et"},
        "icon": "🌟",
    },
    "rating_2000": {
        "az": {"title": "Usta", "description": "2000+ rating əldə et"},
        "en": {"title": "Master", "description": "Reach 2000+ rating"},
        "ru": {"title": "Мастер", "description": "Достигните рейтинга 2000+"},
        "tr": {"title": "Usta", "description": "2000+ reyting elde et"},
        "icon": "🏅",
    },
}


async def check_puzzle_achievements(user_id: int, lang: str = "en"):
    """Check and grant puzzle-related achievements. Returns list of newly earned."""
    new_achievements = []
    streak_data = await get_user_streak(user_id)

    puzzles_solved = streak_data["puzzles_solved"]
    max_streak = streak_data["max_streak"]

    # Check achievements
    checks = [
        (puzzles_solved >= 1, "first_puzzle"),
        (puzzles_solved >= 10, "puzzles_10"),
        (puzzles_solved >= 50, "puzzles_50"),
        (puzzles_solved >= 100, "puzzles_100"),
        (max_streak >= 7, "streak_7"),
        (max_streak >= 30, "streak_30"),
        (max_streak >= 100, "streak_100"),
    ]

    for condition, achievement_id in checks:
        if condition and not await has_achievement(user_id, achievement_id):
            if await add_achievement(user_id, achievement_id):
                new_achievements.append(achievement_id)

    return new_achievements


async def check_rating_achievements(user_id: int, rating: int):
    """Check and grant rating-related achievements. Returns list of newly earned."""
    new_achievements = []

    checks = [
        (rating >= 1500, "rating_1500"),
        (rating >= 1800, "rating_1800"),
        (rating >= 2000, "rating_2000"),
    ]

    for condition, achievement_id in checks:
        if condition and not await has_achievement(user_id, achievement_id):
            if await add_achievement(user_id, achievement_id):
                new_achievements.append(achievement_id)

    return new_achievements


async def get_user_achievements_with_details(user_id: int, lang: str = "en"):
    """Get user achievements with full details."""
    earned_records = await get_achievements(user_id)
    earned_ids = {record["achievement_id"] for record in earned_records}

    earned = []
    unearned = []

    for achievement_id, data in ACHIEVEMENTS.items():
        achievement_info = {
            "id": achievement_id,
            "icon": data["icon"],
            "title": data.get(lang, data["en"])["title"],
            "description": data.get(lang, data["en"])["description"],
        }

        if achievement_id in earned_ids:
            for record in earned_records:
                if record["achievement_id"] == achievement_id:
                    achievement_info["earned_at"] = record["earned_at"]
                    break
            earned.append(achievement_info)
        else:
            unearned.append(achievement_info)

    return {"earned": earned, "unearned": unearned}


def format_achievement_notification(achievement_id: str, lang: str = "en"):
    """Format an achievement notification message."""
    if achievement_id not in ACHIEVEMENTS:
        return None

    data = ACHIEVEMENTS[achievement_id]
    title = data.get(lang, data["en"])["title"]
    description = data.get(lang, data["en"])["description"]
    icon = data["icon"]

    return f"{icon} **{title}**\n{description}"
