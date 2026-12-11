import asyncio
from html import escape
from typing import Any, Dict
from aiogram import Bot, F, Router
from aiogram.filters import BaseFilter, Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message, TelegramObject

from bot.config import Settings
from bot.database import Database
from bot.keyboards import (
    admin_menu_keyboard,
    back_to_admin_keyboard,
    cancel_fsm_keyboard,
    channels_keyboard,
    user_detail_keyboard,
    users_list_keyboard,
)


class IsAdminFilter(BaseFilter):
    """Allow access only to env ADMIN_IDS or DB-promoted admins."""

    async def __call__(self, event: TelegramObject, is_admin: bool = False) -> bool:
        return is_admin


class AdminStates(StatesGroup):
    waiting_broadcast = State()
    waiting_user_search = State()
    waiting_dm_text = State()
    waiting_add_channel = State()


router = Router(name="admin")
router.message.filter(IsAdminFilter())
router.callback_query.filter(IsAdminFilter())

PAGE_SIZE = 8


def _format_stats_text(stats: Dict[str, Any]) -> str:
    breakdown = stats["breakdown"]
    return (
        "📊 <b>Bot Statistikasi</b>\n\n"
        f"👥 Jami foydalanuvchilar: <b>{stats['total_users']}</b>\n"
        f"🔥 So'nggi 24 soatda faol: <b>{stats['active_24h']}</b>\n"
        f"🚫 Bloklanganlar: <b>{stats['banned_users']}</b>\n\n"
        "📌 <b>Faoliyat turlari:</b>\n"
        f"• 📥 Video yuklash: <b>{breakdown.get('download_video', 0)}</b>\n"
        f"• 🎵 Audio ajratish: <b>{breakdown.get('download_audio', 0)}</b>\n"
        f"• 🎧 Shazam: <b>{breakdown.get('shazam', 0)}</b>\n"
        f"• 🔎 Musiqa qidirish: <b>{breakdown.get('search_music', 0)}</b>"
    )


def _format_user_card(user: Dict[str, Any], is_env_admin: bool) -> str:
    uname = f"@{escape(user['username'])}" if user.get("username") else "yo'q"
    phone = escape(user.get("phone") or "kiritilmagan")
    reg_status = "✅ Ha" if user.get("is_registered") else "❌ Yo'q"
    role = "👑 Asosiy Admin" if is_env_admin else ("👑 Admin" if user["is_admin"] else "👤 Foydalanuvchi")
    status = "🚫 Bloklangan" if user["is_banned"] else "✅ Faol"
    return (
        "👤 <b>Foydalanuvchi ma'lumotlari</b>\n\n"
        f"🆔 ID: <code>{user['user_id']}</code>\n"
        f"📛 Ism: <b>{escape(user['full_name'])}</b>\n"
        f"📞 Telefon: <code>{phone}</code>\n"
        f"📝 Ro'yxatdan o'tgan: <b>{reg_status}</b>\n"
        f"🔗 Username: {uname}\n"
        f"🌐 Til: <b>{user['language']}</b>\n"
        f"🎭 Rol: <b>{role}</b>\n"
        f"📌 Holat: <b>{status}</b>\n"
        f"📊 So'rovlar soni: <b>{user['requests_count']}</b>\n"
        f"🕒 So'nggi faollik: <code>{user['last_active']}</code>"
    )


@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext, db: Database) -> None:
    """Open the interactive Admin Panel."""
    await state.clear()
    maint = await db.is_maintenance_mode()
    await message.answer(
        "🛠 <b>Admin Boshqaruv Paneli</b>\n\nKerakli bo'limni tanlang:",
        reply_markup=admin_menu_keyboard(maint),
    )


@router.callback_query(F.data == "adm:menu")
async def cb_admin_menu(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    await state.clear()
    maint = await db.is_maintenance_mode()
    await callback.message.edit_text(
        "🛠 <b>Admin Boshqaruv Paneli</b>\n\nKerakli bo'limni tanlang:",
        reply_markup=admin_menu_keyboard(maint),
    )
    await callback.answer()


@router.callback_query(F.data == "adm:cancel")
async def cb_admin_cancel(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    await state.clear()
    maint = await db.is_maintenance_mode()
    await callback.message.edit_text(
        "❌ Amal bekor qilindi.\n\n🛠 <b>Admin Boshqaruv Paneli</b>",
        reply_markup=admin_menu_keyboard(maint),
    )
    await callback.answer()


# ---------- Statistics ----------
@router.message(Command("stats"))
async def cmd_stats(message: Message, db: Database) -> None:
    stats = await db.get_stats()
    await message.answer(_format_stats_text(stats), reply_markup=back_to_admin_keyboard())


@router.callback_query(F.data == "adm:stats")
async def cb_stats(callback: CallbackQuery, db: Database) -> None:
    stats = await db.get_stats()
    await callback.message.edit_text(
        _format_stats_text(stats),
        reply_markup=back_to_admin_keyboard(),
    )
    await callback.answer()


# ---------- User Management ----------
@router.callback_query(F.data.startswith("adm:users:"))
async def cb_users_list(callback: CallbackQuery, db: Database) -> None:
    page = int(callback.data.split(":")[2])
    total = await db.count_users()
    users = await db.get_users_page(offset=page * PAGE_SIZE, limit=PAGE_SIZE)
    await callback.message.edit_text(
        f"👥 <b>Foydalanuvchilar ro'yxati</b> (Jami: {total})\n"
        "Boshqarish uchun foydalanuvchini tanlang:",
        reply_markup=users_list_keyboard(users, page, total, PAGE_SIZE),
    )
    await callback.answer()


@router.callback_query(F.data == "adm:search_user")
async def cb_search_user_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.waiting_user_search)
    await callback.message.edit_text(
        "🔎 Foydalanuvchining <b>ID</b> sini yoki <b>@username</b> ini yuboring:",
        reply_markup=cancel_fsm_keyboard(),
    )
    await callback.answer()


@router.message(AdminStates.waiting_user_search)
async def fsm_search_user(
    message: Message,
    state: FSMContext,
    db: Database,
    settings: Settings,
) -> None:
    query = (message.text or "").strip()
    target = await db.find_user(query)
    if not target:
        await message.answer(
            "❌ Foydalanuvchi topilmadi. Qayta urinib ko'ring yoki bekor qiling:",
            reply_markup=cancel_fsm_keyboard(),
        )
        return

    await state.clear()
    is_env_admin = target["user_id"] in settings.admin_ids
    await message.answer(
        _format_user_card(target, is_env_admin),
        reply_markup=user_detail_keyboard(target, is_env_admin),
    )


@router.callback_query(F.data.startswith("adm:user:"))
async def cb_user_detail(
    callback: CallbackQuery,
    db: Database,
    settings: Settings,
) -> None:
    uid = int(callback.data.split(":")[2])
    target = await db.get_user(uid)
    if not target:
        await callback.answer("Foydalanuvchi topilmadi.", show_alert=True)
        return

    is_env_admin = uid in settings.admin_ids
    await callback.message.edit_text(
        _format_user_card(target, is_env_admin),
        reply_markup=user_detail_keyboard(target, is_env_admin),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm:toggle_ban:"))
async def cb_toggle_ban(
    callback: CallbackQuery,
    db: Database,
    settings: Settings,
) -> None:
    uid = int(callback.data.split(":")[2])
    if uid in settings.admin_ids or (callback.from_user and uid == callback.from_user.id):
        await callback.answer("⚠️ Asosiy adminni yoki o'zingizni bloklay olmaysiz!", show_alert=True)
        return

    target = await db.get_user(uid)
    if not target:
        await callback.answer("Foydalanuvchi topilmadi.", show_alert=True)
        return

    new_ban = not bool(target["is_banned"])
    await db.set_banned(uid, new_ban)
    target = await db.get_user(uid)
    assert target is not None
    await callback.message.edit_text(
        _format_user_card(target, False),
        reply_markup=user_detail_keyboard(target, False),
    )
    await callback.answer("🚫 Bloklandi" if new_ban else "✅ Blokdan chiqarildi")


@router.callback_query(F.data.startswith("adm:toggle_admin:"))
async def cb_toggle_admin(
    callback: CallbackQuery,
    db: Database,
    settings: Settings,
) -> None:
    uid = int(callback.data.split(":")[2])
    if uid in settings.admin_ids:
        await callback.answer("⚠️ Asosiy admin huquqini o'zgartirib bo'lmaydi.", show_alert=True)
        return

    target = await db.get_user(uid)
    if not target:
        await callback.answer("Foydalanuvchi topilmadi.", show_alert=True)
        return

    new_admin = not bool(target["is_admin"])
    await db.set_admin(uid, new_admin)
    target = await db.get_user(uid)
    assert target is not None
    await callback.message.edit_text(
        _format_user_card(target, False),
        reply_markup=user_detail_keyboard(target, False),
    )
    await callback.answer("👑 Admin qilindi" if new_admin else "❌ Adminlikdan olindi")


@router.callback_query(F.data.startswith("adm:dm:"))
async def cb_dm_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    uid = int(callback.data.split(":")[2])
    await state.set_state(AdminStates.waiting_dm_text)
    await state.update_data(dm_target_id=uid)
    await callback.message.edit_text(
        f"💬 Foydalanuvchiga (<code>{uid}</code>) yubormoqchi bo'lgan xabaringizni yozing:",
        reply_markup=cancel_fsm_keyboard(),
    )
    await callback.answer()


@router.message(AdminStates.waiting_dm_text)
async def fsm_send_dm(message: Message, state: FSMContext, bot: Bot, db: Database) -> None:
    data = await state.get_data()
    uid = data.get("dm_target_id")
    await state.clear()
    try:
        await message.copy_to(chat_id=uid)
        await message.answer(
            f"✅ Xabar <code>{uid}</code> ga yuborildi!",
            reply_markup=back_to_admin_keyboard(),
        )
    except Exception as exc:
        await message.answer(
            f"❌ Yuborib bo'lmadi: <code>{escape(str(exc))}</code>",
            reply_markup=back_to_admin_keyboard(),
        )


# ---------- Broadcast ----------
@router.callback_query(F.data == "adm:broadcast")
async def cb_broadcast_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.waiting_broadcast)
    await callback.message.edit_text(
        "📢 Barcha foydalanuvchilarga yuboriladigan xabarni yuboring\n"
        "(matn, rasm, video yoki forward post bo'lishi mumkin):",
        reply_markup=cancel_fsm_keyboard(),
    )
    await callback.answer()


@router.message(AdminStates.waiting_broadcast)
async def fsm_run_broadcast(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    user_ids = await db.get_all_user_ids()
    status_msg = await message.answer(f"📣 Yuborilmoqda: 0/{len(user_ids)}...")

    sent = 0
    failed = 0
    for uid in user_ids:
        try:
            await message.copy_to(chat_id=uid)
            sent += 1
        except Exception:
            failed += 1
        await asyncio.sleep(0.05)

    await status_msg.edit_text(
        f"✅ Xabar yuborish yakunlandi.\nYuborildi: <b>{sent}</b>\nXatolik: <b>{failed}</b>",
        reply_markup=back_to_admin_keyboard(),
    )


# ---------- Channels & Maintenance ----------
@router.callback_query(F.data == "adm:channels")
async def cb_channels(
    callback: CallbackQuery,
    db: Database,
    settings: Settings,
) -> None:
    channels = await db.get_required_channels(settings.required_channels)
    text = (
        "🔒 <b>Majburiy obuna kanallari</b>\n\n"
        + ("\n".join(f"• {escape(c)}" for c in channels) if channels else "<i>Hozircha kanallar yo'q</i>")
    )
    await callback.message.edit_text(text, reply_markup=channels_keyboard(channels))
    await callback.answer()


@router.callback_query(F.data == "adm:add_ch")
async def cb_add_channel_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.waiting_add_channel)
    await callback.message.edit_text(
        "➕ Kanal username ini yuboring (masalan: <code>@tinglabot_news</code>).\n"
        "⚠️ Bot ushbu kanalda admin bo'lishi kerak!",
        reply_markup=cancel_fsm_keyboard(),
    )
    await callback.answer()


@router.message(AdminStates.waiting_add_channel)
async def fsm_add_channel(
    message: Message,
    state: FSMContext,
    db: Database,
    settings: Settings,
) -> None:
    ch = (message.text or "").strip()
    is_valid = (
        ch.startswith("@")
        or ch.startswith(("https://t.me/", "http://t.me/"))
        or ch.lstrip("-").isdigit()
    )
    if not is_valid:
        await message.answer(
            "❌ Noto'g'ri format. Masalan: <code>@kanalingiz</code> yoki <code>https://t.me/kanalingiz</code>",
            reply_markup=cancel_fsm_keyboard(),
        )
        return

    channels = await db.get_required_channels(settings.required_channels)
    if ch not in channels:
        channels.append(ch)
        await db.set_required_channels(channels)

    await state.clear()
    await message.answer(
        f"✅ Kanal qo'shildi: <b>{escape(ch)}</b>",
        reply_markup=channels_keyboard(channels),
    )


@router.callback_query(F.data.startswith("adm:del_ch:"))
async def cb_del_channel(
    callback: CallbackQuery,
    db: Database,
    settings: Settings,
) -> None:
    idx = int(callback.data.split(":")[2])
    channels = await db.get_required_channels(settings.required_channels)
    if 0 <= idx < len(channels):
        removed = channels.pop(idx)
        await db.set_required_channels(channels)
        await callback.answer(f"🗑 O'chirildi: {removed}")
    else:
        await callback.answer()

    text = (
        "🔒 <b>Majburiy obuna kanallari</b>\n\n"
        + ("\n".join(f"• {escape(c)}" for c in channels) if channels else "<i>Hozircha kanallar yo'q</i>")
    )
    await callback.message.edit_text(text, reply_markup=channels_keyboard(channels))


@router.callback_query(F.data == "adm:toggle_maint")
async def cb_toggle_maintenance(callback: CallbackQuery, db: Database) -> None:
    current = await db.is_maintenance_mode()
    new_val = not current
    await db.set_maintenance_mode(new_val)
    await callback.message.edit_reply_markup(reply_markup=admin_menu_keyboard(new_val))
    await callback.answer(
        "🛠 Texnik ishlar rejimi YOQILDI" if new_val else "✅ Texnik ishlar rejimi O'CHIRILDI",
        show_alert=True,
    )


# ---------- Legacy Slash Commands ----------
@router.message(Command("ban"))
async def cmd_ban(
    message: Message,
    command: CommandObject,
    db: Database,
    settings: Settings,
) -> None:
    if not command.args or not command.args.strip().isdigit():
        await message.answer("Foydalanish: <code>/ban user_id</code>")
        return
    target_id = int(command.args.strip())
    if target_id in settings.admin_ids:
        await message.answer("⚠️ Asosiy adminni bloklab bo'lmaydi.")
        return
    await db.set_banned(target_id, True)
    await message.answer(f"🚫 Foydalanuvchi <code>{target_id}</code> bloklandi.")


@router.message(Command("unban"))
async def cmd_unban(message: Message, command: CommandObject, db: Database) -> None:
    if not command.args or not command.args.strip().isdigit():
        await message.answer("Foydalanish: <code>/unban user_id</code>")
        return
    target_id = int(command.args.strip())
    await db.set_banned(target_id, False)
    await message.answer(f"✅ Foydalanuvchi <code>{target_id}</code> blokdan chiqarildi.")


@router.message(Command("broadcast"))
async def cmd_broadcast(
    message: Message,
    command: CommandObject,
    bot: Bot,
    db: Database,
) -> None:
    if not command.args:
        await message.answer("Foydalanish: <code>/broadcast Xabar matni</code>")
        return

    user_ids = await db.get_all_user_ids()
    status_msg = await message.answer(f"📣 Yuborilmoqda: 0/{len(user_ids)}...")

    sent = 0
    failed = 0
    for uid in user_ids:
        try:
            await bot.send_message(chat_id=uid, text=command.args)
            sent += 1
        except Exception:
            failed += 1
        await asyncio.sleep(0.05)

    await status_msg.edit_text(
        f"✅ Xabar yuborish yakunlandi.\nYuborildi: <b>{sent}</b>\nXatolik: <b>{failed}</b>"
    )
