import os
import logging
import random
from dotenv import load_dotenv
from google import genai
from repositories.user_repo import get_user_language
from locales.prompts import (
    GPT_PROMPTS,
    topics_by_language,
    topic_instruction_by_language,
)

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
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Initialize Gemini client
client = genai.Client(api_key=GEMINI_API_KEY)


async def get_chess_fact(user_id):
    try:
        logger.info("Sending request to Gemini API...")
        user_lang = await get_user_language(user_id)

        if not user_lang or user_lang not in GPT_PROMPTS:
            user_lang = "en"

        prompt_template = GPT_PROMPTS[user_lang]

        topics = topics_by_language.get(user_lang, topics_by_language["en"])
        selected_topic = random.choice(topics)

        topic_instruction = topic_instruction_by_language.get(
            user_lang, topic_instruction_by_language["en"]
        )

        prompt = (
            prompt_template
            + f"\n{topic_instruction}: **{selected_topic}**."
            + "\nRespond entirely in this language and do not use any other language."
        )

        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt,
        )

        return response.text

    except Exception as e:
        logger.error(f"Gemini API Error: {e}")
        return "⚠️ Failed to connect to AI API, please try again later!"
