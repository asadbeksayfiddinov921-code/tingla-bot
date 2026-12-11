import json
from pathlib import Path
from typing import Any, Dict, List, Optional
import aiosqlite


class Database:
    """Async SQLite repository for users, admin roles, bot settings, and activity stats."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self._conn: Optional[aiosqlite.Connection] = None

    async def connect(self) -> None:
        """Open connection and initialize database schema."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(self.db_path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT NOT NULL,
                language TEXT NOT NULL DEFAULT 'uz',
                is_banned INTEGER NOT NULL DEFAULT 0,
                is_admin INTEGER NOT NULL DEFAULT 0,
                is_registered INTEGER NOT NULL DEFAULT 0,
                phone TEXT,
                requests_count INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        # Safe migration for existing databases created before is_admin was added
        cursor = await self._conn.execute("PRAGMA table_info(users)")
        columns = {row["name"] for row in await cursor.fetchall()}
        if "is_admin" not in columns:
            await self._conn.execute(
                "ALTER TABLE users ADD COLUMN is_admin INTEGER NOT NULL DEFAULT 0"
            )
        if "is_registered" not in columns:
            await self._conn.execute(
                "ALTER TABLE users ADD COLUMN is_registered INTEGER NOT NULL DEFAULT 0"
            )
        if "phone" not in columns:
            await self._conn.execute("ALTER TABLE users ADD COLUMN phone TEXT")

        await self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS activity_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                action_type TEXT NOT NULL,
                platform TEXT,
                query TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        await self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS bot_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )
        await self._conn.commit()

    async def close(self) -> None:
        """Close the database connection."""
        if self._conn is not None:
            await self._conn.close()
            self._conn = None

    @property
    def conn(self) -> aiosqlite.Connection:
        if self._conn is None:
            raise RuntimeError("Database is not connected.")
        return self._conn

    async def upsert_user(
        self,
        user_id: int,
        username: Optional[str],
        full_name: str,
    ) -> Dict[str, Any]:
        """Insert a new user or update profile info and last_active timestamp."""
        await self.conn.execute(
            """
            INSERT INTO users (user_id, username, full_name)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                full_name = excluded.full_name,
                last_active = CURRENT_TIMESTAMP
            """,
            (user_id, username, full_name),
        )
        await self.conn.commit()
        user = await self.get_user(user_id)
        assert user is not None
        return user

    async def get_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Fetch a single user record by Telegram user_id."""
        cursor = await self.conn.execute(
            "SELECT * FROM users WHERE user_id = ?",
            (user_id,),
        )
        row = await cursor.fetchone()
        return dict(row) if row else None

    async def find_user(self, query: str) -> Optional[Dict[str, Any]]:
        """Find a user by numeric user_id or @username."""
        cleaned = query.strip().lstrip("@")
        if cleaned.isdigit():
            return await self.get_user(int(cleaned))
        cursor = await self.conn.execute(
            "SELECT * FROM users WHERE LOWER(username) = LOWER(?)",
            (cleaned,),
        )
        row = await cursor.fetchone()
        return dict(row) if row else None

    async def get_users_page(self, offset: int = 0, limit: int = 8) -> List[Dict[str, Any]]:
        """Return a paginated list of users ordered by most recently active."""
        cursor = await self.conn.execute(
            "SELECT * FROM users ORDER BY last_active DESC LIMIT ? OFFSET ?",
            (limit, offset),
        )
        return [dict(row) for row in await cursor.fetchall()]

    async def count_users(self, only_banned: bool = False) -> int:
        sql = "SELECT COUNT(*) AS cnt FROM users"
        if only_banned:
            sql += " WHERE is_banned = 1"
        cursor = await self.conn.execute(sql)
        return int((await cursor.fetchone())["cnt"])

    async def set_language(self, user_id: int, language: str) -> None:
        """Update user's preferred interface language."""
        await self.conn.execute(
            "UPDATE users SET language = ? WHERE user_id = ?",
            (language, user_id),
        )
        await self.conn.commit()

    async def set_banned(self, user_id: int, is_banned: bool) -> None:
        """Ban or unban a user."""
        await self.conn.execute(
            "UPDATE users SET is_banned = ? WHERE user_id = ?",
            (1 if is_banned else 0, user_id),
        )
        await self.conn.commit()

    async def set_admin(self, user_id: int, is_admin: bool) -> None:
        """Grant or revoke admin role for a user."""
        await self.conn.execute(
            "UPDATE users SET is_admin = ? WHERE user_id = ?",
            (1 if is_admin else 0, user_id),
        )
        await self.conn.commit()

    async def complete_registration(self, user_id: int, full_name: str, phone: str) -> None:
        """Mark user as registered with their provided name and phone number."""
        await self.conn.execute(
            "UPDATE users SET full_name = ?, phone = ?, is_registered = 1 WHERE user_id = ?",
            (full_name, phone, user_id),
        )
        await self.conn.commit()

    async def get_setting(self, key: str, default: str = "") -> str:
        cursor = await self.conn.execute(
            "SELECT value FROM bot_settings WHERE key = ?",
            (key,),
        )
        row = await cursor.fetchone()
        return str(row["value"]) if row else default

    async def set_setting(self, key: str, value: str) -> None:
        await self.conn.execute(
            """
            INSERT INTO bot_settings (key, value)
            VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            (key, value),
        )
        await self.conn.commit()

    async def is_maintenance_mode(self) -> bool:
        return (await self.get_setting("maintenance_mode", "0")) == "1"

    async def set_maintenance_mode(self, enabled: bool) -> None:
        await self.set_setting("maintenance_mode", "1" if enabled else "0")

    async def get_required_channels(self, fallback: List[str]) -> List[str]:
        raw = await self.get_setting("required_channels", "")
        if not raw:
            return list(fallback)
        try:
            data = json.loads(raw)
            return [str(x) for x in data if str(x).strip()]
        except json.JSONDecodeError:
            return list(fallback)

    async def set_required_channels(self, channels: List[str]) -> None:
        await self.set_setting("required_channels", json.dumps(channels))

    async def log_activity(
        self,
        user_id: int,
        action_type: str,
        platform: Optional[str] = None,
        query: Optional[str] = None,
    ) -> None:
        """Increment user request count and record an activity log."""
        await self.conn.execute(
            "UPDATE users SET requests_count = requests_count + 1 WHERE user_id = ?",
            (user_id,),
        )
        await self.conn.execute(
            """
            INSERT INTO activity_logs (user_id, action_type, platform, query)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, action_type, platform, query[:250] if query else None),
        )
        await self.conn.commit()

    async def get_stats(self) -> Dict[str, Any]:
        """Return aggregate bot statistics for the admin panel."""
        total_users = await self.count_users()
        banned_users = await self.count_users(only_banned=True)

        active_cursor = await self.conn.execute(
            "SELECT COUNT(*) AS active FROM users WHERE last_active >= datetime('now', '-1 day')"
        )
        active_24h = (await active_cursor.fetchone())["active"]

        logs_cursor = await self.conn.execute(
            "SELECT action_type, COUNT(*) AS cnt FROM activity_logs GROUP BY action_type"
        )
        breakdown = {row["action_type"]: row["cnt"] for row in await logs_cursor.fetchall()}

        return {
            "total_users": total_users,
            "banned_users": banned_users,
            "active_24h": active_24h,
            "breakdown": breakdown,
        }

    async def get_all_user_ids(self) -> List[int]:
        """Return all non-banned user IDs for admin broadcasts."""
        cursor = await self.conn.execute(
            "SELECT user_id FROM users WHERE is_banned = 0"
        )
        rows = await cursor.fetchall()
        return [row["user_id"] for row in rows]
