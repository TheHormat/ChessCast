"""Handlers package - Contains all bot command and callback handlers."""

from handlers.commands import register_command_handlers
from handlers.callbacks import register_callback_handlers

__all__ = ["register_command_handlers", "register_callback_handlers"]
