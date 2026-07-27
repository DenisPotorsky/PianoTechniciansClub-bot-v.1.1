"""
Обработчики калькулятора струн
"""

import logging
from aiogram import Router, types, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import StateFilter

from config import config
from database import Database
from keyboards import KeyboardFactory
from calculator import StringCalculator, StringParameters


logger = logging.getLogger(__name__)
router = Router()
db = Database(config.DATABASE_PATH)


class CalculatorStates(StatesGroup):
    """Состояния калькулятора"""
    waiting_winding_type = State()
    waiting_core_diameter = State()
    waiting_total_diameter = State()
    waiting_length = State()


def check_user_access(user) -> bool:
    """Проверка доступа пользователя (подписка или белый список)"""
    if not user:
        return False
    return user.is_active_subscriber or user.is_whitelisted or db.is_user_whitelisted(user.id)


@router.message(F.text == config.BUTTONS["calculator"])
async def calculator_handler(message: types.Message, state: FSMContext = None):
    """Обработчик кнопки Калькулятор"""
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

        await db.log_action(message.from_user.id, "calculator", "Accessed calculator")

        # Проверяем, что state не None
        if state is not None:
            await state.set_state(CalculatorStates.waiting_winding_type)

        await message.answer(
            "🧮 **Калькулятор для изготовления басовой струны**\n\n"
            "Выберите тип навивки:",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="🔵 Одиночная навивка",
                            callback_data="winding_single"
                        )
                    ],
                    [
                        InlineKeyboardButton(
                            text="🔴 Двойная навивка",
                            callback_data="winding_double"
                        )
                    ]
                ]
            )
        )
    except Exception as e:
        logger.error(f"Error in calculator handler: {e}")
        await message.answer("❌ Произошла ошибка. Попробуйте позже.")


@router.callback_query(F.data.startswith("winding_"))
async def select_winding_type(callback: CallbackQuery, state: FSMContext = None):
    """Выбор типа навивки"""
    await callback.answer()

    try:
        user = await db.get_user(callback.from_user.id)

        # Проверяем доступ (подписка или белый список)
        if not check_user_access(user):
            await callback.message.edit_text(
                "🔒 Доступ к калькулятору открыт только для подписчиков.\n\n"
                "Оформите подписку, чтобы использовать профессиональные инструменты.",
                reply_markup=KeyboardFactory.get_subscription_keyboard()
            )
            return

        winding_type = 1 if callback.data == "winding_single" else 2

        # Проверяем, что state не None
        if state is not None:
            await state.update_data(winding_type=winding_type)
            await state.set_state(CalculatorStates.waiting_core_diameter)

        await callback.message.edit_text(
            "🔧 **Введите диаметр сердечника** (в мм):\n\n"
            "Пример: 0.8",
            parse_mode="Markdown"
        )
    except Exception as e:
        logger.error(f"Error in select_winding_type: {e}")
        await callback.message.edit_text("❌ Произошла ошибка. Попробуйте позже.")


@router.message(CalculatorStates.waiting_core_diameter)
async def input_core_diameter(message: Message, state: FSMContext):
    """Ввод диаметра сердечника"""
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

        core_diameter = float(message.text.replace(",", "."))
        if core_diameter <= 0:
            raise ValueError("Диаметр должен быть положительным")

        await state.update_data(core_diameter=core_diameter)
        await state.set_state(CalculatorStates.waiting_total_diameter)

        await message.answer(
            "🔧 **Введите общий диаметр струны** (в мм):\n\n"
            "Пример: 1.2",
            parse_mode="Markdown"
        )
    except ValueError:
        await message.answer(
            "❌ Пожалуйста, введите корректное положительное число.\n\n"
            "Пример: 0.8",
            parse_mode="Markdown"
        )
    except Exception as e:
        logger.error(f"Error in input_core_diameter: {e}")
        await message.answer("❌ Произошла ошибка. Попробуйте позже.")


@router.message(CalculatorStates.waiting_total_diameter)
async def input_total_diameter(message: Message, state: FSMContext):
    """Ввод общего диаметра"""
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

        total_diameter = float(message.text.replace(",", "."))
        if total_diameter <= 0:
            raise ValueError("Диаметр должен быть положительным")

        await state.update_data(total_diameter=total_diameter)
        await state.set_state(CalculatorStates.waiting_length)

        await message.answer(
            "📏 **Введите длину струны** (в мм):\n\n"
            "Пример: 1000",
            parse_mode="Markdown"
        )
    except ValueError:
        await message.answer(
            "❌ Пожалуйста, введите корректное положительное число.\n\n"
            "Пример: 1.2",
            parse_mode="Markdown"
        )
    except Exception as e:
        logger.error(f"Error in input_total_diameter: {e}")
        await message.answer("❌ Произошла ошибка. Попробуйте позже.")


@router.message(CalculatorStates.waiting_length)
async def calculate_result(message: Message, state: FSMContext):
    """Расчет результатов"""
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

        length = float(message.text.replace(",", "."))
        if length <= 0:
            raise ValueError("Длина должна быть положительной")

        data = await state.get_data()

        # Проверяем, что все данные есть
        if "winding_type" not in data or "core_diameter" not in data or "total_diameter" not in data:
            await message.answer(
                "❌ Ошибка: данные не найдены.\n"
                "Пожалуйста, начните расчет заново.",
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[
                        [InlineKeyboardButton(
                            text="🔄 Новый расчет",
                            callback_data="new_calculation"
                        )]
                    ]
                )
            )
            return

        # Создаем параметры для расчета
        params = StringParameters(
            core_diameter=data["core_diameter"],
            total_diameter=data["total_diameter"],
            length=length
        )

        # Выполняем расчет
        result = StringCalculator.calculate(data["winding_type"], params)

        await db.log_action(
            message.from_user.id,
            "calculator_result",
            f"Winding: {data['winding_type']}, "
            f"Core: {params.core_diameter}, "
            f"Total: {params.total_diameter}, "
            f"Length: {params.length}"
        )

        # Формируем результат
        result_text = "🧮 **Результат расчета:**\n\n"

        if data["winding_type"] == 1:
            result_text += (
                f"🔵 **Одиночная навивка**\n"
                f"• Диаметр меди: {result.primary_copper_diam} мм\n"
                f"• Длина меди: {result.primary_length} мм\n\n"
            )
        else:
            result_text += (
                f"🔴 **Двойная навивка**\n"
                f"• Диаметр меди (первичный): {result.primary_copper_diam} мм\n"
                f"• Диаметр меди (вторичный): {result.secondary_copper_diam} мм\n"
                f"• Длина меди (первичная): {result.primary_length} мм\n"
                f"• Длина меди (вторичная): {result.secondary_length} мм\n\n"
            )

        result_text += (
            f"📊 **Исходные данные:**\n"
            f"• Диаметр сердечника: {params.core_diameter} мм\n"
            f"• Общий диаметр: {params.total_diameter} мм\n"
            f"• Длина струны: {params.length} мм"
        )

        await state.clear()

        await message.answer(
            result_text,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(
                        text="🔄 Новый расчет",
                        callback_data="new_calculation"
                    )]
                ]
            )
        )

    except ValueError as e:
        await message.answer(
            f"❌ Ошибка: {str(e)}\n\n"
            "Пожалуйста, введите корректное положительное число.",
            parse_mode="Markdown"
        )
    except Exception as e:
        logger.error(f"Error in calculate_result: {e}")
        await message.answer("❌ Произошла ошибка. Попробуйте позже.")


@router.callback_query(F.data == "new_calculation")
async def new_calculation(callback: CallbackQuery, state: FSMContext):
    """Новый расчет"""
    await callback.answer()

    try:
        user = await db.get_user(callback.from_user.id)

        # Проверяем доступ (подписка или белый список)
        if not check_user_access(user):
            await callback.message.edit_text(
                "🔒 Доступ к калькулятору открыт только для подписчиков.\n\n"
                "Оформите подписку, чтобы использовать профессиональные инструменты.",
                reply_markup=KeyboardFactory.get_subscription_keyboard()
            )
            return

        await state.clear()

        # Отправляем новое сообщение с выбором типа навивки
        await callback.message.delete()

        await callback.message.answer(
            "🧮 **Калькулятор для изготовления басовой струны**\n\n"
            "Выберите тип навивки:",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="🔵 Одиночная навивка",
                            callback_data="winding_single"
                        )
                    ],
                    [
                        InlineKeyboardButton(
                            text="🔴 Двойная навивка",
                            callback_data="winding_double"
                        )
                    ]
                ]
            )
        )

        # Устанавливаем состояние
        await state.set_state(CalculatorStates.waiting_winding_type)

    except Exception as e:
        logger.error(f"Error in new_calculation: {e}")
        await callback.message.answer("❌ Произошла ошибка. Попробуйте позже.")