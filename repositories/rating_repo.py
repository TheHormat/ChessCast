"""
Rating Repository - Database operations for rating history.
"""

from core.database import get_pool


async def add_rating_history(user_id: int, rating: int):
    """Add a new rating record to history."""
    pool = get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO rating_history (user_id, rating)
            VALUES ($1, $2)
            """,
            user_id,
            rating,
        )


async def get_rating_history(user_id: int, days: int = 30):
    """Get rating history for the last X days."""
    pool = get_pool()
    async with pool.acquire() as conn:
        return await conn.fetch(
            """
            SELECT rating, recorded_at FROM rating_history
            WHERE user_id = $1 AND recorded_at >= NOW() - INTERVAL '%s days'
            ORDER BY recorded_at ASC
            """
            % days,
            user_id,
        )


async def get_rating_stats(user_id: int):
    """Get comprehensive rating statistics."""
    pool = get_pool()
    async with pool.acquire() as conn:
        all_time = await conn.fetchrow(
            """
            SELECT
                MIN(rating) as min_rating,
                MAX(rating) as max_rating,
                COUNT(*) as total_records
            FROM rating_history
            WHERE user_id = $1
            """,
            user_id,
        )

        week_first = await conn.fetchval(
            """
            SELECT rating FROM rating_history
            WHERE user_id = $1 AND recorded_at >= NOW() - INTERVAL '7 days'
            ORDER BY recorded_at ASC LIMIT 1
            """,
            user_id,
        )

        month_first = await conn.fetchval(
            """
            SELECT rating FROM rating_history
            WHERE user_id = $1 AND recorded_at >= NOW() - INTERVAL '30 days'
            ORDER BY recorded_at ASC LIMIT 1
            """,
            user_id,
        )

        latest = await conn.fetchval(
            """
            SELECT rating FROM rating_history
            WHERE user_id = $1
            ORDER BY recorded_at DESC LIMIT 1
            """,
            user_id,
        )

        return {
            "min_rating": all_time["min_rating"] if all_time else None,
            "max_rating": all_time["max_rating"] if all_time else None,
            "total_records": all_time["total_records"] if all_time else 0,
            "latest_rating": latest,
            "week_first": week_first,
            "month_first": month_first,
            "week_change": (latest - week_first) if (latest and week_first) else None,
            "month_change": (latest - month_first) if (latest and month_first) else None,
        }
