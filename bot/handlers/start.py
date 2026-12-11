from typing import Any, Dict
from aiogram import Bot, F, Router
from aiogram.filters import BaseFilter, Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

from bot.config import Settings
from bot.database import Database
from bot.keyboards import add_to_group_keyboard, language_keyboard
from bot.locales import t
from bot.middlewares import SubscriptionMiddleware

router = Router(name="start")


class RegistrationStates(StatesGroup):
    waiting_name = State()
    waiting_phone = State()


class NeedsRegistrationFilter(BaseFilter):
    """Match private-chat messages from unregistered non-admin users."""

    async def __call__(
        self,
        message: Message,
        db_user: Dict[str, Any] | None = None,
        is_admin: bool = False,
    ) -> bool:
        if message.chat.type != "private" or is_admin or db_user is None:
            return False
        return not bool(db_user.get("is_registered"))


async def _send_welcome_or_sub(
    message: Message,
    bot: Bot,
    db: Database,
    settings: Settings,
    lang: str,
    user_id: int,
    is_admin: bool,
) -> None:
    """After registration, enforce mandatory subscription or show welcome."""
    sub_checker = SubscriptionMiddleware(db, settings.required_channels)
    channels = await sub_checker.get_channels()
    if channels and not is_admin and not await sub_checker.is_subscribed(bot, user_id):
        await message.answer(
            t(lang, "must_subscribe"),
            reply_markup=sub_checker.build_sub_keyboard(lang, channels),
        )
        return

    me = await bot.get_me()
    bot_username = me.username or "TinglaBot"
    await message.answer(
        t(lang, "welcome", bot_username=bot_username),
        reply_markup=add_to_group_keyboard(lang, bot_username),
    )


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    bot: Bot,
    state: FSMContext,
    db: Database,
    settings: Settings,
    db_user: Dict[str, Any] | None,
    lang: str,
    is_admin: bool = False,
) -> None:
    """Handle /start: register new users first, then check channels & show welcome."""
    await state.clear()
    if (
        message.chat.type == "private"
        and not is_admin
        and db_user is not None
        and not db_user.get("is_registered")
    ):
        await state.set_state(RegistrationStates.waiting_name)
        await message.answer(t(lang, "reg_ask_name"))
        return

    uid = message.from_user.id if message.from_user else 0
    await _send_welcome_or_sub(message, bot, db, settings, lang, uid, is_admin)


@router.message(RegistrationStates.waiting_name)
async def reg_receive_name(message: Message, state: FSMContext, lang: str) -> None:
    """Step 1 of registration: receive full name and ask for phone contact."""
    name = (message.text or "").strip()
    if len(name) < 2:
        await message.answer(t(lang, "reg_ask_name"))
        return

    await state.update_data(reg_name=name[:100])
    await state.set_state(RegistrationStates.waiting_phone)
    phone_kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t(lang, "reg_phone_btn"), request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
    await message.answer(t(lang, "reg_ask_phone"), reply_markup=phone_kb)


@router.message(RegistrationStates.waiting_phone, F.contact)
async def reg_receive_phone(
    message: Message,
    bot: Bot,
    state: FSMContext,
    db: Database,
    settings: Settings,
    lang: str,
    is_admin: bool = False,
) -> None:
    """Step 2 of registration: save phone contact and proceed to channels/welcome."""
    data = await state.get_data()
    full_name = data.get("reg_name") or (
        message.from_user.full_name if message.from_user else "User"
    )
    phone = message.contact.phone_number if message.contact else ""
    uid = message.from_user.id if message.from_user else 0

    await db.complete_registration(uid, full_name, phone)
    await state.clear()
    await message.answer(t(lang, "reg_done"), reply_markup=ReplyKeyboardRemove())
    await _send_welcome_or_sub(message, bot, db, settings, lang, uid, is_admin)


@router.message(RegistrationStates.waiting_phone)
async def reg_invalid_phone(message: Message, lang: str) -> None:
    """Prompt user to use the contact-sharing button."""
    await message.answer(t(lang, "reg_phone_invalid"))


@router.message(NeedsRegistrationFilter())
async def prompt_registration_first(
    message: Message,
    state: FSMContext,
    lang: str,
) -> None:
    """Intercept any private message from an unregistered user and start registration."""
    await state.set_state(RegistrationStates.waiting_name)
    await message.answer(t(lang, "reg_ask_name"))


@router.message(Command("help"))
async def cmd_help(message: Message, bot: Bot, lang: str) -> None:
    """Handle /help command."""
    me = await bot.get_me()
    await message.answer(t(lang, "help", bot_username=me.username or "tinglabot"))


@router.message(Command("lang"))
async def cmd_lang(message: Message, lang: str) -> None:
    """Handle /lang command."""
    await message.answer(t(lang, "choose_lang"), reply_markup=language_keyboard())


@router.callback_query(F.data.startswith("lang:"))
async def cb_change_language(
    callback: CallbackQuery,
    db: Database,
) -> None:
    """Persist user's chosen language."""
    new_lang = callback.data.split(":", 1)[1]
    if new_lang not in {"uz", "ru", "en"}:
        await callback.answer()
        return

    if callback.from_user:
        await db.set_language(callback.from_user.id, new_lang)

    await callback.message.edit_text(t(new_lang, "lang_updated"))
    await callback.answer()


@router.callback_query(F.data == "check_sub")
async def cb_check_subscription(
    callback: CallbackQuery,
    bot: Bot,
    db: Database,
    settings: Settings,
    lang: str,
) -> None:
    """Re-check mandatory channel subscriptions and show welcome on success."""
    if not callback.from_user:
        await callback.answer()
        return

    sub_checker = SubscriptionMiddleware(db, settings.required_channels)
    if await sub_checker.is_subscribed(bot, callback.from_user.id):
        me = await bot.get_me()
        bot_username = me.username or "TinglaBot"
        await callback.message.edit_text(
            t(lang, "welcome", bot_username=bot_username),
            reply_markup=add_to_group_keyboard(lang, bot_username),
        )
        await callback.answer(t(lang, "sub_ok"))
    else:
        await callback.answer(t(lang, "sub_not_found"), show_alert=True)
