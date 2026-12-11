from typing import Dict

TEXTS: Dict[str, Dict[str, str]] = {
    "uz": {
        "welcome": (
            "🔥 Assalomu alaykum. @{bot_username} ga Xush kelibsiz. Bot orqali quyidagilarni yuklab olishingiz mumkin:\n\n"
            "• <b>Instagram</b> - post va IGTV + audio bilan;\n"
            "• <b>TikTok</b> - suv belgisisiz video + audio bilan;\n"
            "• <b>YouTube</b> - videolar va shorts + audio bilan;\n"
            "• <b>Snapchat</b> - suv belgisisiz video + audio bilan;\n"
            "• <b>Likee</b> - suv belgisisiz video + audio bilan;\n"
            "• <b>Pinterest</b> - suv belgisisiz video va rasmlar;\n"
            "• <b>Threads</b> - video va rasmlar + audio bilan;\n\n"
            "<b>Shazam funksiya:</b>\n"
            "• Qo‘shiq nomi yoki ijrochi ismi\n"
            "• Qo‘shiq matni\n"
            "• Ovozli xabar\n"
            "• Video\n"
            "• Audio\n"
            "• Video xabar\n\n"
            "🚀 Yuklab olmoqchi bo'lgan videoga havolani yuboring!\n"
            "😎 Bot guruhlarda ham ishlay oladi!"
        ),
        "add_to_group_btn": "Guruhga qo'shish ↩️",
        "choose_lang": "🌐 Tilni tanlang / Выберите язык / Choose language:",
        "lang_updated": "✅ Til o'zbek tiliga o'zgartirildi.",
        "help": (
            "ℹ️ <b>Yordam</b>\n\n"
            "1️⃣ <b>Video yuklash:</b> Istalgan ijtimoiy tarmoq havolasini (link) yuboring — bot videoni suv belgisisiz yuklab beradi.\n"
            "2️⃣ <b>Shazam:</b> Qisqa ovozli xabar, video nota (dumaloq) yoki audio fayl yuboring — bot musiqani topib beradi.\n"
            "3️⃣ <b>Qidiruv:</b> Qo'shiq nomi yoki matnidan parcha yuboring — bot topilgan treklarni chiqaradi.\n\n"
            "💡 Inline rejimda ham ishlaydi: <code>@{bot_username} qo'shiq nomi</code>"
        ),
        "processing": "⏳ Biroz kuting, qayta ishlanmoqda...",
        "downloading": "📥 Yuklab olinmoqda...",
        "recognizing": "🎧 Musiqa aniqlanmoqda (Shazam)...",
        "searching": "🔎 Musiqa qidirilmoqda...",
        "search_results": "🎵 <b>«{query}»</b> bo'yicha topilgan natijalar:\n\nKerakli musiqani tanlang:",
        "no_results": "😔 Afsuski, <b>«{query}»</b> bo'yicha hech narsa topilmadi.",
        "shazam_found": (
            "🎧 <b>Musiqa topildi!</b>\n\n"
            "🎵 <b>Nomi:</b> {title}\n"
            "👤 <b>Ijrochi:</b> {artist}\n"
            "💿 <b>Albom:</b> {album}"
        ),
        "shazam_not_found": "😔 Afsuski, ushbu audiodan musiqani aniqlab bo'lmadi. Iltimos, tiniqroq parcha yuboring.",
        "download_error": "❌ Videoni yuklab olishda xatolik yuz berdi. Havola to'g'riligini yoki profil ochiqligini tekshiring.",
        "file_too_large": "⚠️ Fayl hajmi Telegram limiti ({limit} MB) dan katta.",
        "unsupported_link": "⚠️ Ushbu havola qo'llab-quvvatlanmaydi.",
        "extract_audio_btn": "🎵 Audiosini (MP3) yuklash",
        "download_music_btn": "⬇️ Musiqani yuklab olish",
        "throttled": "⏳ Juda tez so'rov yuboryapsiz. Iltimos, biroz kuting.",
        "banned": "🚫 Siz botdan foydalanishdan cheklangansiz.",
        "must_subscribe": (
            "🔒 Botdan foydalanish uchun quyidagi kanallarga obuna bo'ling va «Tekshirish» tugmasini bosing:"
        ),
        "check_sub_btn": "✅ Tekshirish",
        "sub_not_found": "❌ Hali barcha kanallarga obuna bo'lmadingiz!",
        "sub_ok": "✅ Obuna tasdiqlandi! Endi botdan foydalanishingiz mumkin.",
        "reg_ask_name": "📝 <b>Ro'yxatdan o'tish (1/2)</b>\n\nIltimos, ism va familiyangizni kiriting:",
        "reg_ask_phone": "📱 <b>Ro'yxatdan o'tish (2/2)</b>\n\nTelefon raqamingizni yuborish uchun pastdagi tugmani bosing:",
        "reg_phone_btn": "📱 Telefon raqamni yuborish",
        "reg_phone_invalid": "⚠️ Iltimos, pastdagi <b>«📱 Telefon raqamni yuborish»</b> tugmasi orqali raqamingizni yuboring.",
        "reg_done": "✅ Ro'yxatdan o'tish muvaffaqiyatli yakunlandi!",
        "video_caption": "📥 @{bot_username} orqali yuklab olindi",
    },
    "ru": {
        "welcome": (
            "🔥 Здравствуйте! Добро пожаловать в @{bot_username}. Через бота вы можете скачать:\n\n"
            "• <b>Instagram</b> - посты и IGTV + аудио;\n"
            "• <b>TikTok</b> - видео без водяного знака + аудио;\n"
            "• <b>YouTube</b> - видео и Shorts + аудио;\n"
            "• <b>Snapchat</b> - видео без водяного знака + аудио;\n"
            "• <b>Likee</b> - видео без водяного знака + аудио;\n"
            "• <b>Pinterest</b> - видео и фото без водяного знака;\n"
            "• <b>Threads</b> - видео и фото + аудио;\n\n"
            "<b>Функция Shazam:</b>\n"
            "• Название песни или имя исполнителя\n"
            "• Текст песни\n"
            "• Голосовое сообщение\n"
            "• Видео\n"
            "• Аудио\n"
            "• Видеосообщение\n\n"
            "🚀 Отправьте ссылку на видео, которое хотите скачать!\n"
            "😎 Бот также работает в группах!"
        ),
        "add_to_group_btn": "Добавить в группу ↩️",
        "choose_lang": "🌐 Tilni tanlang / Выберите язык / Choose language:",
        "lang_updated": "✅ Язык изменён на русский.",
        "help": (
            "ℹ️ <b>Помощь</b>\n\n"
            "1️⃣ <b>Скачать видео:</b> Отправьте ссылку из соцсетей — бот скачает видео без водяного знака.\n"
            "2️⃣ <b>Shazam:</b> Отправьте голосовое сообщение, видеокружок или аудиофайл.\n"
            "3️⃣ <b>Поиск:</b> Отправьте название песни или исполнителя.\n\n"
            "💡 Работает и в inline-режиме: <code>@{bot_username} название трека</code>"
        ),
        "processing": "⏳ Подождите, обрабатывается...",
        "downloading": "📥 Скачивание...",
        "recognizing": "🎧 Распознавание музыки (Shazam)...",
        "searching": "🔎 Поиск музыки...",
        "search_results": "🎵 Результаты по запросу <b>«{query}»</b>:\n\nВыберите нужный трек:",
        "no_results": "😔 По запросу <b>«{query}»</b> ничего не найдено.",
        "shazam_found": (
            "🎧 <b>Музыка распознана!</b>\n\n"
            "🎵 <b>Название:</b> {title}\n"
            "👤 <b>Исполнитель:</b> {artist}\n"
            "💿 <b>Альбом:</b> {album}"
        ),
        "shazam_not_found": "😔 Не удалось распознать музыку. Попробуйте отправить более чёткий фрагмент.",
        "download_error": "❌ Ошибка при скачивании. Проверьте ссылку или доступность контента.",
        "file_too_large": "⚠️ Размер файла превышает лимит Telegram ({limit} МБ).",
        "unsupported_link": "⚠️ Эта ссылка не поддерживается.",
        "extract_audio_btn": "🎵 Скачать аудио (MP3)",
        "download_music_btn": "⬇️ Скачать музыку",
        "throttled": "⏳ Слишком много запросов. Подождите немного.",
        "banned": "🚫 Вы заблокированы в этом боте.",
        "must_subscribe": (
            "🔒 Для использования бота подпишитесь на следующие каналы и нажмите «Проверить»:"
        ),
        "check_sub_btn": "✅ Проверить",
        "sub_not_found": "❌ Вы ещё не подписались на все каналы!",
        "sub_ok": "✅ Подписка подтверждена! Можете пользоваться ботом.",
        "reg_ask_name": "📝 <b>Регистрация (1/2)</b>\n\nПожалуйста, введите ваше имя и фамилию:",
        "reg_ask_phone": "📱 <b>Регистрация (2/2)</b>\n\nНажмите кнопку ниже, чтобы отправить номер телефона:",
        "reg_phone_btn": "📱 Отправить номер телефона",
        "reg_phone_invalid": "⚠️ Пожалуйста, отправьте номер через кнопку <b>«📱 Отправить номер телефона»</b> ниже.",
        "reg_done": "✅ Регистрация успешно завершена!",
        "video_caption": "📥 Скачано через @{bot_username}",
    },
    "en": {
        "welcome": (
            "🔥 Hello! Welcome to @{bot_username}. You can download media from:\n\n"
            "• <b>Instagram</b> - posts & IGTV + audio;\n"
            "• <b>TikTok</b> - no-watermark video + audio;\n"
            "• <b>YouTube</b> - videos & Shorts + audio;\n"
            "• <b>Snapchat</b> - no-watermark video + audio;\n"
            "• <b>Likee</b> - no-watermark video + audio;\n"
            "• <b>Pinterest</b> - no-watermark videos & images;\n"
            "• <b>Threads</b> - videos & images + audio;\n\n"
            "<b>Shazam feature:</b>\n"
            "• Song title or artist name\n"
            "• Song lyrics\n"
            "• Voice message\n"
            "• Video\n"
            "• Audio\n"
            "• Video note\n\n"
            "🚀 Send a link to the video you want to download!\n"
            "😎 The bot also works in groups!"
        ),
        "add_to_group_btn": "Add to group ↩️",
        "choose_lang": "🌐 Tilni tanlang / Выберите язык / Choose language:",
        "lang_updated": "✅ Language switched to English.",
        "help": (
            "ℹ️ <b>Help</b>\n\n"
            "1️⃣ <b>Download Video:</b> Send any supported social media link.\n"
            "2️⃣ <b>Shazam:</b> Send a voice note, video note, or audio file.\n"
            "3️⃣ <b>Search:</b> Send a song name or artist.\n\n"
            "💡 Inline mode is also supported: <code>@{bot_username} song name</code>"
        ),
        "processing": "⏳ Please wait, processing...",
        "downloading": "📥 Downloading...",
        "recognizing": "🎧 Recognizing music (Shazam)...",
        "searching": "🔎 Searching music...",
        "search_results": "🎵 Search results for <b>«{query}»</b>:\n\nSelect a track:",
        "no_results": "😔 Nothing found for <b>«{query}»</b>.",
        "shazam_found": (
            "🎧 <b>Track Identified!</b>\n\n"
            "🎵 <b>Title:</b> {title}\n"
            "👤 <b>Artist:</b> {artist}\n"
            "💿 <b>Album:</b> {album}"
        ),
        "shazam_not_found": "😔 Could not identify this audio. Please try a clearer sample.",
        "download_error": "❌ Failed to download media. Check the link or make sure the post is public.",
        "file_too_large": "⚠️ File exceeds Telegram Bot API limit ({limit} MB).",
        "unsupported_link": "⚠️ This link is not supported.",
        "extract_audio_btn": "🎵 Download Audio (MP3)",
        "download_music_btn": "⬇️ Download Track",
        "throttled": "⏳ You are sending requests too fast. Please slow down.",
        "banned": "🚫 You are banned from using this bot.",
        "must_subscribe": (
            "🔒 Please subscribe to the following channels to use the bot, then press «Check»:"
        ),
        "check_sub_btn": "✅ Check",
        "sub_not_found": "❌ You have not subscribed to all channels yet!",
        "sub_ok": "✅ Subscription verified! You can now use the bot.",
        "reg_ask_name": "📝 <b>Registration (1/2)</b>\n\nPlease enter your full name:",
        "reg_ask_phone": "📱 <b>Registration (2/2)</b>\n\nTap the button below to share your phone number:",
        "reg_phone_btn": "📱 Share phone number",
        "reg_phone_invalid": "⚠️ Please use the <b>«📱 Share phone number»</b> button below.",
        "reg_done": "✅ Registration completed!",
        "video_caption": "📥 Downloaded via @{bot_username}",
    },
}


def t(lang: str, key: str, **kwargs: object) -> str:
    """Fetch localized string for `lang` (fallback to `uz`)."""
    locale = TEXTS.get(lang, TEXTS["uz"])
    template = locale.get(key, TEXTS["uz"].get(key, key))
    return template.format(**kwargs) if kwargs else template
