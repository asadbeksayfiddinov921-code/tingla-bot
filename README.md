# Tingla Bot Clone (`@Tinglabot_app`)

**aiogram 3.x** asosida yozilgan ko'p funksiyali Telegram bot — ijtimoiy tarmoqlardan video/audio yuklab olish, Shazam orqali musiqani aniqlash va musiqa qidirish.

## Imkoniyatlar
- **Video yuklash (`yt-dlp`):** Instagram, TikTok, YouTube, Pinterest, Threads, Likee, Snapchat, Twitter/X, Facebook havolalaridan suv belgisisiz video yuklash + bitta tugma bilan MP3 ajratib olish.
- **Shazam (`shazamio`):** Ovozli xabar (`voice`), video xabar (`video_note`), audio yoki videodan musiqani aniqlash va darhol yuklab olish.
- **Musiqa qidirish:** Qo'shiq nomi yoki ijrochi bo'yicha qidiruv + **Inline rejim** (`@bot_username qo'shiq nomi`).
- **3 til (UZ / RU / EN):** `/lang` buyrug'i orqali tilni almashtirish.
- **Middleware arxitekturasi:**
  - `LoggingMiddleware` — barcha so'rovlar va bajarilish vaqtini log qilish
  - `UserContextMiddleware` — foydalanuvchilarni SQLite bazada saqlash va bloklanganlarni cheklash
  - `ThrottlingMiddleware` — spamga qarshi rate-limit
  - `SubscriptionMiddleware` — majburiy obuna tekshiruvi (`REQUIRED_CHANNELS`)
- **Admin panel (`/stats`, `/ban`, `/unban`, `/broadcast`)**.

## Loyiha tuzilmasi
```text
├── main.py
├── requirements.txt
├── .env.example
└── bot/
    ├── config.py
    ├── database/db.py
    ├── locales/texts.py
    ├── keyboards/inline.py
    ├── middlewares/
    │   ├── logging.py
    │   ├── user_context.py
    │   ├── throttling.py
    │   └── subscription.py
    ├── services/
    │   ├── downloader.py
    │   └── shazam_service.py
    └── handlers/
        ├── start.py
        ├── admin.py
        ├── downloader.py
        ├── shazam.py
        └── music_search.py
```

## O'rnatish va ishga tushirish

1. Virtual muhit yarating va kutubxonalarni o'rnating:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. **FFmpeg** o'rnating (MP3 konvertatsiya va ba'zi audio formatlar uchun tavsiya etiladi):
   ```powershell
   winget install Gyan.FFmpeg
   ```
3. `.env.example` faylidan `.env` yarating va `@BotFather` dan olingan tokenni kiriting:
   ```powershell
   Copy-Item .env.example .env
   ```
4. Botni ishga tushiring:
   ```powershell
   python main.py
   ```
