from typing import Any, Dict, List
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def admin_menu_keyboard(maintenance: bool) -> InlineKeyboardMarkup:
    """Main /admin control panel keyboard."""
    maint_label = "🟢 Texnik ishlar: YONIQ" if maintenance else "⚪ Texnik ishlar: O'CHIQ"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📊 Statistika", callback_data="adm:stats"),
                InlineKeyboardButton(text="👥 Foydalanuvchilar", callback_data="adm:users:0"),
            ],
            [
                InlineKeyboardButton(text="🔎 Foydalanuvchi qidirish", callback_data="adm:search_user"),
                InlineKeyboardButton(text="📢 Xabar yuborish", callback_data="adm:broadcast"),
            ],
            [
                InlineKeyboardButton(text="🔒 Majburiy obuna", callback_data="adm:channels"),
                InlineKeyboardButton(text=maint_label, callback_data="adm:toggle_maint"),
            ],
        ]
    )


def back_to_admin_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="⬅️ Admin menyu", callback_data="adm:menu")]]
    )


def cancel_fsm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="❌ Bekor qilish", callback_data="adm:cancel")]]
    )


def users_list_keyboard(
    users: List[Dict[str, Any]],
    page: int,
    total_users: int,
    page_size: int = 8,
) -> InlineKeyboardMarkup:
    rows: List[List[InlineKeyboardButton]] = []
    for u in users:
        badge = "🚫" if u["is_banned"] else ("👑" if u["is_admin"] else "👤")
        uname = f"@{u['username']}" if u.get("username") else str(u["user_id"])
        label = f"{badge} {u['full_name'][:20]} ({uname})"
        rows.append([InlineKeyboardButton(text=label, callback_data=f"adm:user:{u['user_id']}")])

    nav: List[InlineKeyboardButton] = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data=f"adm:users:{page - 1}"))
    if (page + 1) * page_size < total_users:
        nav.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"adm:users:{page + 1}"))
    if nav:
        rows.append(nav)

    rows.append([InlineKeyboardButton(text="⬅️ Admin menyu", callback_data="adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def user_detail_keyboard(target: Dict[str, Any], is_env_admin: bool) -> InlineKeyboardMarkup:
    uid = target["user_id"]
    ban_btn = InlineKeyboardButton(
        text="✅ Blokdan chiqarish" if target["is_banned"] else "🚫 Bloklash",
        callback_data=f"adm:toggle_ban:{uid}",
    )
    rows: List[List[InlineKeyboardButton]] = [
        [
            ban_btn,
            InlineKeyboardButton(text="💬 Xabar yozish", callback_data=f"adm:dm:{uid}"),
        ]
    ]
    if not is_env_admin:
        admin_btn = InlineKeyboardButton(
            text="❌ Adminlikdan olish" if target["is_admin"] else "👑 Admin qilish",
            callback_data=f"adm:toggle_admin:{uid}",
        )
        rows.append([admin_btn])

    rows.append(
        [
            InlineKeyboardButton(text="👥 Ro'yxatga qaytish", callback_data="adm:users:0"),
            InlineKeyboardButton(text="⬅️ Menyu", callback_data="adm:menu"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def channels_keyboard(channels: List[str]) -> InlineKeyboardMarkup:
    rows: List[List[InlineKeyboardButton]] = []
    for idx, ch in enumerate(channels):
        rows.append(
            [InlineKeyboardButton(text=f"🗑 O'chirish: {ch}", callback_data=f"adm:del_ch:{idx}")]
        )
    rows.append([InlineKeyboardButton(text="➕ Kanal qo'shish", callback_data="adm:add_ch")])
    rows.append([InlineKeyboardButton(text="⬅️ Admin menyu", callback_data="adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
