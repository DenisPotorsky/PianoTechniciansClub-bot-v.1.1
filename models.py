"""
Модели данных
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Any
from enum import Enum


class SubscriptionStatus(Enum):
    """Статус подписки"""
    ACTIVE = "active"
    EXPIRED = "expired"
    NONE = "none"
    WHITELIST = "whitelist"  # Добавляем статус для белого списка


class MaterialType(Enum):
    """Тип обучающего материала"""
    VIDEO = "video"
    LITERATURE = "literature"


@dataclass
class User:
    """Модель пользователя"""
    id: int
    username: str
    full_name: str
    is_subscribed: bool
    subscription_end: Optional[datetime]
    is_admin: bool
    created_at: datetime
    is_whitelisted: bool = False  # Добавляем флаг белого списка

    @property
    def subscription_status(self) -> SubscriptionStatus:
        """Статус подписки"""
        if self.is_whitelisted:
            return SubscriptionStatus.WHITELIST
        if not self.is_subscribed:
            return SubscriptionStatus.NONE
        if self.subscription_end and self.subscription_end > datetime.now():
            return SubscriptionStatus.ACTIVE
        return SubscriptionStatus.EXPIRED

    @property
    def is_active_subscriber(self) -> bool:
        """Активна ли подписка или пользователь в белом списке"""
        return (
            self.subscription_status == SubscriptionStatus.ACTIVE or
            self.subscription_status == SubscriptionStatus.WHITELIST
        )


@dataclass
class City:
    """Модель города"""
    id: int
    name: str
    created_at: datetime


@dataclass
class Master:
    """Модель мастера"""
    id: int
    city_id: int
    name: str
    phone: str
    address: str
    rating: float
    created_at: datetime
    updated_at: datetime

    def to_dict(self) -> dict:
        """Преобразование в словарь"""
        return {
            "id": self.id,
            "name": self.name,
            "phone": self.phone,
            "address": self.address,
            "rating": self.rating
        }


@dataclass
class TrainingMaterial:
    """Модель обучающего материала"""
    id: int
    title: str
    url: str
    material_type: str
    created_at: datetime


@dataclass
class Statistics:
    """Статистика"""
    total_users: int
    active_subscribers: int
    online_users: int
    total_cities: int
    total_masters: int