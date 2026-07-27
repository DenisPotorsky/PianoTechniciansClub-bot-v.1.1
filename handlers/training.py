"""
Обработчики обучающей информации
"""

import logging
from aiogram import Router, types, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import config
from database import Database
from keyboards import KeyboardFactory
from models import MaterialType


logger = logging.getLogger(__name__)
router = Router()
db = Database(config.DATABASE_PATH)


@router.message(F.text == config.BUTTONS["training"])
async def training_handler(message: types.Message):
    """Обработчик кнопки Обучающая информация"""
    try:
        user = await db.get_user(message.from_user.id)

        # Проверяем доступ (подписка или белый список)
        has_access = user and (user.is_active_subscriber or user.is_whitelisted or db.is_user_whitelisted(user.id))

        if not has_access:
            await message.answer(
                "🔒 Доступ к обучающим материалам открыт только для подписчиков.\n\n"
                "Оформите подписку, чтобы получить доступ к эксклюзивным материалам.",
                reply_markup=KeyboardFactory.get_subscription_keyboard()
            )
            return

        await db.log_action(message.from_user.id, "training", "Accessed training")

        # Получаем материалы
        materials = await db.get_training_materials()

        if not materials:
            await message.answer(
                "📚 **Обучающая информация**\n\n"
                "Материалы пока не добавлены.\n"
                "Скоро здесь появятся видео и литература.",
                parse_mode="Markdown"
            )
            return

        # Разбиваем на видео и литературу
        videos = [m for m in materials if m.material_type == MaterialType.VIDEO.value]
        literature = [m for m in materials if m.material_type == MaterialType.LITERATURE.value]

        # Создаем клавиатуру с категориями
        builder = InlineKeyboardBuilder()

        if videos:
            builder.button(text="🎬 Видео", callback_data="training_video")
        if literature:
            builder.button(text="📚 Литература", callback_data="training_literature")

        builder.adjust(2)

        await message.answer(
            "📚 **Обучающая информация**\n\n"
            "Выберите категорию материалов:",
            parse_mode="Markdown",
            reply_markup=builder.as_markup()
        )
    except Exception as e:
        logger.error(f"Error in training handler: {e}")
        await message.answer("❌ Произошла ошибка. Попробуйте позже.")


@router.callback_query(F.data.startswith("training_"))
async def show_training_materials(callback: CallbackQuery):
    """Показать обучающие материалы по категории"""
    await callback.answer()

    try:
        material_type = callback.data.split("_")[1]

        if material_type == "video":
            materials = await db.get_training_materials(MaterialType.VIDEO.value)
            title = "🎬 **Видео-материалы**"
        elif material_type == "literature":
            materials = await db.get_training_materials(MaterialType.LITERATURE.value)
            title = "📚 **Литература**"
        else:
            await callback.message.edit_text("Неизвестная категория")
            return

        if not materials:
            await callback.message.edit_text(
                f"{title}\n\n"
                "Материалов в этой категории пока нет.",
                parse_mode="Markdown"
            )
            return

        # Создаем клавиатуру со ссылками на материалы
        builder = InlineKeyboardBuilder()
        for material in materials:
            builder.button(text=f"📄 {material.title}", url=material.url)
        builder.adjust(1)

        await callback.message.edit_text(
            f"{title}\n\n"
            "Нажмите на материал для просмотра:",
            parse_mode="Markdown",
            reply_markup=builder.as_markup()
        )
    except Exception as e:
        logger.error(f"Error in show_training_materials: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")