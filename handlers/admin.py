"""
Обработчики админ-панели
"""

import logging
from aiogram import Router, types, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import config
from database import Database
from keyboards import KeyboardFactory


logger = logging.getLogger(__name__)
router = Router()
db = Database(config.DATABASE_PATH)


class AdminStates(StatesGroup):
    """Состояния админ-панели"""
    add_city = State()
    delete_city = State()
    add_master = State()
    edit_master_select = State()
    edit_master_city = State()
    edit_master_name = State()
    edit_master_phone = State()
    edit_master_address = State()
    delete_master_select = State()
    add_material = State()
    add_material_url = State()
    delete_material_select = State()


def get_back_to_admin_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для возврата в админку"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(
                text="◀️ Вернуться в админку",
                callback_data="back_to_admin_panel"
            )]
        ]
    )


def get_success_keyboard(back_callback: str = "back_to_admin_panel") -> InlineKeyboardMarkup:
    """Клавиатура после успешного действия"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(
                text="◀️ Вернуться в админку",
                callback_data=back_callback
            )]
        ]
    )


@router.message(F.text == config.BUTTONS["admin"])
async def admin_panel(message: types.Message):
    """Админ-панель"""
    user = await db.get_user(message.from_user.id)

    if not user or not user.is_admin:
        await message.answer("⛔ У вас нет доступа к админ-панели.")
        return

    await db.log_action(message.from_user.id, "admin", "Accessed admin panel")

    await message.answer(
        "⚙️ **Админ-панель**\n\n"
        "Выберите действие:",
        parse_mode="Markdown",
        reply_markup=KeyboardFactory.get_admin_keyboard()
    )


# ============================================================
# УПРАВЛЕНИЕ ГОРОДАМИ
# ============================================================

@router.callback_query(F.data == "admin_add_city")
async def admin_add_city(callback: CallbackQuery, state: FSMContext):
    """Добавление города"""
    await callback.answer()
    await state.set_state(AdminStates.add_city)

    await callback.message.edit_text(
        "➕ **Добавление города**\n\n"
        "Введите название города:",
        parse_mode="Markdown"
    )


@router.message(AdminStates.add_city)
async def process_add_city(message: Message, state: FSMContext):
    """Обработка добавления города"""
    city_name = message.text.strip()

    if len(city_name) < 2:
        await message.answer(
            "❌ Название города должно содержать минимум 2 символа.\n"
            "Попробуйте снова:",
            parse_mode="Markdown"
        )
        return

    try:
        # Проверяем, существует ли уже такой город
        existing_cities = await db.get_cities()
        for city in existing_cities:
            if city.name.lower() == city_name.lower():
                await message.answer(
                    f"❌ Город **{city_name}** уже существует!\n\n"
                    "Попробуйте другое название.",
                    parse_mode="Markdown"
                )
                return

        # Добавляем город
        city = await db.add_city(city_name)
        await db.log_action(
            message.from_user.id,
            "admin_add_city",
            f"Added city: {city_name} (ID: {city.id})"
        )

        await state.clear()

        # Проверяем, что город действительно добавлен
        cities = await db.get_cities()
        city_names = [c.name for c in cities]

        await message.answer(
            f"✅ Город **{city_name}** успешно добавлен!\n\n"
            f"📊 Всего городов в базе: {len(cities)}\n"
            f"📋 Список городов: {', '.join(city_names)}",
            parse_mode="Markdown",
            reply_markup=get_success_keyboard()
        )
    except Exception as e:
        logger.error(f"Error adding city: {e}")
        await message.answer(
            f"❌ Ошибка при добавлении города: {str(e)}",
            parse_mode="Markdown"
        )


@router.callback_query(F.data == "admin_delete_city")
async def admin_delete_city(callback: CallbackQuery):
    """Удаление города - выбор города"""
    await callback.answer()

    cities = await db.get_cities()
    if not cities:
        await callback.message.edit_text(
            "📭 Нет городов для удаления.",
            reply_markup=get_success_keyboard()
        )
        return

    builder = InlineKeyboardBuilder()
    for city in cities:
        builder.button(
            text=f"🗑 {city.name}",
            callback_data=f"delete_city_{city.id}"
        )
    builder.button(
        text="◀️ Назад в админку",
        callback_data="back_to_admin_panel"
    )
    builder.adjust(2)

    await callback.message.edit_text(
        "🗑 **Выберите город для удаления:**",
        parse_mode="Markdown",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data.startswith("delete_city_"))
async def process_delete_city(callback: CallbackQuery):
    """Обработка удаления города"""
    await callback.answer()

    city_id = int(callback.data.split("_")[2])
    city = await db.get_city_by_id(city_id)

    if not city:
        await callback.message.edit_text(
            "❌ Город не найден.",
            reply_markup=get_success_keyboard()
        )
        return

    # Проверяем, есть ли мастера в этом городе
    masters = await db.get_masters_by_city(city_id)
    if masters:
        master_names = "\n".join([f"  - {m.name}" for m in masters])
        await callback.message.edit_text(
            f"❌ Нельзя удалить город **{city.name}**!\n\n"
            f"В этом городе есть мастера:\n{master_names}\n\n"
            "Сначала удалите всех мастеров из этого города.",
            parse_mode="Markdown",
            reply_markup=get_success_keyboard()
        )
        return

    await db.delete_city(city_id)
    await db.log_action(
        callback.from_user.id,
        "admin_delete_city",
        f"Deleted city: {city.name} (ID: {city_id})"
    )

    await callback.message.edit_text(
        f"✅ Город **{city.name}** успешно удален!",
        parse_mode="Markdown",
        reply_markup=get_success_keyboard()
    )


# ============================================================
# УПРАВЛЕНИЕ МАСТЕРАМИ - ДОБАВЛЕНИЕ
# ============================================================

@router.callback_query(F.data == "admin_add_master")
async def admin_add_master(callback: CallbackQuery, state: FSMContext):
    """Добавление мастера - выбор города"""
    await callback.answer()

    cities = await db.get_cities()
    if not cities:
        await callback.message.edit_text(
            "❌ Сначала добавьте город.\n\n"
            "Используйте '➕ Добавить город' в админ-панели.",
            reply_markup=get_success_keyboard()
        )
        return

    builder = InlineKeyboardBuilder()
    for city in cities:
        builder.button(
            text=f"🏙 {city.name}",
            callback_data=f"add_master_city_{city.id}"
        )
    builder.button(
        text="◀️ Назад в админку",
        callback_data="back_to_admin_panel"
    )
    builder.adjust(2)

    await state.set_state(AdminStates.add_master)

    await callback.message.edit_text(
        "➕ **Добавление мастера**\n\n"
        "Выберите город, в котором будет работать мастер:",
        parse_mode="Markdown",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data.startswith("add_master_city_"))
async def select_city_for_master(callback: CallbackQuery, state: FSMContext):
    """Выбор города для мастера"""
    await callback.answer()

    city_id = int(callback.data.split("_")[3])
    city = await db.get_city_by_id(city_id)

    if not city:
        await callback.message.edit_text(
            "❌ Город не найден.",
            reply_markup=get_success_keyboard()
        )
        return

    await state.update_data(city_id=city_id, city_name=city.name)
    await state.set_state(AdminStates.add_master)

    await callback.message.edit_text(
        f"📝 **Введите данные мастера для города {city.name}**\n\n"
        "Введите имя мастера:",
        parse_mode="Markdown"
    )


@router.message(AdminStates.add_master)
async def process_add_master(message: Message, state: FSMContext):
    """Обработка добавления мастера"""
    data = await state.get_data()

    if "name" not in data:
        # Вводим имя
        name = message.text.strip()
        if len(name) < 2:
            await message.answer(
                "❌ Имя должно содержать минимум 2 символа.\n"
                "Попробуйте снова:",
                parse_mode="Markdown"
            )
            return

        await state.update_data(name=name)
        await message.answer(
            "📞 **Введите телефон мастера:**\n\n"
            "Пример: +7 (999) 123-45-67",
            parse_mode="Markdown"
        )
    elif "phone" not in data:
        # Вводим телефон
        phone = message.text.strip()
        if len(phone) < 5:
            await message.answer(
                "❌ Телефон слишком короткий.\n"
                "Попробуйте снова:",
                parse_mode="Markdown"
            )
            return

        await state.update_data(phone=phone)
        await message.answer(
            "📍 **Введите адрес мастера:**\n\n"
            "Можно оставить пустым (введите 'нет' или '-')",
            parse_mode="Markdown"
        )
    else:
        # Вводим адрес и сохраняем
        address = message.text.strip()
        if address.lower() in ["нет", "-", "no", "n"]:
            address = ""

        name = data["name"]
        phone = data["phone"]
        city_id = data["city_id"]
        city_name = data.get("city_name", "")

        try:
            # Добавляем мастера
            master = await db.add_master(city_id, name, phone, address)

            await db.log_action(
                message.from_user.id,
                "admin_add_master",
                f"Added master: {name} (ID: {master.id}) in city: {city_name} (ID: {city_id})"
            )

            await state.clear()

            # Проверяем, что мастер действительно добавлен
            masters = await db.get_masters_by_city(city_id)

            await message.answer(
                f"✅ Мастер **{name}** успешно добавлен!\n\n"
                f"🏙 Город: {city_name}\n"
                f"📞 Телефон: {phone}\n"
                f"📍 Адрес: {address or 'Не указан'}\n\n"
                f"📊 Всего мастеров в городе: {len(masters)}",
                parse_mode="Markdown",
                reply_markup=get_success_keyboard()
            )
        except Exception as e:
            logger.error(f"Error adding master: {e}")
            await message.answer(
                f"❌ Ошибка при добавлении мастера: {str(e)}",
                parse_mode="Markdown"
            )


# ============================================================
# УПРАВЛЕНИЕ МАСТЕРАМИ - РЕДАКТИРОВАНИЕ
# ============================================================

@router.callback_query(F.data == "admin_edit_master")
async def admin_edit_master(callback: CallbackQuery, state: FSMContext):
    """Редактирование мастера - выбор города"""
    await callback.answer()

    cities = await db.get_cities()
    if not cities:
        await callback.message.edit_text(
            "❌ Нет городов с мастерами.",
            reply_markup=get_success_keyboard()
        )
        return

    builder = InlineKeyboardBuilder()
    for city in cities:
        # Проверяем, есть ли мастера в этом городе
        masters = await db.get_masters_by_city(city.id)
        if masters:
            builder.button(
                text=f"🏙 {city.name} ({len(masters)} мастеров)",
                callback_data=f"edit_master_city_{city.id}"
            )

    if not builder.buttons:
        await callback.message.edit_text(
            "📭 Нет мастеров для редактирования.\n"
            "Сначала добавьте мастеров.",
            reply_markup=get_success_keyboard()
        )
        return

    builder.button(
        text="◀️ Назад в админку",
        callback_data="back_to_admin_panel"
    )
    builder.adjust(1)

    await state.set_state(AdminStates.edit_master_city)

    await callback.message.edit_text(
        "✏️ **Редактирование мастера**\n\n"
        "Выберите город, в котором находится мастер:",
        parse_mode="Markdown",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data.startswith("edit_master_city_"))
async def select_master_to_edit(callback: CallbackQuery, state: FSMContext):
    """Выбор мастера для редактирования"""
    await callback.answer()

    city_id = int(callback.data.split("_")[3])
    masters = await db.get_masters_by_city(city_id)

    if not masters:
        await callback.message.edit_text(
            "📭 В этом городе нет мастеров.",
            reply_markup=get_success_keyboard()
        )
        return

    builder = InlineKeyboardBuilder()
    for master in masters:
        builder.button(
            text=f"✏️ {master.name}",
            callback_data=f"edit_master_select_{master.id}"
        )
    builder.button(
        text="◀️ Назад к городам",
        callback_data="admin_edit_master"
    )
    builder.button(
        text="◀️ Назад в админку",
        callback_data="back_to_admin_panel"
    )
    builder.adjust(1)

    await state.update_data(city_id=city_id)
    await state.set_state(AdminStates.edit_master_select)

    await callback.message.edit_text(
        "✏️ **Выберите мастера для редактирования:**",
        parse_mode="Markdown",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data.startswith("edit_master_select_"))
async def edit_master_menu(callback: CallbackQuery, state: FSMContext):
    """Меню редактирования мастера"""
    await callback.answer()

    master_id = int(callback.data.split("_")[3])
    master = await db.get_master(master_id)

    if not master:
        await callback.message.edit_text(
            "❌ Мастер не найден.",
            reply_markup=get_success_keyboard()
        )
        return

    await state.update_data(master_id=master_id)

    # Показываем текущие данные мастера
    master_info = (
        f"✏️ **Редактирование мастера**\n\n"
        f"📌 **Имя:** {master.name}\n"
        f"📞 **Телефон:** {master.phone}\n"
        f"📍 **Адрес:** {master.address or 'Не указан'}\n"
        f"⭐ **Рейтинг:** {master.rating}/5\n\n"
        "Что вы хотите изменить?"
    )

    builder = InlineKeyboardBuilder()
    builder.button(
        text="📝 Изменить имя",
        callback_data=f"edit_field_name_{master_id}"
    )
    builder.button(
        text="📞 Изменить телефон",
        callback_data=f"edit_field_phone_{master_id}"
    )
    builder.button(
        text="📍 Изменить адрес",
        callback_data=f"edit_field_address_{master_id}"
    )
    builder.button(
        text="◀️ Назад к списку мастеров",
        callback_data=f"edit_master_city_{master.city_id}"
    )
    builder.button(
        text="◀️ Назад в админку",
        callback_data="back_to_admin_panel"
    )
    builder.adjust(1)

    await callback.message.edit_text(
        master_info,
        parse_mode="Markdown",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data.startswith("edit_field_"))
async def edit_master_field(callback: CallbackQuery, state: FSMContext):
    """Выбор поля для редактирования"""
    await callback.answer()

    parts = callback.data.split("_")
    field = parts[2]
    master_id = int(parts[3])

    await state.update_data(master_id=master_id, edit_field=field)

    field_names = {
        "name": "имя",
        "phone": "телефон",
        "address": "адрес"
    }

    field_name = field_names.get(field, field)

    if field == "name":
        await state.set_state(AdminStates.edit_master_name)
    elif field == "phone":
        await state.set_state(AdminStates.edit_master_phone)
    elif field == "address":
        await state.set_state(AdminStates.edit_master_address)

    await callback.message.edit_text(
        f"✏️ **Введите новое {field_name}** для мастера:\n\n"
        "Введите новое значение или отправьте 'отмена' для отмены:",
        parse_mode="Markdown"
    )


@router.message(AdminStates.edit_master_name)
async def process_edit_master_name(message: Message, state: FSMContext):
    await process_edit_master_field(message, state, "name")


@router.message(AdminStates.edit_master_phone)
async def process_edit_master_phone(message: Message, state: FSMContext):
    await process_edit_master_field(message, state, "phone")


@router.message(AdminStates.edit_master_address)
async def process_edit_master_address(message: Message, state: FSMContext):
    await process_edit_master_field(message, state, "address")


async def process_edit_master_field(message: Message, state: FSMContext, field: str):
    """Общая функция обработки изменения поля мастера"""
    new_value = message.text.strip()

    if new_value.lower() == "отмена":
        await state.clear()
        await message.answer(
            "❌ Редактирование отменено.",
            reply_markup=get_success_keyboard()
        )
        return

    data = await state.get_data()
    master_id = data.get("master_id")

    if not master_id:
        await message.answer("❌ Ошибка: мастер не найден.")
        await state.clear()
        return

    try:
        await db.update_master(master_id, **{field: new_value})

        await db.log_action(
            message.from_user.id,
            "admin_edit_master",
            f"Updated master {master_id} {field}: {new_value}"
        )

        await state.clear()

        master = await db.get_master(master_id)
        master_info = (
            f"✅ **Поле успешно обновлено!**\n\n"
            f"📌 **Имя:** {master.name}\n"
            f"📞 **Телефон:** {master.phone}\n"
            f"📍 **Адрес:** {master.address or 'Не указан'}\n"
            f"⭐ **Рейтинг:** {master.rating}/5"
        )

        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(
                    text="✏️ Продолжить редактирование",
                    callback_data=f"edit_master_select_{master_id}"
                )],
                [InlineKeyboardButton(
                    text="◀️ Вернуться в админку",
                    callback_data="back_to_admin_panel"
                )]
            ]
        )

        await message.answer(
            master_info,
            parse_mode="Markdown",
            reply_markup=keyboard
        )

    except Exception as e:
        logger.error(f"Error editing master field: {e}")
        await message.answer(
            f"❌ Ошибка при обновлении: {str(e)}",
            parse_mode="Markdown"
        )


# ============================================================
# УПРАВЛЕНИЕ МАСТЕРАМИ - УДАЛЕНИЕ
# ============================================================

@router.callback_query(F.data == "admin_delete_master")
async def admin_delete_master(callback: CallbackQuery, state: FSMContext):
    """Удаление мастера - выбор города"""
    await callback.answer()

    cities = await db.get_cities()
    if not cities:
        await callback.message.edit_text(
            "📭 Нет городов с мастерами.",
            reply_markup=get_success_keyboard()
        )
        return

    builder = InlineKeyboardBuilder()
    for city in cities:
        masters = await db.get_masters_by_city(city.id)
        if masters:
            builder.button(
                text=f"🏙 {city.name} ({len(masters)} мастеров)",
                callback_data=f"delete_master_city_{city.id}"
            )

    if not builder.buttons:
        await callback.message.edit_text(
            "📭 Нет мастеров для удаления.",
            reply_markup=get_success_keyboard()
        )
        return

    builder.button(
        text="◀️ Назад в админку",
        callback_data="back_to_admin_panel"
    )
    builder.adjust(1)

    await state.set_state(AdminStates.delete_master_select)

    await callback.message.edit_text(
        "🗑 **Удаление мастера**\n\n"
        "Выберите город:",
        parse_mode="Markdown",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data.startswith("delete_master_city_"))
async def select_master_to_delete(callback: CallbackQuery):
    """Выбор мастера для удаления"""
    await callback.answer()

    city_id = int(callback.data.split("_")[3])
    masters = await db.get_masters_by_city(city_id)

    if not masters:
        await callback.message.edit_text(
            "📭 В этом городе нет мастеров.",
            reply_markup=get_success_keyboard()
        )
        return

    builder = InlineKeyboardBuilder()
    for master in masters:
        builder.button(
            text=f"🗑 {master.name}",
            callback_data=f"delete_master_{master.id}"
        )
    builder.button(
        text="◀️ Назад к городам",
        callback_data="admin_delete_master"
    )
    builder.button(
        text="◀️ Назад в админку",
        callback_data="back_to_admin_panel"
    )
    builder.adjust(1)

    await callback.message.edit_text(
        "🗑 **Выберите мастера для удаления:**",
        parse_mode="Markdown",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data.startswith("delete_master_"))
async def process_delete_master(callback: CallbackQuery):
    """Обработка удаления мастера"""
    await callback.answer()

    master_id = int(callback.data.split("_")[2])
    master = await db.get_master(master_id)

    if not master:
        await callback.message.edit_text(
            "❌ Мастер не найден.",
            reply_markup=get_success_keyboard()
        )
        return

    city_id = master.city_id

    await db.delete_master(master_id)
    await db.log_action(
        callback.from_user.id,
        "admin_delete_master",
        f"Deleted master: {master.name} (ID: {master_id})"
    )

    masters = await db.get_masters_by_city(city_id)

    await callback.message.edit_text(
        f"✅ Мастер **{master.name}** успешно удален!\n\n"
        f"📊 Осталось мастеров в городе: {len(masters)}",
        parse_mode="Markdown",
        reply_markup=get_success_keyboard()
    )


# ============================================================
# СТАТИСТИКА
# ============================================================

@router.callback_query(F.data == "admin_statistics")
async def admin_statistics(callback: CallbackQuery):
    """Статистика"""
    await callback.answer()

    stats = await db.get_statistics()

    stats_text = (
        "📊 **Статистика клуба**\n\n"
        f"👥 Всего пользователей: {stats.total_users}\n"
        f"✅ Активных подписчиков: {stats.active_subscribers}\n"
        f"🟢 Сейчас онлайн: {stats.online_users}\n"
        f"🏙 Всего городов: {stats.total_cities}\n"
        f"🔧 Всего мастеров: {stats.total_masters}\n\n"
        f"💰 Стоимость подписки: {config.SUBSCRIPTION_PRICE} ₽\n"
        f"📅 Срок подписки: {config.SUBSCRIPTION_DAYS} дней"
    )

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(
                text="🔄 Обновить",
                callback_data="admin_statistics"
            )],
            [InlineKeyboardButton(
                text="◀️ Вернуться в админку",
                callback_data="back_to_admin_panel"
            )]
        ]
    )

    current_text = callback.message.text or ""

    if current_text == stats_text:
        await callback.answer("📊 Статистика уже актуальна")
        return

    await callback.message.edit_text(
        stats_text,
        parse_mode="Markdown",
        reply_markup=keyboard
    )


# ============================================================
# ОНЛАЙН
# ============================================================

@router.callback_query(F.data == "admin_online")
async def admin_online(callback: CallbackQuery):
    """Показать онлайн пользователей"""
    await callback.answer()

    online_text = (
        "👥 **Пользователи онлайн**\n\n"
        "🟢 Сейчас в сети: 0\n\n"
        "Функция в разработке..."
    )

    current_text = callback.message.text or ""

    if current_text == online_text:
        await callback.answer("👥 Данные онлайн уже актуальны")
        return

    await callback.message.edit_text(
        online_text,
        parse_mode="Markdown",
        reply_markup=get_success_keyboard()
    )


# ============================================================
# ВОЗВРАТ В АДМИН-ПАНЕЛЬ
# ============================================================

@router.callback_query(F.data == "back_to_admin_panel")
async def back_to_admin_panel(callback: CallbackQuery, state: FSMContext):
    """Возврат в админ-панель"""
    await callback.answer()
    await state.clear()

    user = await db.get_user(callback.from_user.id)
    if not user or not user.is_admin:
        await callback.message.edit_text("⛔ У вас нет доступа к админ-панели.")
        return

    await callback.message.edit_text(
        "⚙️ **Админ-панель**\n\n"
        "Выберите действие:",
        parse_mode="Markdown",
        reply_markup=KeyboardFactory.get_admin_keyboard()
    )