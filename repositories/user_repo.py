"""
User Repository - Database operations for users.
"""

from core.database import get_pool


async def add_user(user_id: int, language: str = "en"):
    """Add a new user to the database."""
    pool = get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO users (user_id, first_joined, language)
            VALUES ($1, NOW(), $2)
            ON CONFLICT (user_id) DO NOTHING
            """,
            user_id,
            language,
        )


async def remove_user(user_id: int):
    """Remove a user and all related data from the database."""
    pool = get_pool()
    async with pool.acquire() as conn:
        # Delete from related tables first (foreign key constraints)
        await conn.execute("DELETE FROM user_achievements WHERE user_id = $1", user_id)
        await conn.execute("DELETE FROM rating_history WHERE user_id = $1", user_id)
        # Then delete the user
        await conn.execute("DELETE FROM users WHERE user_id = $1", user_id)


async def is_user_registered(user_id: int) -> bool:
    """Check if a user is registered."""
    pool = get_pool()
    async with pool.acquire() as conn:
        result = await conn.fetchval(
            "SELECT 1 FROM users WHERE user_id = $1", user_id
        )
        return result is not None


async def get_user_language(user_id: int) -> str:
    """Get user's preferred language."""
    pool = get_pool()
    async with pool.acquire() as conn:
        result = await conn.fetchval(
            "SELECT language FROM users WHERE user_id = $1", user_id
        )
        return result or "en"


async def update_user_language(user_id: int, language: str):
    """Update user's preferred language."""
    pool = get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO users (user_id, language)
            VALUES ($1, $2)
            ON CONFLICT (user_id) DO UPDATE SET language = EXCLUDED.language
            """,
            user_id,
            language,
        )


async def update_user_rating(user_id: int, rating: int, username: str):
    """Update user's chess rating."""
    pool = get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO users (user_id, user_rating, chess_username)
            VALUES ($1, $2, $3)
            ON CONFLICT (user_id) DO UPDATE SET
                user_rating = EXCLUDED.user_rating,
                chess_username = EXCLUDED.chess_username
            """,
            user_id,
            rating,
            username,
        )


async def get_user_data(user_id: int, fields=None):
    """Get user data with specified fields."""
    fields_str = ", ".join(fields) if fields else "*"
    pool = get_pool()
    async with pool.acquire() as conn:
        result = await conn.fetchrow(
            f"SELECT {fields_str} FROM users WHERE user_id = $1", user_id
        )
        return dict(result) if result else None


async def get_user_rating(user_id: int):
    """Get user's current rating."""
    pool = get_pool()
    async with pool.acquire() as conn:
        return await conn.fetchval(
            "SELECT user_rating FROM users WHERE user_id = $1", user_id
        )


async def get_user_count() -> int:
    """Get total number of registered users."""
    pool = get_pool()
    async with pool.acquire() as conn:
        return await conn.fetchval("SELECT COUNT(*) FROM users")


async def get_all_user_ids():
    """Get all registered user IDs."""
    pool = get_pool()
    async with pool.acquire() as conn:
        result = await conn.fetch("SELECT user_id FROM users")
        return [record["user_id"] for record in result]


async def get_top_players(limit=10):
    """Get top players by rating."""
    pool = get_pool()
    async with pool.acquire() as conn:
        return await conn.fetch(
            """
            SELECT user_id, chess_username, user_rating FROM users
            WHERE user_rating IS NOT NULL
            ORDER BY user_rating DESC
            LIMIT $1
            """,
            limit,
        )
