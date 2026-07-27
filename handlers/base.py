"""
Базовые обработчики команд
"""

import logging
from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from config import config
from database import Database
from keyboards import KeyboardFactory


# Настройка логирования
logger = logging.getLogger(__name__)

router = Router()
db = Database(config.DATABASE_PATH)


class BaseStates(StatesGroup):
    """Состояния для базовых обработчиков"""
    main = State()


def check_user_access(user) -> bool:
    """Проверка доступа пользователя (подписка или белый список)"""
    if not user:
        return False
    return user.is_active_subscriber or user.is_whitelisted or db.is_user_whitelisted(user.id)


def get_chat_link(chat_id: int, custom_link: str = "") -> str:
    """Получение ссылки на чат/канал"""
    if custom_link:
        return custom_link

    if chat_id != 0:
        chat_id_str = str(chat_id)
        if chat_id_str.startswith("-100"):
            return f"https://t.me/c/{chat_id_str[4:]}"
        else:
            return f"https://t.me/c/{chat_id_str}"

    return ""


@router.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    """Обработчик команды /start"""
    try:
        user = await db.get_user(message.from_user.id)

        if not user:
            user = await db.create_user(
                message.from_user.id,
                message.from_user.username or "unknown",
                message.from_user.full_name
            )

        await db.log_action(
            message.from_user.id,
            "start",
            f"User started bot"
        )

        # Проверяем, есть ли пользователь в белом списке
        is_whitelisted = user.is_whitelisted or db.is_user_whitelisted(user.id)

        # Формируем приветствие в зависимости от статуса
        if is_whitelisted:
            welcome_text = (
                "🎹 **Добро пожаловать в PianoTechniciansClub!**\n\n"
                "🌟 **Вам предоставлен специальный доступ!**\n\n"
                "Это закрытый клуб для фортепианных мастеров экстракласса.\n"
                "Здесь вы найдете:\n"
                "• Профессиональное сообщество\n"
                "• Эксклюзивные обучающие материалы\n"
                "• Калькуляторы и инструменты\n"
                "• Базу контактов мастеров\n\n"
                "✅ Все разделы клуба уже доступны для вас!"
            )
        else:
            welcome_text = (
                "🎹 **Добро пожаловать в PianoTechniciansClub!**\n\n"
                "Это закрытый клуб для фортепианных мастеров экстракласса.\n"
                "Здесь вы найдете:\n"
                "• Профессиональное сообщество\n"
                "• Эксклюзивные обучающие материалы\n"
                "• Калькуляторы и инструменты\n"
                "• Базу контактов мастеров\n\n"
                "Для доступа к полному функционалу необходимо оформить подписку."
            )

        await state.set_state(BaseStates.main)

        # Получаем клавиатуру с правильными параметрами
        keyboard = KeyboardFactory.get_main_keyboard(
            user_is_admin=user.is_admin if user else False,
            is_whitelisted=is_whitelisted
        )

        await message.answer(
            welcome_text,
            parse_mode="Markdown",
            reply_markup=keyboard
        )
    except Exception as e:
        logger.error(f"Error in start command: {e}")
        await message.answer("❌ Произошла ошибка. Попробуйте позже.")


@router.message(Command("help"))
async def cmd_help(message: types.Message):
    """Обработчик команды /help"""
    help_text = (
        "❓ **Помощь по боту**\n\n"
        "📖 **О проекте** - информация о клубе\n"
        "🔑 **Присоединиться** - оформить подписку\n"
        "📢 **Канал** - закрытый канал клуба\n"
        "💬 **Чат** - чат для общения мастеров\n"
        "🧮 **Калькулятор** - расчет басовых струн\n"
        "🔧 **Обслуживание** - поиск мастеров по городам\n"
        "🛠 **Инструменты** - раздел инструментов\n"
        "📚 **Обучение** - видео и литература\n\n"
        "По всем вопросам обращайтесь к администратору."
    )

    await message.answer(help_text, parse_mode="Markdown")


@router.message(F.text == config.BUTTONS["about"])
async def about_project(message: types.Message):
    """О проекте"""
    try:
        await db.log_action(message.from_user.id, "about", "Viewed about page")

        about_text = (
            "🎯 **О проекте Piano Technicians Club**\n\n"
            "Мы создали это пространство для фортепианных мастеров, "
            "которые стремятся к совершенству в своей профессии.\n\n"
            "**Наши цели:**\n"
            "• Объединить профессионалов высочайшего уровня\n"
            "• Создать базу знаний и лучших практик\n"
            "• Обеспечить доступ к эксклюзивным материалам\n"
            "• Помочь в развитии и повышении квалификации\n\n"
            "**Кому это нужно:**\n"
            "• Фортепианным мастерам с опытом от 5 лет\n"
            "• Специалистам по реставрации\n"
            "• Настройщикам премиум-класса\n"
            "• Производителям инструментов\n\n"
            "**Преимущества клуба:**\n"
            "✅ Закрытое профессиональное сообщество\n"
            "✅ Эксклюзивные обучающие материалы\n"
            "✅ Специализированные инструменты и калькуляторы\n"
            "✅ База контактов мастеров по городам\n"
            "✅ Возможность обмена опытом\n\n"
            "Присоединяйтесь к сообществу лучших!"
        )

        await message.answer(about_text, parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Error in about: {e}")
        await message.answer("❌ Произошла ошибка.")


@router.message(F.text == config.BUTTONS["channel"])
async def channel_handler(message: types.Message):
    """Обработчик кнопки Канал"""
    try:
        user = await db.get_user(message.from_user.id)

        # Проверяем доступ (подписка или белый список)
        if not check_user_access(user):
            await message.answer(
                "🔒 Доступ к каналу открыт только для подписчиков.\n\n"
                "Оформите подписку, чтобы получить доступ ко всем материалам клуба.",
                reply_markup=KeyboardFactory.get_subscription_keyboard()
            )
            return

        await db.log_action(message.from_user.id, "channel", "Accessed channel")

        # Получаем ссылку
        channel_link = get_chat_link(config.CHANNEL_ID, config.CHANNEL_LINK)

        if not channel_link:
            await message.answer(
                "❌ Ссылка на канал не настроена.\n\n"
                "Пожалуйста, обратитесь к администратору.\n\n"
                "Для настройки добавьте CHANNEL_LINK в файл .env\n"
                "или установите CHANNEL_ID в файле .env"
            )
            return

        await message.answer(
            "📢 **Переход в закрытый канал клуба**\n\n"
            "Нажмите на кнопку ниже, чтобы перейти в канал:",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(
                        text="📢 Перейти в канал",
                        url=channel_link
                    )]
                ]
            )
        )
    except Exception as e:
        logger.error(f"Error in channel handler: {e}")
        await message.answer("❌ Произошла ошибка. Проверьте настройки канала.")


@router.message(F.text == config.BUTTONS["chat"])
async def chat_handler(message: types.Message):
    """Обработчик кнопки Чат"""
    try:
        user = await db.get_user(message.from_user.id)

        # Проверяем доступ (подписка или белый список)
        if not check_user_access(user):
            await message.answer(
                "🔒 Доступ к чату открыт только для подписчиков.\n\n"
                "Оформите подписку, чтобы общаться с коллегами.",
                reply_markup=KeyboardFactory.get_subscription_keyboard()
            )
            return

        await db.log_action(message.from_user.id, "chat", "Accessed chat")

        # Получаем ссылку
        chat_link = get_chat_link(config.CHAT_ID, config.CHAT_LINK)

        if not chat_link:
            await message.answer(
                "❌ Ссылка на чат не настроена.\n\n"
                "Пожалуйста, обратитесь к администратору.\n\n"
                "Для настройки добавьте CHAT_LINK в файл .env\n"
                "или установите CHAT_ID в файле .env"
            )
            return

        await message.answer(
            "💬 **Переход в чат клуба**\n\n"
            "Нажмите на кнопку ниже, чтобы перейти в чат:",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(
                        text="💬 Перейти в чат",
                        url=chat_link
                    )]
                ]
            )
        )
    except Exception as e:
        logger.error(f"Error in chat handler: {e}")
        await message.answer("❌ Произошла ошибка. Проверьте настройки чата.")


@router.message(F.text == config.BUTTONS["tools"])
async def tools_handler(message: types.Message):
    """Обработчик кнопки Инструменты"""
    try:
        user = await db.get_user(message.from_user.id)

        # Проверяем доступ (подписка или белый список)
        if not check_user_access(user):
            await message.answer(
                "🔒 Доступ к разделу инструментов открыт только для подписчиков.\n\n"
                "Оформите подписку, чтобы получить доступ.",
                reply_markup=KeyboardFactory.get_subscription_keyboard()
            )
            return

        await db.log_action(message.from_user.id, "tools", "Accessed tools")

        # Получаем ссылку
        tools_link = get_chat_link(config.TOOLS_CHAT_ID, config.TOOLS_LINK)

        if not tools_link:
            await message.answer(
                "❌ Ссылка на раздел инструментов не настроена.\n\n"
                "Пожалуйста, обратитесь к администратору.\n\n"
                "Для настройки добавьте TOOLS_LINK в файл .env\n"
                "или установите TOOLS_CHAT_ID в файле .env"
            )
            return

        await message.answer(
            "🛠 **Переход в раздел инструментов**\n\n"
            "Нажмите на кнопку ниже, чтобы перейти в раздел:",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(
                        text="🛠 Перейти в раздел инструментов",
                        url=tools_link
                    )]
                ]
            )
        )
    except Exception as e:
        logger.error(f"Error in tools handler: {e}")
        await message.answer("❌ Произошла ошибка. Проверьте настройки.")


@router.message(F.text == config.BUTTONS["calculator"])
async def calculator_menu_handler(message: types.Message, state: FSMContext):
    """Обработчик кнопки Калькулятор - перенаправляет в calculator.py"""
    try:
        user = await db.get_user(message.from_user.id)

        # Проверяем доступ (подписка или белый список)
        if not check_user_access(user):
            await message.answer(
                "🔒 Доступ к калькулятору открыт только для подписчиков.\n\n"
                "Оформите подписку, чтобы использовать профессиональные инструменты.",
                reply_markup=KeyboardFactory.get_subscription_keyboard()
            )
            return

        # Импортируем обработчик из calculator.py и передаем state
        from handlers.calculator import calculator_handler
        await calculator_handler(message, state)

    except Exception as e:
        logger.error(f"Error in calculator menu handler: {e}")
        await message.answer("❌ Произошла ошибка. Попробуйте позже.")


@router.message(F.text == config.BUTTONS["service"])
async def service_menu_handler(message: types.Message, state: FSMContext):
    """Обработчик кнопки Обслуживание - перенаправляет в service.py"""
    try:
        # Импортируем обработчик из service.py и передаем state
        from handlers.service import service_handler
        await service_handler(message, state)

    except Exception as e:
        logger.error(f"Error in service menu handler: {e}")
        await message.answer("❌ Произошла ошибка. Попробуйте позже.")


@router.message(F.text == config.BUTTONS["training"])
async def training_menu_handler(message: types.Message):
    """Обработчик кнопки Обучающая информация - перенаправляет в training.py"""
    try:
        user = await db.get_user(message.from_user.id)

        # Проверяем доступ (подписка или белый список)
        if not check_user_access(user):
            await message.answer(
                "🔒 Доступ к обучающим материалам открыт только для подписчиков.\n\n"
                "Оформите подписку, чтобы получить доступ к эксклюзивным материалам.",
                reply_markup=KeyboardFactory.get_subscription_keyboard()
            )
            return

        # Импортируем обработчик из training.py
        from handlers.training import training_handler
        await training_handler(message)

    except Exception as e:
        logger.error(f"Error in training menu handler: {e}")
        await message.answer("❌ Произошла ошибка. Попробуйте позже.")


@router.message(F.text == config.BUTTONS["admin"])
async def admin_menu_handler(message: types.Message):
    """Обработчик кнопки Админ-панель - перенаправляет в admin.py"""
    try:
        user = await db.get_user(message.from_user.id)

        if not user or not user.is_admin:
            await message.answer("⛔ У вас нет доступа к админ-панели.")
            return

        # Импортируем обработчик из admin.py
        from handlers.admin import admin_panel
        await admin_panel(message)

    except Exception as e:
        logger.error(f"Error in admin menu handler: {e}")
        await message.answer("❌ Произошла ошибка. Попробуйте позже.")


@router.callback_query(F.data == "back_to_main")
async def back_to_main(callback: types.CallbackQuery, state: FSMContext):
    """Возврат в главное меню"""
    await callback.answer()
    await state.clear()

    user = await db.get_user(callback.from_user.id)
    is_whitelisted = user.is_whitelisted if user else False

    keyboard = KeyboardFactory.get_main_keyboard(
        user_is_admin=user.is_admin if user else False,
        is_whitelisted=is_whitelisted
    )

    await callback.message.edit_text(
        "🏠 **Главное меню**\n\n"
        "Выберите раздел:",
        parse_mode="Markdown",
        reply_markup=keyboard
    )