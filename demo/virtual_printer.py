# demo/virtual_printer.py
"""
Виртуальный сетевой принтер с системой контроля доступа
"""

import socket
import threading
import time
import os
from datetime import datetime
import sys
import os

# Добавляем пути для импортов
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

class VirtualPrinter:
    """Эмулятор сетевого принтера с проверкой доступа"""
    
    def __init__(self, ip="0.0.0.0", ports=[9100, 515, 631]):
        self.ip = ip
        self.ports = ports
        self.servers = []
        self.running = False
        self.print_jobs = []
        self.print_folder = "printed_docs"
        
        # Импорты системы безопасности
        try:
            from core import database
            from core.virtual_firewall import firewall
            from core import notification
            self.database = database
            self.firewall = firewall
            self.notification = notification
            self.security_loaded = True
        except ImportError as e:
            print(f"[ПРИНТЕР] ⚠️  Модули безопасности не загружены: {e}")
            self.security_loaded = False
        
        # Создаем папку для распечатанных документов
        os.makedirs(self.print_folder, exist_ok=True)
    
    def start(self):
        """Запуск виртуального принтера"""
        print("🖨️  ЗАПУСК ВИРТУАЛЬНОГО ПРИНТЕРА С ЗАЩИТОЙ")
        print(f"📡 IP: {self.ip}")
        print(f"🔌 Порты: {self.ports}")
        print(f"🔒 Контроль доступа: {'✅ ВКЛЮЧЕН' if self.security_loaded else '❌ ОТКЛЮЧЕН'}")
        print("-" * 50)
        
        self.running = True
        
        # Запускаем серверы на каждом порту
        for port in self.ports:
            thread = threading.Thread(
                target=self._run_server,
                args=(port,),
                daemon=True
            )
            thread.start()
            self.servers.append(thread)
        
        print("✅ Принтер запущен и готов к работе")
        print("💡 Подключитесь к порту 9100 для печати")
        print("🔒 Неизвестные устройства будут блокироваться")
        print("-" * 50)
    
    def _run_server(self, port):
        """Запуск TCP сервера на указанном порту"""
        try:
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind((self.ip, port))
            server.listen(5)
            
            print(f"   📡 Порт {port}: Ожидание подключений...")
            
            while self.running:
                try:
                    client, addr = server.accept()
                    client_thread = threading.Thread(
                        target=self._handle_client_with_security,
                        args=(client, addr, port),
                        daemon=True
                    )
                    client_thread.start()
                except:
                    break
                    
        except Exception as e:
            print(f"❌ Ошибка на порту {port}: {e}")
    
    def _handle_client_with_security(self, client, addr, port):
        """Обработка подключения клиента с проверкой безопасности"""
        ip, client_port = addr
        
        print(f"\n[ПРИНТЕР] 📨 Подключение от {ip}:{client_port} -> порт {port}")
        
        # ШАГ 1: Проверка на блокировку в фаерволе
        if self.security_loaded and self.firewall.check_blocked(ip):
            print(f"[ПРИНТЕР] 🚫 ЗАБЛОКИРОВАННЫЙ IP: {ip}")
            self.database.log_connection(ip, "blocked_mac", port, "BLOCKED_BY_FIREWALL")
            client.close()
            return
        
        # ШАГ 2: Попытка получить MAC адрес (в реальной сети)
        # В демо-режиме используем фиктивный MAC
        mac = self._get_mac_for_ip(ip)
        
        # ШАГ 3: Проверка белого списка
        if self.security_loaded:
            is_allowed = self.database.is_allowed(ip, mac)
            
            if not is_allowed:
                # Устройство не в белом списке
                print(f"[ПРИНТЕР] ⚠️  НЕИЗВЕСТНОЕ УСТРОЙСТВО: {ip}")
                
                # Генерируем ID и сохраняем в ожидающие
                device_id = self.notification.generate_device_id(ip, mac)
                self.database.save_pending_device(device_id, ip, mac, port)
                
                # Отправляем уведомление администратору
                print(f"[ПРИНТЕР] 📧 Отправка уведомления администратору...")
                self.notification.send_new_device_notification(ip, mac, port)
                
                # Логируем и закрываем соединение
                self.database.log_connection(ip, mac, port, "PENDING_APPROVAL")
                client.close()
                return
        
        # ШАГ 4: Устройство разрешено - обрабатываем печать
        print(f"[ПРИНТЕР] ✅ РАЗРЕШЁННОЕ УСТРОЙСТВО: {ip}")
        self._handle_print_job(client, ip, mac, port)
    
    def _get_mac_for_ip(self, ip):
        """Получить MAC адрес для IP (в демо-режиме генерируем)"""
        # В реальной системе здесь был бы ARP-запрос
        # В демо-режиме генерируем детерминированный MAC на основе IP
        import hashlib
        hash_obj = hashlib.md5(ip.encode())
        hash_hex = hash_obj.hexdigest()
        
        # Формируем MAC из первых 12 символов хеша
        mac_parts = [hash_hex[i:i+2] for i in range(0, 12, 2)]
        mac = ":".join(mac_parts)
        
        return mac
    
    def _handle_print_job(self, client, ip, mac, port):
        """Обработка задания печати для разрешённого устройства"""
        try:
            # Читаем данные
            data = b""
            client.settimeout(2.0)
            
            while True:
                try:
                    chunk = client.recv(4096)
                    if not chunk:
                        break
                    data += chunk
                except socket.timeout:
                    break
            
            # Сохраняем как "распечатанный" документ
            if data:
                self._save_print_job(ip, port, data)
            
            # Отправляем ответ (имитация ответа принтера)
            response = b"\x00\x00\x00\x00\x00\x00\x00\x00"  # Пустой ответ
            client.send(response)
            
            # Логируем успешную печать
            if self.security_loaded:
                self.database.log_connection(ip, mac, port, "PRINT_ALLOWED")
            
        except Exception as e:
            print(f"[ПРИНТЕР] Ошибка обработки: {e}")
        finally:
            client.close()
    
    def _save_print_job(self, ip, port, data):
        """Сохранение задания печати"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"{self.print_folder}/print_{timestamp}.dat"
        
        # Сохраняем сырые данные
        with open(filename, 'wb') as f:
            f.write(data)
        
        # Сохраняем как текст (если это текст)
        try:
            text_filename = f"{self.print_folder}/print_{timestamp}.txt"
            with open(text_filename, 'w', encoding='utf-8', errors='ignore') as f:
                text_data = data.decode('utf-8', errors='ignore')
                f.write(f"От: {ip}\n")
                f.write(f"Порт: {port}\n")
                f.write(f"Время: {datetime.now()}\n")
                f.write(f"Размер: {len(data)} байт\n")
                f.write("-" * 50 + "\n")
                f.write(text_data[:1000])  # Первые 1000 символов
                
                if len(text_data) > 1000:
                    f.write(f"\n[... ещё {len(text_data)-1000} символов ...]")
        except:
            pass
        
        self.print_jobs.append({
            'ip': ip,
            'port': port,
            'time': datetime.now(),
            'size': len(data),
            'file': filename
        })
        
        print(f"[ПРИНТЕР] 📄 Сохранено: {filename} ({len(data)} байт от {ip})")
    
    def stop(self):
        """Остановка принтера"""
        self.running = False
        print("\n🛑 Виртуальный принтер остановлен")
    
    def get_stats(self):
        """Получить статистику"""
        return {
            'total_jobs': len(self.print_jobs),
            'total_bytes': sum(job['size'] for job in self.print_jobs),
            'last_job': self.print_jobs[-1] if self.print_jobs else None,
            'ports_active': self.ports
        }
    
    def simulate_attack(self, attacker_ip="192.168.1.200"):
        """Симуляция атаки для демонстрации"""
        print(f"\n[ТЕСТ] ⚔️  Симуляция атаки от {attacker_ip}")
        
        if self.security_loaded:
            # Проверяем - должен быть заблокирован
            if self.firewall.check_blocked(attacker_ip):
                print(f"   ✅ Атакующий {attacker_ip} уже заблокирован")
            else:
                print(f"   ⚠️  Атакующий {attacker_ip} не заблокирован (добавим в blacklist)")
                self.firewall.block_ip(attacker_ip, "Симуляция атаки")
        
        return True

# Глобальный экземпляр
virtual_printer = VirtualPrinter()

# Веб-интерфейс для принтера
def create_printer_web_interface():
    """Создать простой веб-интерфейс для принтера"""
    from flask import Flask, render_template_string
    
    printer_app = Flask(__name__)
    
    @printer_app.route('/')
    def printer_index():
        stats = virtual_printer.get_stats()
        
        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body { font-family: Arial; margin: 20px; }
                .card { background: #f0f0f0; padding: 20px; margin: 10px; border-radius: 5px; }
                .job { background: white; padding: 10px; margin: 5px; border-left: 4px solid #007bff; }
                .allowed { border-left-color: #28a745; }
                .blocked { border-left-color: #dc3545; }
            </style>
        </head>
        <body>
            <h1>🖨️ Виртуальный Принтер (с защитой)</h1>
            <div class="card">
                <h3>📊 Статистика</h3>
                <p><strong>Всего заданий:</strong> {total_jobs}</p>
                <p><strong>Всего данных:</strong> {total_bytes} байт</p>
                <p><strong>Активные порты:</strong> {ports}</p>
                <p><strong>Статус защиты:</strong> {protection_status}</p>
            </div>
            
            <div class="card">
                <h3>📄 Последние задания</h3>
        """.format(
            total_jobs=stats['total_jobs'],
            total_bytes=stats['total_bytes'],
            ports=', '.join(str(p) for p in stats['ports_active']),
            protection_status='✅ ВКЛЮЧЕНА' if virtual_printer.security_loaded else '❌ ОТКЛЮЧЕНА'
        )
        
        # Показываем последние 5 заданий
        for job in virtual_printer.print_jobs[-5:][::-1]:
            status_class = "allowed" if virtual_printer.security_loaded else ""
            
            html += f"""
                <div class="job {status_class}">
                    <strong>{job['time'].strftime('%H:%M:%S')}</strong> 
                    от {job['ip']}:{job['port']}<br>
                    Размер: {job['size']} байт
                </div>
            """
        
        html += """
            </div>
            <div class="card">
                <h3>🔧 Тестовые функции</h3>
                <a href="/test_print">📝 Тестовая печать</a><br>
                <a href="/test_block">🚫 Тест блокировки</a><br>
                <a href="/test_new_device">🆕 Тест нового устройства</a>
            </div>
        </body>
        </html>
        """
        
        return html
    
    @printer_app.route('/test_print')
    def test_print():
        """Тестовая отправка на принтер"""
        return """
        <h2>📝 Тестовая печать</h2>
        <form action="/send_print" method="POST">
            <textarea name="text" rows="10" cols="50">
Это тестовый документ для виртуального принтера.
Дата: {date}
Время: {time}
            
            Система защиты принтеров работает корректно!
            Все неизвестные устройства блокируются.
            Администратор получает уведомления.
            </textarea><br><br>
            <button type="submit">🖨️ Отправить на печать</button>
        </form>
        """.format(
            date=datetime.now().strftime("%Y-%m-%d"),
            time=datetime.now().strftime("%H:%M:%S")
        )
    
    @printer_app.route('/test_block')
    def test_block():
        """Тест блокировки"""
        virtual_printer.simulate_attack()
        return """
        <h2>🚫 Тест блокировки выполнен</h2>
        <p>Симулирована атака от IP 192.168.1.200</p>
        <p>Система должна была заблокировать этот IP</p>
        <a href="/">← Назад</a>
        """
    
    return printer_app

# Запуск в отдельном потоке
def start_printer_web():
    """Запустить веб-интерфейс принтера"""
    app = create_printer_web_interface()
    app.run(host='0.0.0.0', port=8080, debug=False, threaded=True)