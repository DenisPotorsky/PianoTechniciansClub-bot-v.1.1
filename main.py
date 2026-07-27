"""
Главный файл бота
"""

import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand, BotCommandScopeDefault
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession

from config import config
from database import Database
from handlers import base, subscription, service, training, calculator, admin
from middlewares.auth import SubscriptionMiddleware


# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def set_commands(bot: Bot):
    """Установка команд бота"""
    commands = [
        BotCommand(command="start", description="🚀 Запустить бота"),
        BotCommand(command="help", description="❓ Помощь"),
    ]
    await bot.set_my_commands(commands, BotCommandScopeDefault())


async def main():
    """Главная функция"""
    try:
        # Проверяем конфигурацию
        if not config.BOT_TOKEN:
            logger.error("❌ BOT_TOKEN не установлен в .env файле!")
            return

        if config.ADMIN_ID == 0:
            logger.error("❌ ADMIN_ID не установлен в .env файле!")
            return

        # Создаем сессию с увеличенным таймаутом
        session = AiohttpSession()

        # Инициализация с настройками
        bot = Bot(
            token=config.BOT_TOKEN,
            session=session,
            default=DefaultBotProperties(parse_mode="HTML")
        )
        storage = MemoryStorage()
        dp = Dispatcher(storage=storage)

        # Подключаем мидлвари
        dp.message.middleware(SubscriptionMiddleware())
        dp.callback_query.middleware(SubscriptionMiddleware())

        # Подключаем роутеры
        dp.include_router(base.router)
        dp.include_router(subscription.router)
        dp.include_router(service.router)
        dp.include_router(training.router)
        dp.include_router(calculator.router)
        dp.include_router(admin.router)

        # Устанавливаем команды
        await set_commands(bot)

        # Получаем информацию о боте
        me = await bot.get_me()

        logger.info(f"🚀 Бот запущен: @{me.username}")
        logger.info(f"🆔 Bot ID: {me.id}")
        logger.info(f"👤 Admin ID: {config.ADMIN_ID}")

        # Удаляем вебхук перед запуском polling
        await bot.delete_webhook(drop_pending_updates=True)
        logger.info("🔄 Webhook удален")

        # Запускаем polling с обработкой конфликтов
        try:
            await dp.start_polling(
                bot,
                allowed_updates=["message", "callback_query"],
                skip_updates=True  # Пропускаем старые обновления
            )
        except Exception as e:
            if "Conflict" in str(e):
                logger.error("⚠️ Обнаружен конфликт!")
                logger.info("💡 Решение:")
                logger.info("   1. Закройте все другие экземпляры бота")
                logger.info("   2. Используйте команду: pkill -f 'PianoTechniciansClub'")
                logger.info("   3. Подождите 30 секунд")
                logger.info("   4. Запустите бота снова")
                return
            raise

    except Exception as e:
        logger.error(f"❌ Ошибка при запуске бота: {e}")
        raise
    finally:
        if 'bot' in locals():
            await bot.session.close()
            logger.info("🔒 Сессия бота закрыта")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("⏹ Бот остановлен")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")