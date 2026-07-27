"""
Работа с базой данных
"""

import sqlite3
import aiosqlite
from datetime import datetime
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager

from models import User, City, Master, TrainingMaterial, Statistics
from config import config


class Database:
    """Класс для работы с базой данных"""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_tables()
        self._migrate_database()

    def _init_tables(self):
        """Инициализация таблиц"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Пользователи
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY,
                    username TEXT,
                    full_name TEXT,
                    is_subscribed BOOLEAN DEFAULT 0,
                    subscription_end TIMESTAMP,
                    is_admin BOOLEAN DEFAULT 0,
                    is_whitelisted BOOLEAN DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Города
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS cities (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Мастера
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS masters (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    city_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    address TEXT,
                    rating REAL DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (city_id) REFERENCES cities(id) ON DELETE CASCADE
                )
            """)

            # Обучающие материалы
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS training_materials (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    url TEXT NOT NULL,
                    material_type TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Логи
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS action_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    action TEXT NOT NULL,
                    details TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            conn.commit()

    def _migrate_database(self):
        """Миграция базы данных - добавление новых колонок"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Проверяем колонки в таблице users
            cursor.execute("PRAGMA table_info(users)")
            user_columns = [col[1] for col in cursor.fetchall()]

            # Добавляем is_whitelisted если её нет
            if 'is_whitelisted' not in user_columns:
                try:
                    cursor.execute("ALTER TABLE users ADD COLUMN is_whitelisted BOOLEAN DEFAULT 0")
                    conn.commit()
                    print("✅ Добавлена колонка is_whitelisted в таблицу users")
                except sqlite3.OperationalError:
                    pass

            # Проверяем колонки в таблице masters
            cursor.execute("PRAGMA table_info(masters)")
            master_columns = [col[1] for col in cursor.fetchall()]

            # Добавляем rating если её нет
            if 'rating' not in master_columns:
                try:
                    cursor.execute("ALTER TABLE masters ADD COLUMN rating REAL DEFAULT 0")
                    conn.commit()
                    print("✅ Добавлена колонка rating в таблицу masters")
                except sqlite3.OperationalError:
                    pass

    @asynccontextmanager
    async def get_connection(self):
        """Получение соединения с БД"""
        async with aiosqlite.connect(self.db_path) as conn:
            yield conn

    async def log_action(self, user_id: int, action: str, details: str = None):
        """Логирование действия"""
        async with self.get_connection() as conn:
            await conn.execute(
                "INSERT INTO action_logs (user_id, action, details) VALUES (?, ?, ?)",
                (user_id, action, details)
            )
            await conn.commit()

    def is_user_whitelisted(self, user_id: int) -> bool:
        """Проверка, находится ли пользователь в белом списке"""
        return user_id in config.WHITELIST_USERS

    # ========== Методы для работы с пользователями ==========

    async def get_user(self, user_id: int) -> Optional[User]:
        """Получение пользователя по ID"""
        async with self.get_connection() as conn:
            cursor = await conn.execute(
                "SELECT * FROM users WHERE id = ?",
                (user_id,)
            )
            row = await cursor.fetchone()
            if row:
                # Проверяем количество колонок
                if len(row) >= 8:
                    return User(
                        id=row[0],
                        username=row[1] or "unknown",
                        full_name=row[2] or "User",
                        is_subscribed=bool(row[3]),
                        subscription_end=row[4],
                        is_admin=bool(row[5]),
                        is_whitelisted=bool(row[6]) if row[6] is not None else self.is_user_whitelisted(row[0]),
                        created_at=row[7]
                    )
                else:
                    return User(
                        id=row[0],
                        username=row[1] or "unknown",
                        full_name=row[2] or "User",
                        is_subscribed=bool(row[3]),
                        subscription_end=row[4],
                        is_admin=bool(row[5]),
                        is_whitelisted=self.is_user_whitelisted(row[0]),
                        created_at=row[6] if len(row) > 6 else datetime.now()
                    )
            return None

    async def create_user(self, user_id: int, username: str, full_name: str) -> User:
        """Создание пользователя"""
        async with self.get_connection() as conn:
            is_admin = user_id == config.ADMIN_ID
            is_whitelisted = self.is_user_whitelisted(user_id)

            await conn.execute(
                """INSERT OR REPLACE INTO users 
                   (id, username, full_name, is_admin, is_whitelisted) 
                   VALUES (?, ?, ?, ?, ?)""",
                (user_id, username or "unknown", full_name or "User", is_admin, is_whitelisted)
            )
            await conn.commit()
            return await self.get_user(user_id)

    async def update_subscription(self, user_id: int, days: int = 30):
        """Обновление подписки"""
        async with self.get_connection() as conn:
            await conn.execute(
                """UPDATE users 
                   SET is_subscribed = 1, 
                       subscription_end = datetime('now', '+' || ? || ' days')
                   WHERE id = ?""",
                (days, user_id)
            )
            await conn.commit()

    # ========== Методы для работы с городами ==========

    async def get_cities(self) -> List[City]:
        """Получение списка городов"""
        async with self.get_connection() as conn:
            cursor = await conn.execute("SELECT * FROM cities ORDER BY name")
            rows = await cursor.fetchall()
            return [City(id=r[0], name=r[1], created_at=r[2]) for r in rows]

    async def add_city(self, name: str) -> City:
        """Добавление города"""
        async with self.get_connection() as conn:
            cursor = await conn.execute(
                "INSERT INTO cities (name) VALUES (?) RETURNING id",
                (name,)
            )
            city_id = (await cursor.fetchone())[0]
            await conn.commit()
            return City(id=city_id, name=name, created_at=datetime.now())

    async def delete_city(self, city_id: int):
        """Удаление города"""
        async with self.get_connection() as conn:
            await conn.execute("DELETE FROM cities WHERE id = ?", (city_id,))
            await conn.commit()

    async def get_city_by_id(self, city_id: int) -> Optional[City]:
        """Получение города по ID"""
        async with self.get_connection() as conn:
            cursor = await conn.execute(
                "SELECT * FROM cities WHERE id = ?",
                (city_id,)
            )
            row = await cursor.fetchone()
            if row:
                return City(id=row[0], name=row[1], created_at=row[2])
            return None

    # ========== Методы для работы с мастерами ==========

    async def get_masters_by_city(self, city_id: int) -> List[Master]:
        """Получение мастеров по городу"""
        async with self.get_connection() as conn:
            cursor = await conn.execute(
                "SELECT * FROM masters WHERE city_id = ? ORDER BY name",
                (city_id,)
            )
            rows = await cursor.fetchall()
            return [Master(
                id=r[0],
                city_id=r[1],
                name=r[2],
                phone=r[3],
                address=r[4] if len(r) > 4 else "",
                rating=r[5] if len(r) > 5 else 0.0,
                created_at=r[6] if len(r) > 6 else datetime.now(),
                updated_at=r[7] if len(r) > 7 else datetime.now()
            ) for r in rows]

    async def add_master(self, city_id: int, name: str, phone: str, address: str) -> Master:
        """Добавление мастера"""
        async with self.get_connection() as conn:
            cursor = await conn.execute(
                """INSERT INTO masters (city_id, name, phone, address) 
                   VALUES (?, ?, ?, ?) RETURNING id""",
                (city_id, name, phone, address or "")
            )
            master_id = (await cursor.fetchone())[0]
            await conn.commit()
            return await self.get_master(master_id)

    async def update_master(self, master_id: int, **kwargs):
        """Обновление данных мастера"""
        async with self.get_connection() as conn:
            fields = []
            values = []
            for key, value in kwargs.items():
                fields.append(f"{key} = ?")
                values.append(value)
            values.append(master_id)

            await conn.execute(
                f"""UPDATE masters SET {', '.join(fields)}, 
                    updated_at = CURRENT_TIMESTAMP 
                    WHERE id = ?""",
                tuple(values)
            )
            await conn.commit()

    async def delete_master(self, master_id: int):
        """Удаление мастера"""
        async with self.get_connection() as conn:
            await conn.execute("DELETE FROM masters WHERE id = ?", (master_id,))
            await conn.commit()

    async def get_master(self, master_id: int) -> Optional[Master]:
        """Получение мастера по ID"""
        async with self.get_connection() as conn:
            cursor = await conn.execute(
                "SELECT * FROM masters WHERE id = ?",
                (master_id,)
            )
            row = await cursor.fetchone()
            if row:
                return Master(
                    id=row[0],
                    city_id=row[1],
                    name=row[2],
                    phone=row[3],
                    address=row[4] if len(row) > 4 else "",
                    rating=row[5] if len(row) > 5 else 0.0,
                    created_at=row[6] if len(row) > 6 else datetime.now(),
                    updated_at=row[7] if len(row) > 7 else datetime.now()
                )
            return None

    # ========== Методы для работы с обучающими материалами ==========

    async def get_training_materials(self, material_type: str = None) -> List[TrainingMaterial]:
        """Получение обучающих материалов"""
        async with self.get_connection() as conn:
            if material_type:
                cursor = await conn.execute(
                    "SELECT * FROM training_materials WHERE material_type = ? ORDER BY created_at DESC",
                    (material_type,)
                )
            else:
                cursor = await conn.execute(
                    "SELECT * FROM training_materials ORDER BY created_at DESC"
                )
            rows = await cursor.fetchall()
            return [TrainingMaterial(
                id=r[0],
                title=r[1],
                url=r[2],
                material_type=r[3],
                created_at=r[4]
            ) for r in rows]

    async def add_training_material(self, title: str, url: str, material_type: str) -> TrainingMaterial:
        """Добавление обучающего материала"""
        async with self.get_connection() as conn:
            cursor = await conn.execute(
                "INSERT INTO training_materials (title, url, material_type) VALUES (?, ?, ?) RETURNING id",
                (title, url, material_type)
            )
            material_id = (await cursor.fetchone())[0]
            await conn.commit()
            return await self.get_training_material(material_id)

    async def delete_training_material(self, material_id: int):
        """Удаление обучающего материала"""
        async with self.get_connection() as conn:
            await conn.execute("DELETE FROM training_materials WHERE id = ?", (material_id,))
            await conn.commit()

    async def get_training_material(self, material_id: int) -> Optional[TrainingMaterial]:
        """Получение обучающего материала по ID"""
        async with self.get_connection() as conn:
            cursor = await conn.execute(
                "SELECT * FROM training_materials WHERE id = ?",
                (material_id,)
            )
            row = await cursor.fetchone()
            if row:
                return TrainingMaterial(
                    id=row[0],
                    title=row[1],
                    url=row[2],
                    material_type=row[3],
                    created_at=row[4]
                )
            return None

    # ========== Статистика ==========

    async def get_statistics(self, online_users: int = 0) -> Statistics:
        """Получение статистики"""
        async with self.get_connection() as conn:
            cursor = await conn.execute("SELECT COUNT(*) FROM users")
            total_users = (await cursor.fetchone())[0] or 0

            cursor = await conn.execute(
                "SELECT COUNT(*) FROM users WHERE is_subscribed = 1 AND subscription_end > datetime('now')"
            )
            active_subscribers = (await cursor.fetchone())[0] or 0

            cursor = await conn.execute("SELECT COUNT(*) FROM cities")
            total_cities = (await cursor.fetchone())[0] or 0

            cursor = await conn.execute("SELECT COUNT(*) FROM masters")
            total_masters = (await cursor.fetchone())[0] or 0

            return Statistics(
                total_users=total_users,
                active_subscribers=active_subscribers,
                online_users=online_users,
                total_cities=total_cities,
                total_masters=total_masters
            )