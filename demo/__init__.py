# demo/__init__.py
from .virtual_printer import VirtualPrinter, virtual_printer
from .demo_environment import DemoEnvironment, start_demo
from .demo_launcher import launch_demo, quick_demo
from .demo_mode import DemoSystem as demo_mode
from .test_attack import run_all_tests

# Для simulator импортируем из utils если нужно
try:
    from utils.simulator import run_simulator as simulator
except ImportError:
    # Заглушка если нет simulator
    def simulator(*args, **kwargs):
        print("⚠️  Simulator not available")
        return None

__all__ = [
    'VirtualPrinter',
    'virtual_printer', 
    'DemoEnvironment',
    'start_demo',
    'launch_demo',
    'quick_demo',
    'demo_mode',
    'simulator',
    'run_all_tests'
]