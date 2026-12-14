import aiosqlite
from datetime import datetime

DB_NAME = "taxi_bot.db"


async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        # 1. Foydalanuvchilar jadvali
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE,
                full_name TEXT,
                phone TEXT,
                language TEXT DEFAULT 'uz',
                created_at TEXT
            )
        """)
        # 2. Haydovchilar jadvali
        await db.execute("""
            CREATE TABLE IF NOT EXISTS drivers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE,
                full_name TEXT,
                phone TEXT,
                car_model TEXT,
                car_number TEXT,
                is_active INTEGER DEFAULT 1
            )
        """)
        # 3. Tariflar jadvali
        await db.execute("""
            CREATE TABLE IF NOT EXISTS tariffs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                base_price REAL,
                price_per_km REAL
            )
        """)
        # 4. Buyurtmalar jadvali
        await db.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                driver_id INTEGER,
                tariff_id INTEGER,
                pickup_address TEXT,
                dropoff_address TEXT,
                notes TEXT,
                distance_km REAL DEFAULT 5.0,
                total_price REAL,
                status TEXT DEFAULT 'Kutilmoqda',
                created_at TEXT
            )
        """)

        # Boshlang'ich tariflarni qo'shish (agar bo'sh bo'lsa)
        cursor = await db.execute("SELECT COUNT(*) FROM tariffs")
        count = (await cursor.fetchone())[0]
        if count == 0:
            await db.executemany(
                "INSERT INTO tariffs (name, base_price, price_per_km) VALUES (?, ?, ?)",
                [
                    ("Ekonom", 5000, 1500),
                    ("Komfort", 8000, 2200),
                    ("Biznes", 15000, 3500),
                ]
            )
        await db.commit()


async def add_user(telegram_id: int, full_name: str, phone: str, language: str = "uz"):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            """INSERT OR REPLACE INTO users (telegram_id, full_name, phone, language, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (telegram_id, full_name, phone, language, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        await db.commit()


async def get_user(telegram_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
        return await cursor.fetchone()


async def get_tariffs():
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("SELECT * FROM tariffs")
        return await cursor.fetchall()


async def create_order(user_id: int, tariff_id: int, pickup: str, dropoff: str, notes: str, distance: float, price: float):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            """INSERT INTO orders (user_id, tariff_id, pickup_address, dropoff_address, notes, distance_km, total_price, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_id, tariff_id, pickup, dropoff, notes, distance, price, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        await db.commit()
        return cursor.lastrowid
