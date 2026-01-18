# utils/__init__.py - ИСПРАВЛЕННАЯ ВЕРСИЯ
from .simulator import (
    generate_mac,
    generate_ip,
    send_printer_packet,
    send_real_traffic,      # ← ЭТА функция есть в вашем файле
    simulate_traffic,
    run_simulator,
    quick_test
)

# Для обратной совместимости создаем алиас
send_real_http_request = send_real_traffic

__all__ = [
    'generate_mac',
    'generate_ip',
    'send_printer_packet',
    'send_real_traffic',
    'send_real_http_request',  # ← ДОБАВЛЕНО
    'simulate_traffic',
    'run_simulator',
    'quick_test'
]