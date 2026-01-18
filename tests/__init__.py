# tests/__init__.py
"""
Тесты и демонстрационные режимы системы
"""

from .test_suite import (
    TestSuite
)

from .demo_mode import (
    DemoSystem
)

__all__ = [
    'TestSuite',
    'DemoSystem'
]

__version__ = "1.0.0"
__description__ = "Тесты и демонстрации системы"