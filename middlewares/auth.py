"""
Минимальные для авторизации
"""

from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from config import config
from database import Database


class SubscriptionMiddleware(BaseMiddleware):
    """Минималь для проверки подписки"""

    def __init__(self):
        super().__init__()
        self.db = Database(config.DATABASE_PATH)

    async def __call__(
            self,
            handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
            event: Message,
            data: Dict[str, Any]
    ) -> Any:
        # Здесь логика проверки подписки
        # Возвращаем результат обработки
        return await handler(event, data)