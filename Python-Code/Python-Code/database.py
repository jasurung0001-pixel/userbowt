import aiosqlite
import os
from config import DB_PATH, DEFAULT_SETTINGS

async def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            cursor = await db.execute("PRAGMA table_info(account)")
            columns = [col[1] for col in await cursor.fetchall()]
            if 'user_id' not in columns:
                await db.execute('DROP TABLE IF EXISTS account')
                await db.execute('DROP TABLE IF EXISTS groups')
                await db.execute('DROP TABLE IF EXISTS setlist')
                await db.execute('DROP TABLE IF EXISTS spread_history')
                await db.execute('DROP TABLE IF EXISTS settings')
                await db.commit()
        except:
            pass

        await db.execute("""
            CREATE TABLE IF NOT EXISTS allowed_users (
                user_id BIGINT PRIMARY KEY,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS account (
                id INTEGER PRIMARY KEY,
                user_id BIGINT UNIQUE NOT NULL,
                phone TEXT NOT NULL,
                session_string TEXT NOT NULL,
                name TEXT DEFAULT '',
                status TEXT DEFAULT 'active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS groups (
                id INTEGER PRIMARY KEY,
                user_id BIGINT NOT NULL,
                group_id BIGINT,
                title TEXT DEFAULT '',
                link TEXT DEFAULT '',
                status TEXT DEFAULT 'active',
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, group_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS setlist (
                id INTEGER PRIMARY KEY,
                user_id BIGINT UNIQUE NOT NULL,
                type TEXT NOT NULL,
                text_content TEXT DEFAULT '',
                caption TEXT DEFAULT '',
                media_type TEXT DEFAULT '',
                file_id TEXT DEFAULT '',
                forward_link TEXT DEFAULT '',
                forward_channel TEXT DEFAULT '',
                forward_msg_id INTEGER DEFAULT 0,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS spread_history (
                id INTEGER PRIMARY KEY,
                user_id BIGINT NOT NULL,
                message_preview TEXT,
                total_groups INTEGER DEFAULT 0,
                success_count INTEGER DEFAULT 0,
                fail_count INTEGER DEFAULT 0,
                status TEXT DEFAULT 'running',
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                finished_at TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                user_id BIGINT NOT NULL,
                key TEXT NOT NULL,
                value TEXT NOT NULL,
                PRIMARY KEY (user_id, key)
            )
        """)
        await db.commit()

async def get_account(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute('SELECT * FROM account WHERE user_id=? LIMIT 1', (user_id,))
        return await cursor.fetchone()

async def save_account(user_id, phone, session_string, name=""):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('DELETE FROM account WHERE user_id=?', (user_id,))
        await db.execute(
            'INSERT INTO account (user_id, phone, session_string, name) VALUES (?, ?, ?, ?)',
            (user_id, phone, session_string, name)
        )
        await db.commit()

async def delete_account(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('DELETE FROM account WHERE user_id=?', (user_id,))
        await db.commit()

async def add_group(user_id, group_id, title="", link=""):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'INSERT OR IGNORE INTO groups (user_id, group_id, title, link) VALUES (?, ?, ?, ?)',
            (user_id, group_id, title, link)
        )
        await db.commit()

async def get_all_groups(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            'SELECT * FROM groups WHERE user_id=? AND status="active" ORDER BY added_at DESC', (user_id,)
        )
        return await cursor.fetchall()

async def get_group_count(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            'SELECT COUNT(*) FROM groups WHERE user_id=? AND status="active"', (user_id,)
        )
        row = await cursor.fetchone()
        return row[0]

async def delete_group(user_id, group_db_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('DELETE FROM groups WHERE user_id=? AND id=?', (user_id, group_db_id))
        await db.commit()

async def delete_all_groups(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('DELETE FROM groups WHERE user_id=?', (user_id,))
        await db.commit()

async def get_setlist(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute('SELECT * FROM setlist WHERE user_id=?', (user_id,))
        return await cursor.fetchone()

async def save_setlist_forward(user_id, forward_link, forward_channel, forward_msg_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('DELETE FROM setlist WHERE user_id=?', (user_id,))
        await db.execute(
            'INSERT INTO setlist (user_id, type, forward_link, forward_channel, forward_msg_id) VALUES (?, ?, ?, ?, ?)',
            (user_id, 'forward', forward_link, forward_channel, forward_msg_id)
        )
        await db.commit()

async def save_setlist_biasa(user_id, text_content="", caption="", media_type="", file_id=""):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('DELETE FROM setlist WHERE user_id=?', (user_id,))
        await db.execute(
            'INSERT INTO setlist (user_id, type, text_content, caption, media_type, file_id) VALUES (?, ?, ?, ?, ?, ?)',
            (user_id, 'biasa', text_content, caption, media_type, file_id)
        )
        await db.commit()

async def delete_setlist(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('DELETE FROM setlist WHERE user_id=?', (user_id,))
        await db.commit()

async def get_setting(user_id, key):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute('SELECT value FROM settings WHERE user_id=? AND key=?', (user_id, key))
        row = await cursor.fetchone()
        return row[0] if row else DEFAULT_SETTINGS.get(key)

async def set_setting(user_id, key, value):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'INSERT OR REPLACE INTO settings (user_id, key, value) VALUES (?, ?, ?)',
            (user_id, key, str(value))
        )
        await db.commit()

async def get_all_settings(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute('SELECT * FROM settings WHERE user_id=?', (user_id,))
        rows = await cursor.fetchall()
        s = DEFAULT_SETTINGS.copy()
        for row in rows:
            s[row["key"]] = row["value"]
        return s

async def create_spread_history(user_id, message_preview, total_groups):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            'INSERT INTO spread_history (user_id, message_preview, total_groups) VALUES (?, ?, ?)',
            (user_id, message_preview[:100], total_groups)
        )
        await db.commit()
        return cursor.lastrowid

async def update_spread_history(history_id, success_count, fail_count, status):
    from datetime import datetime
    async with aiosqlite.connect(DB_PATH) as db:
        finished = datetime.now().isoformat() if status != 'running' else None
        await db.execute(
            'UPDATE spread_history SET success_count=?, fail_count=?, status=?, finished_at=? WHERE id=?',
            (success_count, fail_count, status, finished, history_id)
        )
        await db.commit()

async def get_spread_history(user_id, limit=10):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            'SELECT * FROM spread_history WHERE user_id=? ORDER BY started_at DESC LIMIT ?',
            (user_id, limit)
        )
        return await cursor.fetchall()

async def get_total_stats(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            SELECT 
                COUNT(*) as total_runs,
                COALESCE(SUM(success_count), 0) as total_success,
                COALESCE(SUM(fail_count), 0) as total_fail
            FROM spread_history WHERE user_id=?
        """, (user_id,))
        return await cursor.fetchone()

async def get_allowed_users():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT user_id FROM allowed_users")
        return [row[0] for row in await cursor.fetchall()]

async def add_allowed_user(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT OR IGNORE INTO allowed_users (user_id) VALUES (?)", (user_id,))
        await db.commit()

async def delete_allowed_user(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM allowed_users WHERE user_id=?", (user_id,))
        await db.commit()
