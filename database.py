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

            # Обучающие материалы (оставляем для совместимости)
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

    async def add_city(self, name: str) -> Optional[City]:
        """
        Добавление города с подтверждением сохранения

        Returns:
            City: Добавленный город или None в случае ошибки
        """
        name = name.strip()
        if not name:
            return None

        async with self.get_connection() as conn:
            try:
                # Проверяем, существует ли уже такой город
                cursor = await conn.execute(
                    "SELECT id FROM cities WHERE LOWER(name) = LOWER(?)",
                    (name,)
                )
                existing = await cursor.fetchone()
                if existing:
                    return None

                # Добавляем город
                cursor = await conn.execute(
                    "INSERT INTO cities (name) VALUES (?) RETURNING id",
                    (name,)
                )
                city_id = (await cursor.fetchone())[0]
                await conn.commit()

                # Проверяем, что город действительно добавлен
                cursor = await conn.execute(
                    "SELECT * FROM cities WHERE id = ?",
                    (city_id,)
                )
                row = await cursor.fetchone()
                if row:
                    return City(id=row[0], name=row[1], created_at=row[2])
                return None
            except sqlite3.IntegrityError:
                return None
            except Exception as e:
                print(f"Ошибка при добавлении города: {e}")
                return None

    async def delete_city(self, city_id: int) -> bool:
        """
        Удаление города с подтверждением

        Returns:
            bool: True если удаление успешно, False если город не найден
        """
        async with self.get_connection() as conn:
            # Проверяем, существует ли город
            cursor = await conn.execute(
                "SELECT id FROM cities WHERE id = ?",
                (city_id,)
            )
            if not await cursor.fetchone():
                return False

            # Удаляем город
            await conn.execute("DELETE FROM cities WHERE id = ?", (city_id,))
            await conn.commit()

            # Проверяем, что город удален
            cursor = await conn.execute(
                "SELECT id FROM cities WHERE id = ?",
                (city_id,)
            )
            return not await cursor.fetchone()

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

    async def get_city_by_name(self, name: str) -> Optional[City]:
        """Получение города по названию"""
        async with self.get_connection() as conn:
            cursor = await conn.execute(
                "SELECT * FROM cities WHERE LOWER(name) = LOWER(?)",
                (name.strip(),)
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

    async def add_master(self, city_id: int, name: str, phone: str, address: str) -> Optional[Master]:
        """
        Добавление мастера с подтверждением сохранения

        Returns:
            Master: Добавленный мастер или None в случае ошибки
        """
        name = name.strip()
        phone = phone.strip()
        address = address.strip() if address else ""

        if not name or not phone:
            return None

        async with self.get_connection() as conn:
            try:
                # Проверяем, существует ли город
                cursor = await conn.execute(
                    "SELECT id FROM cities WHERE id = ?",
                    (city_id,)
                )
                if not await cursor.fetchone():
                    return None

                # Добавляем мастера
                cursor = await conn.execute(
                    """INSERT INTO masters (city_id, name, phone, address) 
                       VALUES (?, ?, ?, ?) RETURNING id""",
                    (city_id, name, phone, address)
                )
                master_id = (await cursor.fetchone())[0]
                await conn.commit()

                # Проверяем, что мастер действительно добавлен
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
            except Exception as e:
                print(f"Ошибка при добавлении мастера: {e}")
                return None

    async def update_master(self, master_id: int, **kwargs) -> bool:
        """
        Обновление данных мастера с подтверждением

        Returns:
            bool: True если обновление успешно
        """
        if not kwargs:
            return False

        async with self.get_connection() as conn:
            try:
                # Проверяем, существует ли мастер
                cursor = await conn.execute(
                    "SELECT id FROM masters WHERE id = ?",
                    (master_id,)
                )
                if not await cursor.fetchone():
                    return False

                # Обновляем поля
                fields = []
                values = []
                for key, value in kwargs.items():
                    if value is not None:
                        fields.append(f"{key} = ?")
                        values.append(value.strip() if isinstance(value, str) else value)

                if not fields:
                    return False

                values.append(master_id)

                await conn.execute(
                    f"""UPDATE masters SET {', '.join(fields)}, 
                        updated_at = CURRENT_TIMESTAMP 
                        WHERE id = ?""",
                    tuple(values)
                )
                await conn.commit()

                # Проверяем, что мастер обновлен
                cursor = await conn.execute(
                    "SELECT updated_at FROM masters WHERE id = ?",
                    (master_id,)
                )
                return await cursor.fetchone() is not None
            except Exception as e:
                print(f"Ошибка при обновлении мастера: {e}")
                return False

    async def delete_master(self, master_id: int) -> bool:
        """
        Удаление мастера с подтверждением

        Returns:
            bool: True если удаление успешно
        """
        async with self.get_connection() as conn:
            # Проверяем, существует ли мастер
            cursor = await conn.execute(
                "SELECT id FROM masters WHERE id = ?",
                (master_id,)
            )
            if not await cursor.fetchone():
                return False

            # Удаляем мастера
            await conn.execute("DELETE FROM masters WHERE id = ?", (master_id,))
            await conn.commit()

            # Проверяем, что мастер удален
            cursor = await conn.execute(
                "SELECT id FROM masters WHERE id = ?",
                (master_id,)
            )
            return not await cursor.fetchone()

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

    async def get_masters_count_by_city(self, city_id: int) -> int:
        """Получение количества мастеров в городе"""
        async with self.get_connection() as conn:
            cursor = await conn.execute(
                "SELECT COUNT(*) FROM masters WHERE city_id = ?",
                (city_id,)
            )
            return (await cursor.fetchone())[0] or 0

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

    async def add_training_material(self, title: str, url: str, material_type: str) -> Optional[TrainingMaterial]:
        """Добавление обучающего материала"""
        async with self.get_connection() as conn:
            try:
                cursor = await conn.execute(
                    "INSERT INTO training_materials (title, url, material_type) VALUES (?, ?, ?) RETURNING id",
                    (title.strip(), url.strip(), material_type)
                )
                material_id = (await cursor.fetchone())[0]
                await conn.commit()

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
            except Exception as e:
                print(f"Ошибка при добавлении материала: {e}")
                return None

    async def delete_training_material(self, material_id: int) -> bool:
        """Удаление обучающего материала"""
        async with self.get_connection() as conn:
            cursor = await conn.execute(
                "SELECT id FROM training_materials WHERE id = ?",
                (material_id,)
            )
            if not await cursor.fetchone():
                return False

            await conn.execute("DELETE FROM training_materials WHERE id = ?", (material_id,))
            await conn.commit()

            cursor = await conn.execute(
                "SELECT id FROM training_materials WHERE id = ?",
                (material_id,)
            )
            return not await cursor.fetchone()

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

    # ========== Вспомогательные методы для отладки ==========

    async def get_all_data(self) -> Dict[str, Any]:
        """Получение всех данных из базы для отладки"""
        cities = await self.get_cities()
        masters = []
        for city in cities:
            masters.extend(await self.get_masters_by_city(city.id))

        return {
            "cities": cities,
            "masters": masters,
            "total_cities": len(cities),
            "total_masters": len(masters)
        }

    async def clear_all_data(self) -> bool:
        """Очистка всех данных (для отладки)"""
        async with self.get_connection() as conn:
            try:
                await conn.execute("DELETE FROM masters")
                await conn.execute("DELETE FROM cities")
                await conn.commit()
                return True
            except Exception as e:
                print(f"Ошибка при очистке данных: {e}")
                return False