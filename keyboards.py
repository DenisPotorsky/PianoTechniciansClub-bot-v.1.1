"""
Клавиатуры для бота
"""

from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton
)
from aiogram.utils.keyboard import InlineKeyboardBuilder
from typing import List
from models import City, Master, TrainingMaterial

from config import config


class KeyboardFactory:
    """Фабрика клавиатур"""

    @staticmethod
    def get_main_keyboard(user_is_admin: bool = False, is_whitelisted: bool = False) -> ReplyKeyboardMarkup:
        """Главная клавиатура"""
        buttons = [
            [KeyboardButton(text=config.BUTTONS["about"])],
        ]

        # Если пользователь не в белом списке, показываем кнопку "Присоединиться"
        if not is_whitelisted:
            buttons.append([KeyboardButton(text=config.BUTTONS["join"])])

        buttons.extend([
            [KeyboardButton(text=config.BUTTONS["channel"]),
             KeyboardButton(text=config.BUTTONS["chat"])],
            [KeyboardButton(text=config.BUTTONS["calculator"])],
            [KeyboardButton(text=config.BUTTONS["service"])],
            [KeyboardButton(text=config.BUTTONS["tools"])],
            [KeyboardButton(text=config.BUTTONS["training"])]
        ])

        if user_is_admin:
            buttons.append([KeyboardButton(text=config.BUTTONS["admin"])])

        return ReplyKeyboardMarkup(
            keyboard=buttons,
            resize_keyboard=True,
            selective=True
        )

    @staticmethod
    def get_subscription_keyboard() -> InlineKeyboardMarkup:
        """Клавиатура для подписки"""
        builder = InlineKeyboardBuilder()
        builder.button(
            text=config.BUTTONS["pay"],
            callback_data="pay_subscription"
        )
        builder.adjust(1)
        return builder.as_markup()

    @staticmethod
    def get_cities_keyboard(cities: List[City]) -> InlineKeyboardMarkup:
        """Клавиатура с городами"""
        builder = InlineKeyboardBuilder()
        for city in cities:
            builder.button(
                text=city.name,
                callback_data=f"city_{city.id}"
            )
        builder.adjust(2)
        return builder.as_markup()

    @staticmethod
    def get_masters_keyboard(masters: List[Master]) -> InlineKeyboardMarkup:
        """Клавиатура с мастерами"""
        builder = InlineKeyboardBuilder()
        for master in masters:
            builder.button(
                text=f"⭐ {master.name}",
                callback_data=f"master_{master.id}"
            )
        builder.adjust(1)
        return builder.as_markup()

    @staticmethod
    def get_training_keyboard(materials: List[TrainingMaterial]) -> InlineKeyboardMarkup:
        """Клавиатура с обучающими материалами"""
        builder = InlineKeyboardBuilder()
        for material in materials:
            builder.button(
                text=f"📚 {material.title}",
                url=material.url
            )
        builder.adjust(1)
        return builder.as_markup()

    @staticmethod
    def get_admin_keyboard() -> InlineKeyboardMarkup:
        """Админ-клавиатура"""
        builder = InlineKeyboardBuilder()
        builder.button(
            text="➕ Добавить город",
            callback_data="admin_add_city"
        )
        builder.button(
            text="🗑 Удалить город",
            callback_data="admin_delete_city"
        )
        builder.button(
            text="➕ Добавить мастера",
            callback_data="admin_add_master"
        )
        builder.button(
            text="✏️ Редактировать мастера",
            callback_data="admin_edit_master"
        )
        builder.button(
            text="🗑 Удалить мастера",
            callback_data="admin_delete_master"
        )
        builder.button(
            text="📊 Статистика",
            callback_data="admin_statistics"
        )
        builder.button(
            text="👥 Онлайн",
            callback_data="admin_online"
        )
        builder.button(
            text="📚 Добавить материал",
            callback_data="admin_add_material"
        )
        builder.button(
            text="🗑 Удалить материал",
            callback_data="admin_delete_material"
        )
        builder.adjust(2)
        return builder.as_markup()