"""
Калькулятор для изготовления басовых струн
"""

import math
from typing import Tuple
from dataclasses import dataclass


@dataclass
class StringParameters:
    """Параметры струны"""
    core_diameter: float  # Диаметр сердечника
    total_diameter: float  # Общий диаметр
    length: float  # Длина струны

    # Результаты расчета
    primary_copper_diam: float = 0.0
    secondary_copper_diam: float = 0.0
    primary_length: float = 0.0
    secondary_length: float = 0.0


class StringCalculator:
    """
    Калькулятор для расчета параметров басовых струн
    Принцип единственной ответственности (SRP)
    """

    PI = math.pi

    @staticmethod
    def calculate_single_wound(params: StringParameters) -> StringParameters:
        """
        Расчет для одиночной навивки

        Args:
            params: Параметры струны

        Returns:
            StringParameters: Результаты расчета
        """
        cooper_diam = (params.total_diameter - params.core_diameter) / 2
        cooper_length = (params.core_diameter + cooper_diam * 2) * StringCalculator.PI * params.length

        params.primary_copper_diam = round(cooper_diam, 3)
        params.primary_length = int(cooper_length)

        return params

    @staticmethod
    def calculate_double_wound(params: StringParameters) -> StringParameters:
        """
        Расчет для двойной навивки

        Args:
            params: Параметры струны

        Returns:
            StringParameters: Результаты расчета
        """
        # Диаметр меди для первичной навивки (33.34%)
        cooper_first = ((params.total_diameter - params.core_diameter) * 0.3334) / 2

        # Диаметр меди для вторичной навивки (66.67%)
        cooper_second = ((params.total_diameter - params.core_diameter) * 0.6667) / 2

        # Длина меди для первичной навивки
        primary_length = (params.core_diameter + cooper_first * 2) * StringCalculator.PI * params.length - 50

        # Длина меди для вторичной навивки
        secondary_length = ((params.core_diameter + (cooper_first * 2)) + (
                    cooper_second * 2)) * StringCalculator.PI * params.length

        params.primary_copper_diam = round(cooper_first, 3)
        params.secondary_copper_diam = round(cooper_second, 3)
        params.primary_length = int(primary_length)
        params.secondary_length = int(secondary_length)

        return params

    @staticmethod
    def calculate(winding_type: int, params: StringParameters) -> StringParameters:
        """
        Основной метод расчета

        Args:
            winding_type: Тип навивки (1 - одиночная, 2 - двойная)
            params: Параметры струны

        Returns:
            StringParameters: Результаты расчета
        """
        if winding_type == 1:
            return StringCalculator.calculate_single_wound(params)
        else:
            return StringCalculator.calculate_double_wound(params)