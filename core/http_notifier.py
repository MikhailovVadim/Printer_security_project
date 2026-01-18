# core/http_notifier.py
"""
HTTP уведомления вместо email
Отправляет запросы на локальный веб-сервер
"""

import requests
import json
import time
import threading
from datetime import datetime
import config
import database

class HTTPNotifier:
    def __init__(self):
        self.web_url = config.BASE_WEB_URL
        self.notification_server = "http://localhost:8888"  # Локальный сервер уведомлений
        self.session = requests.Session()
        
        print(f"[HTTP NOTIFIER] 🌐 HTTP уведомления активированы")
        print(f"[HTTP NOTIFIER] 📡 Веб-интерфейс: {self.web_url}")
        print(f"[HTTP NOTIFIER] 📨 Сервер уведомлений: {self.notification_server}")
    
    def send_new_device_notification(self, device_id, ip, mac, port):
        """Отправить HTTP запрос о новом устройстве"""
        
        print(f"\n[HTTP NOTIFIER] 📨 ОТПРАВКА HTTP УВЕДОМЛЕНИЯ")
        print(f"[HTTP NOTIFIER] 📱 Устройство: {ip} ({mac})")
        print(f"[HTTP NOTIFIER] 🖨️  Порт: {port}")
        print(f"[HTTP NOTIFIER] 🆔 ID: {device_id}")
        
        # Данные для отправки
        data = {
            "event": "new_device",
            "device_id": device_id,
            "ip": ip,
            "mac": mac,
            "port": port,
            "timestamp": datetime.now().isoformat(),
            "web_links": {
                "allow": f"{self.web_url}/allow/{device_id}",
                "block": f"{self.web_url}/block/{device_id}",
                "pending": f"{self.web_url}/pending"
            }
        }
        
        try:
            # Вариант 1: Отправка на веб-интерфейс
            print(f"[HTTP NOTIFIER] 📤 Отправка POST на {self.web_url}/api/notify")
            
            response = self.session.post(
                f"{self.web_url}/api/notify",
                json=data,
                timeout=5
            )
            
            if response.status_code == 200:
                print(f"[HTTP NOTIFIER] ✅ HTTP уведомление отправлено")
                print(f"[HTTP NOTIFIER] 🔗 Ссылка для разрешения: {data['web_links']['allow']}")
                print(f"[HTTP NOTIFIER] 🔗 Ссылка для блокировки: {data['web_links']['block']}")
                
                # Сохраняем в БД
                database.save_pending_device(device_id, ip, mac, port)
                return True
            else:
                print(f"[HTTP NOTIFIER] ⚠️  HTTP ошибка: {response.status_code}")
                return False
                
        except requests.exceptions.ConnectionError:
            print(f"[HTTP NOTIFIER] ⚠️  Веб-сервер не запущен на {self.web_url}")
            print(f"[HTTP NOTIFIER] 💡 Запустите веб-интерфейс отдельно")
            
            # В демо-режиме просто показываем ссылки
            self._show_demo_notification(data)
            return True
            
        except Exception as e:
            print(f"[HTTP NOTIFIER] ❌ Ошибка отправки: {e}")
            return False
    
    def _show_demo_notification(self, data):
        """Показать демо-уведомление в консоли"""
        print("\n" + "=" * 70)
        print("📨 ДЕМО: HTTP УВЕДОМЛЕНИЕ О НОВОМ УСТРОЙСТВЕ")
        print("=" * 70)
        print(f"🔗 IP адрес: {data['ip']}")
        print(f"📟 MAC адрес: {data['mac']}")
        print(f"🖨️  Порт принтера: {data['port']}")
        print(f"🆔 ID устройства: {data['device_id']}")
        print(f"🕒 Время: {data['timestamp']}")
        print()
        print("🎯 ДЕЙСТВИЯ:")
        print(f"   ✅ Разрешить: {data['web_links']['allow']}")
        print(f"   ❌ Заблокировать: {data['web_links']['block']}")
        print(f"   📋 Все ожидающие: {data['web_links']['pending']}")
        print("=" * 70)
        print("💡 Скопируйте ссылку и откройте в браузере")
        print("=" * 70)
    
    def start_notification_server(self):
        """Запустить простой HTTP сервер для получения уведомлений"""
        thread = threading.Thread(target=self._run_notification_server, daemon=True)
        thread.start()
        print("[HTTP NOTIFIER] 🚀 Сервер уведомлений запущен на порту 8888")
    
    def _run_notification_server(self):
        """Запуск простого HTTP сервера"""
        from http.server import HTTPServer, BaseHTTPRequestHandler
        import json
        
        class NotificationHandler(BaseHTTPRequestHandler):
            def do_POST(self):
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                
                try:
                    data = json.loads(post_data.decode('utf-8'))
                    print(f"\n[NOTIFICATION SERVER] 📨 ПОЛУЧЕНО УВЕДОМЛЕНИЕ:")
                    print(f"   Устройство: {data.get('ip')}")
                    print(f"   MAC: {data.get('mac')}")
                    print(f"   Порт: {data.get('port')}")
                    
                    # Отправляем ответ
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    response = json.dumps({"status": "received", "message": "Notification processed"})
                    self.wfile.write(response.encode())
                    
                except Exception as e:
                    print(f"[NOTIFICATION SERVER] ❌ Ошибка: {e}")
                    self.send_response(500)
                    self.end_headers()
            
            def log_message(self, format, *args):
                # Отключаем стандартное логирование
                pass
        
        try:
            server = HTTPServer(('localhost', 8888), NotificationHandler)
            print("[HTTP NOTIFIER] 🌐 Сервер уведомлений готов на http://localhost:8888")
            server.serve_forever()
        except Exception as e:
            print(f"[HTTP NOTIFIER] ❌ Ошибка сервера: {e}")

# Глобальный экземпляр
http_notifier = HTTPNotifier()