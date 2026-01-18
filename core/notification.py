"""
Система уведомлений через HTTP (замена email)
"""

import logging
import config
import database
import hashlib
from datetime import datetime
import requests
import json

logging.basicConfig(
    filename=config.LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

def send_notification(message):
    """Отправить уведомление в лог (без консоли)"""
    logging.info(f"NOTIFICATION: {message}")
    return True

def generate_device_id(ip, mac):
    """Сгенерировать уникальный ID устройства"""
    return hashlib.md5(f"{ip}_{mac}_{datetime.now().timestamp()}".encode()).hexdigest()[:8]

def send_http_notification(device_id, ip, mac, port):
    """Отправить HTTP уведомление о новом устройстве - БЕЗ ВЫВОДА"""
    
    # Данные для отправки
    data = {
        "event": "new_device",
        "device_id": device_id,
        "ip": ip,
        "mac": mac,
        "port": port,
        "timestamp": datetime.now().isoformat(),
        "web_links": {
            "allow": f"{config.BASE_WEB_URL}/allow/{device_id}",
            "block": f"{config.BASE_WEB_URL}/block/{device_id}",
            "pending": f"{config.BASE_WEB_URL}/pending"
        }
    }
    
    try:
        # Прямая отправка на веб-интерфейс
        response = requests.post(
            f"{config.BASE_WEB_URL}/api/notify",
            json=data,
            timeout=2
        )
        
        if response.status_code == 200:
            logging.info(f"HTTP_NOTIFICATION_SENT: {ip} ({mac}) -> port {port}")
            return True
        else:
            return False
            
    except requests.exceptions.ConnectionError:
        return False
        
    except Exception:
        return False

def send_new_device_notification(ip, mac, port):
    """Главная функция: отправить уведомление о новом устройстве - БЕЗ ВЫВОДА"""
    
    # Генерируем ID устройства
    device_id = generate_device_id(ip, mac)
    
    # Сначала сохраняем в БД
    database.save_pending_device(device_id, ip, mac, port)
    
    # Проверяем нужно ли отправлять уведомления
    if not config.ENABLE_CONSOLE_NOTIFY and not config.ENABLE_EMAIL_NOTIFY:
        return True
    
    # Отправляем HTTP уведомление
    return send_http_notification(device_id, ip, mac, port)

# Тестирование
if __name__ == "__main__":
    print("🧪 ТЕСТ СИСТЕМЫ УВЕДОМЛЕНИЙ (БЕЗ ВЫВОДА)")
    
    # Тест 1: Консольное уведомление
    send_notification("Тестовое уведомление системы")
    
    # Тест 2: HTTP уведомление
    test_ip = "192.168.1.250"
    test_mac = "aa:bb:cc:dd:ee:ff"
    test_port = 9100
    
    success = send_new_device_notification(test_ip, test_mac, test_port)
    
    if success:
        print("✅ ТЕСТ ПРОЙДЕН УСПЕШНО (без вывода в консоль)")
    else:
        print("⚠️  ТЕСТ С ОШИБКАМИ")