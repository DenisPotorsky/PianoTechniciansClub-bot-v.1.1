"""
Конфигурация бота
"""

import os
from dataclasses import dataclass
from typing import List
from dotenv import load_dotenv

# Загружаем переменные из .env файла
load_dotenv()


@dataclass
class BotConfig:
    """Конфигурация бота"""
    BOT_TOKEN: str
    ADMIN_ID: int
    CHANNEL_ID: int
    CHAT_ID: int
    TOOLS_CHAT_ID: int
    SUBSCRIPTION_PRICE: int
    SUBSCRIPTION_DAYS: int
    DATABASE_PATH: str

    # Ссылки для переходов
    CHANNEL_LINK: str = ""
    CHAT_LINK: str = ""
    TOOLS_LINK: str = ""

    # Белый список пользователей
    WHITELIST_USERS: List[int] = None

    # Кнопки (убрали "Обучающая информация")
    BUTTONS = {
        "about": "📖 О проекте",
        "join": "🔑 Присоединиться",
        "channel": "📢 Канал",
        "chat": "💬 Чат",
        "calculator": "🧮 Калькулятор для изготовления басовых струн",
        "service": "🔧 Поиск мастеров по городам",
        "tools": "🛠 Инструменты для обслуживания",
        "admin": "⚙️ Админ-панель",
        "pay": "💳 Перейти к оплате"
    }

    @classmethod
    def from_env(cls) -> 'BotConfig':
        """Загрузка конфигурации из переменных окружения"""
        whitelist_str = os.getenv("WHITELIST_USERS", "")
        whitelist_users = []
        if whitelist_str:
            whitelist_users = [int(x.strip()) for x in whitelist_str.split(",") if x.strip()]

        return cls(
            BOT_TOKEN=os.getenv("BOT_TOKEN", ""),
            ADMIN_ID=int(os.getenv("ADMIN_ID", 0)),
            CHANNEL_ID=int(os.getenv("CHANNEL_ID", 0)),
            CHAT_ID=int(os.getenv("CHAT_ID", 0)),
            TOOLS_CHAT_ID=int(os.getenv("TOOLS_CHAT_ID", 0)),
            SUBSCRIPTION_PRICE=int(os.getenv("SUBSCRIPTION_PRICE", 1000)),
            SUBSCRIPTION_DAYS=int(os.getenv("SUBSCRIPTION_DAYS", 30)),
            DATABASE_PATH=os.getenv("DATABASE_PATH", "club_bot.db"),
            WHITELIST_USERS=whitelist_users,
            CHANNEL_LINK=os.getenv("CHANNEL_LINK", ""),
            CHAT_LINK=os.getenv("CHAT_LINK", ""),
            TOOLS_LINK=os.getenv("TOOLS_LINK", "")
        )


config = BotConfig.from_env()

if not config.WHITELIST_USERS:
    config.WHITELIST_USERS = [
        589325785,
        474982734,
        274243165,
    ]

if not config.BOT_TOKEN:
    raise ValueError(
        "BOT_TOKEN не установлен! "
        "Создайте файл .env и добавьте BOT_TOKEN=ваш_токен"
    )

if config.ADMIN_ID == 0:
    raise ValueError(
        "ADMIN_ID не установлен! "
        "Добавьте ваш ID в файл .env"
    )