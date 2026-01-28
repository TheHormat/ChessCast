"""
GPT API Module - OpenAI ChatGPT integration for chess facts.
"""

import os
import logging
import random
import asyncio
from dotenv import load_dotenv
from openai import AsyncOpenAI
from repositories.user_repo import get_user_language
from locales.prompts import (
    GPT_PROMPTS,
    topics_by_language,
    topic_instruction_by_language,
)
from core.static_facts import CHESS_FACTS

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("bot.log"),
        logging.StreamHandler(),
    ],
)

logger = logging.getLogger(__name__)

load_dotenv()
GPT_API_KEY = os.getenv("GPT_API_KEY")

# Initialize OpenAI async client
client = AsyncOpenAI(api_key=GPT_API_KEY)

# Model configuration
GPT_MODEL = "gpt-4o-mini"  # Cost-effective and fast model
MAX_TOKENS = 500
TEMPERATURE = 0.8


def get_static_fallback_fact(user_lang: str) -> str:
    """Get a random static chess fact as fallback."""
    facts = CHESS_FACTS.get(user_lang, CHESS_FACTS["en"])
    return random.choice(facts)


async def get_chess_fact(user_id, max_retries: int = 3):
    """
    Get chess fact from OpenAI GPT API with retry and fallback to static facts.

    Args:
        user_id: Telegram user ID
        max_retries: Maximum number of retry attempts

    Returns:
        str: Chess fact from GPT or static fallback
    """
    user_lang = await get_user_language(user_id)

    if not user_lang or user_lang not in GPT_PROMPTS:
        user_lang = "en"

    for attempt in range(max_retries):
        try:
            logger.info(f"Sending request to OpenAI API (attempt {attempt + 1}/{max_retries})...")

            # Build the prompt
            prompt_template = GPT_PROMPTS[user_lang]
            topics = topics_by_language.get(user_lang, topics_by_language["en"])
            selected_topic = random.choice(topics)
            topic_instruction = topic_instruction_by_language.get(
                user_lang, topic_instruction_by_language["en"]
            )

            user_message = (
                prompt_template
                + f"\n{topic_instruction}: **{selected_topic}**."
                + "\nRespond entirely in this language and do not use any other language."
            )

            # Make API request
            response = await client.chat.completions.create(
                model=GPT_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a chess expert and historian. Provide interesting, accurate, and engaging chess facts. Use markdown formatting for emphasis."
                    },
                    {
                        "role": "user",
                        "content": user_message
                    }
                ],
                max_tokens=MAX_TOKENS,
                temperature=TEMPERATURE,
            )

            result = response.choices[0].message.content
            logger.info(f"✅ OpenAI API response received (tokens used: {response.usage.total_tokens})")
            return result

        except Exception as e:
            error_str = str(e).lower()

            # Check for rate limit or quota errors
            if "429" in str(e) or "rate" in error_str or "quota" in error_str or "limit" in error_str:
                logger.warning(f"⚠️ OpenAI API rate limit (attempt {attempt + 1}): {e}")

                if attempt < max_retries - 1:
                    wait_time = (attempt + 1) * 20  # 20s, 40s, 60s
                    logger.info(f"⏳ Waiting {wait_time}s before retry...")
                    await asyncio.sleep(wait_time)
                else:
                    logger.info("📚 Using static chess fact as fallback (rate limit)")
                    return get_static_fallback_fact(user_lang)

            # Check for authentication errors
            elif "401" in str(e) or "invalid" in error_str and "key" in error_str:
                logger.error(f"❌ OpenAI API authentication error: {e}")
                logger.info("📚 Using static chess fact as fallback (auth error)")
                return get_static_fallback_fact(user_lang)

            # Check for insufficient quota/billing errors
            elif "insufficient" in error_str or "billing" in error_str:
                logger.error(f"❌ OpenAI API billing/quota error: {e}")
                logger.info("📚 Using static chess fact as fallback (billing error)")
                return get_static_fallback_fact(user_lang)

            # Other errors
            else:
                logger.error(f"❌ OpenAI API Error: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(5)
                else:
                    return get_static_fallback_fact(user_lang)

    # Should not reach here, but just in case
    return get_static_fallback_fact(user_lang)


async def test_api_connection() -> bool:
    """
    Test if OpenAI API connection is working.

    Returns:
        bool: True if connection is successful, False otherwise
    """
    try:
        response = await client.chat.completions.create(
            model=GPT_MODEL,
            messages=[{"role": "user", "content": "Say 'OK' if you can hear me."}],
            max_tokens=10,
        )
        logger.info("✅ OpenAI API connection test successful")
        return True
    except Exception as e:
        logger.error(f"❌ OpenAI API connection test failed: {e}")
        return False
