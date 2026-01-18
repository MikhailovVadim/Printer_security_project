import sqlite3
from datetime import datetime
import config

def init_db():
    conn = sqlite3.connect(config.DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS allowed_devices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ip TEXT UNIQUE,
            mac TEXT,
            first_seen TIMESTAMP,
            last_seen TIMESTAMP
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS connection_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TIMESTAMP,
            ip TEXT,
            mac TEXT,
            port INTEGER,
            action TEXT
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pending_devices (
            id TEXT PRIMARY KEY,
            ip TEXT,
            mac TEXT,
            port INTEGER,
            detected_time TIMESTAMP,
            status TEXT DEFAULT 'pending'
        )
    """)
    
    conn.commit()
    conn.close()
    print(f"[DB] База данных {config.DB_NAME} инициализирована")

def add_allowed_device(ip, mac):
    conn = sqlite3.connect(config.DB_NAME)
    cursor = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    cursor.execute("""
        INSERT OR REPLACE INTO allowed_devices (ip, mac, first_seen, last_seen)
        VALUES (?, ?, COALESCE((SELECT first_seen FROM allowed_devices WHERE ip = ?), ?), ?)
    """, (ip, mac, ip, now, now))
    
    conn.commit()
    conn.close()

def is_allowed(ip, mac):
    """Проверяет, разрешено ли устройство"""
    # Если MAC unknown (loopback) - проверяем ТОЛЬКО по IP
    if mac == "unknown" or mac == "00:00:00:00:00:00":
        # Проверяем в config.ALLOWED_DEVICES по IP
        for allowed_ip, allowed_mac in config.ALLOWED_DEVICES:
            if ip == allowed_ip:
                return True  # Разрешаем по IP!
        return False  # Если IP нет в списке
    
    # Если есть реальный MAC (не loopback) - проверяем и IP, и MAC
    for allowed_ip, allowed_mac in config.ALLOWED_DEVICES:
        if ip == allowed_ip and mac == allowed_mac:
            return True
    
    # Проверяем в БД
    conn = sqlite3.connect(config.DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM allowed_devices WHERE ip = ?", (ip,))
    result = cursor.fetchone()
    conn.close()
    
    return result is not None

def log_connection(ip, mac, port, action):
    conn = sqlite3.connect(config.DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO connection_log (timestamp, ip, mac, port, action)
        VALUES (?, ?, ?, ?, ?)
    """, (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), ip, mac, port, action))
    conn.commit()
    conn.close()

def get_allowed_devices():
    conn = sqlite3.connect(config.DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT ip, mac FROM allowed_devices")
    devices = cursor.fetchall()
    conn.close()
    return devices

def save_pending_device(device_id, ip, mac, port):
    conn = sqlite3.connect(config.DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT OR REPLACE INTO pending_devices (id, ip, mac, port, detected_time)
        VALUES (?, ?, ?, ?, ?)
    """, (device_id, ip, mac, port, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    
    conn.commit()
    conn.close()

def update_pending_device_status(device_id, status):
    conn = sqlite3.connect(config.DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("UPDATE pending_devices SET status = ? WHERE id = ?", (status, device_id))
    
    conn.commit()
    conn.close()

def get_pending_device(device_id):
    conn = sqlite3.connect(config.DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM pending_devices WHERE id = ?", (device_id,))
    device = cursor.fetchone()
    
    conn.close()
    return device

def get_all_pending_devices():
    conn = sqlite3.connect(config.DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM pending_devices WHERE status = 'pending'")
    devices = cursor.fetchall()
    
    conn.close()
    return devices