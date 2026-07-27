"""
Обработчики раздела Обслуживание
"""

import logging
from aiogram import Router, types, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery

from config import config
from database import Database
from keyboards import KeyboardFactory


logger = logging.getLogger(__name__)
router = Router()
db = Database(config.DATABASE_PATH)


class ServiceStates(StatesGroup):
    """Состояния для раздела обслуживания"""
    select_city = State()
    view_master = State()


@router.message(F.text == config.BUTTONS["service"])
async def service_handler(message: types.Message, state: FSMContext = None):
    """Обработчик кнопки Обслуживание (доступ без авторизации)"""
    try:
        await db.log_action(message.from_user.id, "service", "Accessed service")

        cities = await db.get_cities()

        if not cities:
            await message.answer(
                "🔧 В базе пока нет городов.\n"
                "Скоро список будет пополнен.",
                reply_markup=KeyboardFactory.get_main_keyboard()
            )
            return

        # Проверяем, что state не None
        if state is not None:
            await state.set_state(ServiceStates.select_city)

        await message.answer(
            "🌍 **Выберите город**\n\n"
            "Выберите город, чтобы увидеть контакты мастеров:",
            parse_mode="Markdown",
            reply_markup=KeyboardFactory.get_cities_keyboard(cities)
        )
    except Exception as e:
        logger.error(f"Error in service handler: {e}")
        await message.answer("❌ Произошла ошибка. Попробуйте позже.")


@router.callback_query(F.data.startswith("city_"))
async def select_city(callback: CallbackQuery, state: FSMContext = None):
    """Выбор города"""
    await callback.answer()

    try:
        city_id = int(callback.data.split("_")[1])
        city = await db.get_city_by_id(city_id)
        masters = await db.get_masters_by_city(city_id)

        await db.log_action(
            callback.from_user.id,
            "select_city",
            f"Selected city: {city.name if city else 'Unknown'}"
        )

        if not masters:
            await callback.message.edit_text(
                f"🏙 **{city.name if city else 'Город'}**\n\n"
                "В этом городе пока нет мастеров.",
                parse_mode="Markdown"
            )
            return

        # Проверяем, что state не None
        if state is not None:
            await state.update_data(city_id=city_id)

        masters_text = f"🏙 **Мастера в городе {city.name if city else ''}**\n\n"
        for i, master in enumerate(masters, 1):
            masters_text += (
                f"{i}. **{master.name}**\n"
                f"   📞 {master.phone}\n"
                f"   📍 {master.address or 'Адрес не указан'}\n"
                f"   ⭐ Рейтинг: {master.rating}/5\n\n"
            )

        await callback.message.edit_text(
            masters_text,
            parse_mode="Markdown"
        )
    except Exception as e:
        logger.error(f"Error in select_city: {e}")
        await callback.message.edit_text("❌ Произошла ошибка.")