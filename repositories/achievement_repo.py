"""
Achievement Repository - Database operations for achievements.
"""

from core.database import get_pool


async def add_achievement(user_id: int, achievement_id: str):
    """Grant an achievement to a user. Returns True if newly granted."""
    pool = get_pool()
    async with pool.acquire() as conn:
        try:
            await conn.execute(
                """
                INSERT INTO user_achievements (user_id, achievement_id)
                VALUES ($1, $2)
                ON CONFLICT (user_id, achievement_id) DO NOTHING
                """,
                user_id,
                achievement_id,
            )
            result = await conn.fetchval(
                """
                SELECT 1 FROM user_achievements
                WHERE user_id = $1 AND achievement_id = $2
                AND earned_at >= NOW() - INTERVAL '1 second'
                """,
                user_id,
                achievement_id,
            )
            return result is not None
        except Exception:
            return False


async def get_achievements(user_id: int):
    """Get all achievements for a user."""
    pool = get_pool()
    async with pool.acquire() as conn:
        return await conn.fetch(
            """
            SELECT achievement_id, earned_at FROM user_achievements
            WHERE user_id = $1
            ORDER BY earned_at DESC
            """,
            user_id,
        )


async def has_achievement(user_id: int, achievement_id: str) -> bool:
    """Check if a user has a specific achievement."""
    pool = get_pool()
    async with pool.acquire() as conn:
        result = await conn.fetchval(
            """
            SELECT 1 FROM user_achievements
            WHERE user_id = $1 AND achievement_id = $2
            """,
            user_id,
            achievement_id,
        )
        return result is not None
