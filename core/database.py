"""
Database module - Connection pool and table management.
"""

import asyncpg
from config import POSTGRES_URI

# Global connection pool
_db_pool = None


async def init_db():
    """Initialize database connection pool."""
    global _db_pool
    _db_pool = await asyncpg.create_pool(dsn=POSTGRES_URI)


def get_pool():
    """Get the database connection pool."""
    return _db_pool


async def create_tables():
    """Create all required database tables."""
    async with _db_pool.acquire() as conn:
        # Users table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                user_id BIGINT UNIQUE NOT NULL,
                first_joined TIMESTAMP,
                language VARCHAR(10),
                user_rating INTEGER,
                chess_username VARCHAR(100),
                streak_count INTEGER DEFAULT 0,
                max_streak INTEGER DEFAULT 0,
                last_puzzle_date DATE,
                puzzles_solved INTEGER DEFAULT 0
            )
        """)

        # Rating history table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS rating_history (
                id SERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL REFERENCES users(user_id),
                rating INTEGER NOT NULL,
                recorded_at TIMESTAMP DEFAULT NOW()
            )
        """)

        # Achievements table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS user_achievements (
                id SERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL REFERENCES users(user_id),
                achievement_id VARCHAR(50) NOT NULL,
                earned_at TIMESTAMP DEFAULT NOW(),
                UNIQUE(user_id, achievement_id)
            )
        """)


async def migrate_users_table():
    """Add new columns to existing users table if they don't exist."""
    async with _db_pool.acquire() as conn:
        columns = ["streak_count", "max_streak", "last_puzzle_date", "puzzles_solved"]
        types = ["INTEGER DEFAULT 0", "INTEGER DEFAULT 0", "DATE", "INTEGER DEFAULT 0"]

        for col, col_type in zip(columns, types):
            await conn.execute(f"""
                DO $$
                BEGIN
                    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                        WHERE table_name='users' AND column_name='{col}') THEN
                        ALTER TABLE users ADD COLUMN {col} {col_type};
                    END IF;
                END $$;
            """)


async def close_db():
    """Close the database connection pool."""
    global _db_pool
    if _db_pool:
        await _db_pool.close()
        _db_pool = None
