# web/__init__.py
# Минимальный импорт - только то, что точно существует

from .web_interface import (
    app,
    show_pending,
    start_web_interface
)

from .web_functions import (
    show_pending_devices,
    show_allowed_devices,
    show_recent_logs,
    show_statistics,
    approve_device_interactive,
    reject_device_interactive,
    add_to_whitelist_manual,
    remove_from_whitelist_interactive,
    show_menu
)

__all__ = [
    # web interface (Flask)
    'app',
    'show_pending',
    'start_web_interface',
    
    # console functions
    'show_pending_devices',
    'show_allowed_devices',
    'show_recent_logs',
    'show_statistics',
    'approve_device_interactive',
    'reject_device_interactive',
    'add_to_whitelist_manual',
    'remove_from_whitelist_interactive',
    'show_menu'
]