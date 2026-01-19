"""Locales package - Contains translations and prompts."""

from locales.messages import MESSAGES
from locales.prompts import GPT_PROMPTS, topics_by_language, topic_instruction_by_language

__all__ = ["MESSAGES", "GPT_PROMPTS", "topics_by_language", "topic_instruction_by_language"]
