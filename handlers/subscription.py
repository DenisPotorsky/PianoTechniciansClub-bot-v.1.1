"""
Обработчики подписки
"""

import logging
from aiogram import Router, types, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from config import config
from database import Database
from keyboards import KeyboardFactory


logger = logging.getLogger(__name__)
router = Router()
db = Database(config.DATABASE_PATH)


class SubscriptionStates(StatesGroup):
    """Состояния подписки"""
    payment = State()


@router.message(F.text == config.BUTTONS["join"])
@router.message(F.text == config.BUTTONS["pay"])
async def join_club(message: types.Message, state: FSMContext):
    """Обработчик кнопки Присоединиться"""
    try:
        user = await db.get_user(message.from_user.id)

        if user and user.is_active_subscriber:
            await message.answer(
                "✅ У вас уже есть активная подписка!\n\n"
                f"Действует до: {user.subscription_end.strftime('%d.%m.%Y %H:%M')}",
                reply_markup=KeyboardFactory.get_main_keyboard(user.is_admin, user.is_whitelisted)
            )
            return

        await db.log_action(message.from_user.id, "join", "Started subscription process")

        await state.set_state(SubscriptionStates.payment)

        payment_text = (
            "🔑 **Оформление подписки**\n\n"
            f"Стоимость: {config.SUBSCRIPTION_PRICE} ₽\n"
            f"Срок: {config.SUBSCRIPTION_DAYS} дней\n\n"
            "После оплаты вам откроется доступ ко всем разделам клуба:\n"
            "• 📢 Закрытый канал\n"
            "• 💬 Профессиональный чат\n"
            "• 🧮 Калькулятор для изготовления струн\n"
            "• 📚 Обучающие материалы\n"
            "• 🛠 Инструменты\n\n"
            "Для оплаты нажмите кнопку ниже."
        )

        await message.answer(
            payment_text,
            parse_mode="Markdown",
            reply_markup=KeyboardFactory.get_subscription_keyboard()
        )
    except Exception as e:
        logger.error(f"Error in join_club: {e}")
        await message.answer("❌ Произошла ошибка. Попробуйте позже.")


@router.callback_query(F.data == "pay_subscription")
async def process_payment(callback: CallbackQuery, state: FSMContext):
    """Обработка оплаты"""
    await callback.answer()

    try:
        await db.log_action(
            callback.from_user.id,
            "payment",
            "Initiated payment"
        )

        # Здесь должна быть интеграция с платежной системой
        payment_link = "https://example.com/pay"  # Заменить на реальную ссылку

        await callback.message.edit_text(
            "💳 **Оплата подписки**\n\n"
            "Для оплаты перейдите по ссылке:\n"
            f"{payment_link}\n\n"
            "После успешной оплаты доступ будет открыт автоматически.\n"
            "Если доступ не открылся в течение 5 минут, свяжитесь с администратором.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(
                        text="💳 Оплатить",
                        url=payment_link
                    )],
                    [InlineKeyboardButton(
                        text="✅ Проверить оплату",
                        callback_data="check_payment"
                    )]
                ]
            )
        )
    except Exception as e:
        logger.error(f"Error in process_payment: {e}")
        await callback.message.edit_text("❌ Произошла ошибка при оплате.")


@router.callback_query(F.data == "check_payment")
async def check_payment(callback: CallbackQuery):
    """Проверка оплаты"""
    await callback.answer()

    try:
        user = await db.get_user(callback.from_user.id)
        if user and user.is_active_subscriber:
            await callback.message.edit_text(
                "✅ **Подписка активна!**\n\n"
                f"Действует до: {user.subscription_end.strftime('%d.%m.%Y %H:%M')}\n\n"
                "Все разделы клуба теперь доступны.",
                parse_mode="Markdown",
                reply_markup=KeyboardFactory.get_main_keyboard(user.is_admin, user.is_whitelisted)
            )
            return

        # Имитация успешной оплаты (в реальном коде проверка через API)
        await db.update_subscription(callback.from_user.id, config.SUBSCRIPTION_DAYS)

        await db.log_action(
            callback.from_user.id,
            "payment_success",
            "Subscription activated"
        )

        user = await db.get_user(callback.from_user.id)

        await callback.message.edit_text(
            "✅ **Оплата прошла успешно!**\n\n"
            "Добро пожаловать в PianoTechniciansClub!\n"
            f"Подписка активна до: {user.subscription_end.strftime('%d.%m.%Y %H:%M')}\n\n"
            "Теперь вам доступны все разделы клуба.\n"
            "Используйте главное меню для навигации.",
            parse_mode="Markdown",
            reply_markup=KeyboardFactory.get_main_keyboard(user.is_admin, user.is_whitelisted)
        )
    except Exception as e:
        logger.error(f"Error in check_payment: {e}")
        await callback.message.edit_text("❌ Произошла ошибка при проверке оплаты.")