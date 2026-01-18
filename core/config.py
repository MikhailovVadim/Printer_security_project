# config.py - ДОБАВЛЕНО LOG_FILE и другие необходимые параметры
import socket
import os

def get_local_ip():
    """Получаем локальный IP адрес"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "192.168.1.15"

# ========== ОСНОВНЫЕ НАСТРОЙКИ ==========
LOCAL_IP = get_local_ip()
CUPS_SERVER = "127.0.0.1"
CUPS_PORT = 631

# ========== СЕТЕВЫЕ НАСТРОЙКИ ==========
INTERFACE = "lo"
TRACKED_PORTS = [631]

# ========== ПУТИ И ФАЙЛЫ ==========
DB_PATH = "printer_security.db"
DB_NAME = "printer_security.db"
LOG_FILE = "security.log"          # ← ДОБАВЛЕНО
LOG_DIR = "logs"                   # ← ДОБАВЛЕНО
BASE_WEB_URL = "http://localhost:5000"  # ← ДОБАВЛЕНО

# ========== ВЕБ-ИНТЕРФЕЙС ==========
WEB_HOST = "0.0.0.0"
WEB_PORT = 5000

# ========== БЕЗОПАСНОСТЬ ==========
AUTO_BLOCK_TIME = 3600

# ========== РЕЖИМЫ ==========
DEMO_MODE = True
ENABLE_CONSOLE_NOTIFY = True
ENABLE_EMAIL_NOTIFY = False

# ========== ВАЖНО: РАЗРЕШЕННЫЕ УСТРОЙСТВА ==========
ALLOWED_DEVICES = [
    ("192.168.1.100", "aa:bb:cc:dd:ee:ff"),
    ("192.168.1.101", "11:22:33:44:55:66"),
    ("192.168.1.102", "22:33:44:55:66:77"),
]