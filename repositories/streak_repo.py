"""
Streak Repository - Database operations for puzzle streaks.
"""

from datetime import date, timedelta
from core.database import get_pool


async def update_puzzle_streak(user_id: int):
    """
    Updates puzzle streak for a user when they solve a puzzle.
    Returns tuple: (new_streak, max_streak, streak_continued, streak_lost)
    """
    today = date.today()
    pool = get_pool()
    async with pool.acquire() as conn:
        user_data = await conn.fetchrow(
            """
            SELECT streak_count, max_streak, last_puzzle_date, puzzles_solved
            FROM users WHERE user_id = $1
            """,
            user_id,
        )

        if not user_data:
            return (0, 0, False, False)

        current_streak = user_data["streak_count"] or 0
        max_streak = user_data["max_streak"] or 0
        last_puzzle_date = user_data["last_puzzle_date"]
        puzzles_solved = (user_data["puzzles_solved"] or 0) + 1

        streak_continued = False
        streak_lost = False

        if last_puzzle_date is None:
            new_streak = 1
            streak_continued = True
        elif last_puzzle_date == today:
            new_streak = current_streak
        elif last_puzzle_date == today - timedelta(days=1):
            new_streak = current_streak + 1
            streak_continued = True
        else:
            if current_streak > 0:
                streak_lost = True
            new_streak = 1

        new_max_streak = max(max_streak, new_streak)

        await conn.execute(
            """
            UPDATE users SET
                streak_count = $2,
                max_streak = $3,
                last_puzzle_date = $4,
                puzzles_solved = $5
            WHERE user_id = $1
            """,
            user_id,
            new_streak,
            new_max_streak,
            today,
            puzzles_solved,
        )

        return (new_streak, new_max_streak, streak_continued, streak_lost)


async def get_user_streak(user_id: int):
    """Get streak information for a user."""
    pool = get_pool()
    async with pool.acquire() as conn:
        result = await conn.fetchrow(
            """
            SELECT streak_count, max_streak, last_puzzle_date, puzzles_solved
            FROM users WHERE user_id = $1
            """,
            user_id,
        )
        if result:
            return {
                "streak_count": result["streak_count"] or 0,
                "max_streak": result["max_streak"] or 0,
                "last_puzzle_date": result["last_puzzle_date"],
                "puzzles_solved": result["puzzles_solved"] or 0,
            }
        return {
            "streak_count": 0,
            "max_streak": 0,
            "last_puzzle_date": None,
            "puzzles_solved": 0,
        }


async def reset_streak(user_id: int):
    """Reset streak for a user."""
    pool = get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            "UPDATE users SET streak_count = 0 WHERE user_id = $1",
            user_id,
        )
