# demo_mode.py
"""
Визуальная демонстрация работы системы защиты принтеров
Запуск: python3 demo_mode.py
"""

import sys
import time
import random
from threading import Thread
import curses

sys.path.append('.')
import config
import database
import notification

class DemoSystem:
    """Визуальная демонстрация системы"""
    
    def __init__(self):
        self.events = []
        self.running = True
        
    def display_console_ui(self):
        """Текстовый UI в консоли"""
        print("\n" + "="*70)
        print("🎬 ДЕМОНСТРАЦИЯ РАБОТЫ СИСТЕМЫ ЗАЩИТЫ ПРИНТЕРОВ")
        print("="*70)
        print("\nМоделируемые сценарии:")
        print("1. 📡 Нормальная работа (разрешённые устройства)")
        print("2. 🚨 Обнаружение новых устройств")
        print("3. ⚔️  Атаки на принтер")
        print("4. 🛡️  Блокировка угроз")
        print("5. 📊 Мониторинг в реальном времени")
        print("\n" + "="*70)
        
    def simulate_normal_operation(self):
        """Моделирование нормальной работы"""
        print("\n[НОРМАЛЬНАЯ РАБОТА]")
        
        allowed_devices = [
            ("192.168.1.100", "ПК бухгалтерии"),
            ("192.168.1.101", "Сервер печати"),
            ("192.168.1.102", "Ноутбук директора")
        ]
        
        for ip, description in allowed_devices:
            mac = f"mac:{random.randint(10,99)}:{random.randint(10,99)}"
            port = random.choice([9100, 515, 631])
            
            print(f"  📨 {description} ({ip}) печатает документ...")
            database.log_connection(ip, mac, port, "ALLOWED_PRINT")
            time.sleep(1)
        
        print("  ✅ Все разрешённые устройства работают нормально")
    
    def simulate_new_device_detection(self):
        """Моделирование обнаружения новых устройств"""
        print("\n[ОБНАРУЖЕНИЕ НОВЫХ УСТРОЙСТВ]")
        
        new_devices = [
            ("192.168.1.200", "Неизвестный ноутбук", "Конференц-зал"),
            ("192.168.1.201", "Смартфон гостя", "Ресепшен"),
            ("192.168.1.202", "Неизвестное устройство", "Склад")
        ]
        
        for ip, device_type, location in new_devices:
            mac = f"new:{random.randint(10,99)}:{random.randint(10,99)}"
            port = random.choice([9100, 515, 631])
            
            print(f"  🔍 Обнаружено: {device_type} в {location}")
            print(f"     IP: {ip}, MAC: {mac}, Порт: {port}")
            
            # Отправляем уведомление
            if config.ENABLE_EMAIL_NOTIFY:
                print(f"     📧 Отправка email администратору...")
                notification.send_new_device_notification(ip, mac, port)
            else:
                print(f"     💬 Уведомление в консоль")
                message = f"НОВОЕ УСТРОЙСТВО: {device_type} ({ip})"
                notification.send_notification(message)
            
            database.log_connection(ip, mac, port, "PENDING_APPROVAL")
            time.sleep(2)
    
    def simulate_attacks(self):
        """Моделирование атак"""
        print("\n[ОБНАРУЖЕНИЕ АТАК]")
        
        attacks = [
            ("DoS атака", "192.168.1.210", "Множественные запросы к принтеру"),
            ("Сканирование портов", "192.168.1.211", "Попытка доступа к портам 9100,515,631"),
            ("Подделка MAC", "192.168.1.212", "Имитация разрешённого устройства"),
            ("Внедрение кода", "192.168.1.213", "Отправка PostScript кода")
        ]
        
        for attack_name, ip, description in attacks:
            mac = f"attack:{random.randint(10,99)}:{random.randint(10,99)}"
            
            print(f"  ⚔️  АТАКА: {attack_name}")
            print(f"     {description}")
            print(f"     Источник: {ip}")
            
            # Логируем атаку
            for port in [9100, 515, 631]:
                database.log_connection(ip, mac, port, f"ATTACK_{attack_name.upper()}")
            
            # Симулируем блокировку
            print(f"     🛡️  Система блокирует источник...")
            time.sleep(1.5)
    
    def simulate_blocking(self):
        """Моделирование блокировки угроз"""
        print("\n[БЛОКИРОВКА УГРОЗ]")
        
        threats = [
            ("192.168.1.220", "Вредоносный скрипт", "BLOCKED_MALICIOUS"),
            ("192.168.1.221", "Попытка несанкционированного доступа", "BLOCKED_UNAUTHORIZED"),
            ("192.168.1.222", "Подозрительная активность", "BLOCKED_SUSPICIOUS")
        ]
        
        for ip, reason, action in threats:
            mac = f"blocked:{random.randint(10,99)}:{random.randint(10,99)}"
            
            print(f"  🚫 БЛОКИРОВКА: {reason}")
            print(f"     IP: {ip}, MAC: {mac}")
            print(f"     Причина: {reason}")
            
            database.log_connection(ip, mac, 9100, action)
            time.sleep(1)
    
    def show_realtime_monitor(self):
        """Показ мониторинга в реальном времени"""
        print("\n[МОНИТОРИНГ В РЕАЛЬНОМ ВРЕМЕНИ]")
        print("="*50)
        
        for i in range(10):
            event_types = ["📨 Печать", "🔍 Сканирование", "🔄 Запрос", "📊 Статистика"]
            devices = ["ПК-101", "Сервер", "Ноутбук", "Планшет", "Смартфон"]
            statuses = ["✅ Разрешено", "⏳ Ожидание", "🚫 Блокировано"]
            
            event = random.choice(event_types)
            device = random.choice(devices)
            status = random.choice(statuses)
            
            timestamp = time.strftime("%H:%M:%S")
            print(f"{timestamp} | {event} | {device} | {status}")
            time.sleep(0.5)
    
    def run_demo(self):
        """Запуск полной демонстрации"""
        self.display_console_ui()
        time.sleep(2)
        
        # Инициализация БД
        database.init_db()
        
        # Добавляем тестовые разрешённые устройства
        for ip, mac in [("192.168.1.100", "aa:bb:cc:dd:ee:ff"), 
                       ("192.168.1.101", "11:22:33:44:55:66")]:
            database.add_allowed_device(ip, mac)
        
        # Запускаем сценарии
        scenarios = [
            ("Нормальная работа", self.simulate_normal_operation),
            ("Обнаружение новых устройств", self.simulate_new_device_detection),
            ("Обнаружение атак", self.simulate_attacks),
            ("Блокировка угроз", self.simulate_blocking),
            ("Мониторинг", self.show_realtime_monitor)
        ]
        
        for name, scenario in scenarios:
            input(f"\nНажмите Enter для запуска: {name}...")
            scenario()
        
        # Показываем итоги
        self.show_results()
    
    def show_results(self):
        """Показ результатов демонстрации"""
        print("\n" + "="*70)
        print("📈 ИТОГИ ДЕМОНСТРАЦИИ")
        print("="*70)
        
        # Получаем статистику из БД
        conn = database.sqlite3.connect(config.DB_NAME)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM connection_log")
        total = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM connection_log WHERE action LIKE '%ALLOWED%'")
        allowed = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM connection_log WHERE action LIKE '%PENDING%'")
        pending = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM connection_log WHERE action LIKE '%BLOCKED%' OR action LIKE '%ATTACK%'")
        blocked = cursor.fetchone()[0]
        
        conn.close()
        
        print(f"\n📊 СТАТИСТИКА ЗА СЕССИЮ:")
        print(f"   Всего событий: {total}")
        print(f"   ✅ Разрешённых операций: {allowed}")
        print(f"   ⏳ Ожидающих подтверждения: {pending}")
        print(f"   🚫 Заблокированных угроз: {blocked}")
        
        print(f"\n🎯 ЭФФЕКТИВНОСТЬ ЗАЩИТЫ: {blocked/(blocked+allowed)*100:.1f}%")
        print("\n" + "="*70)
        print("Демонстрация завершена! Система готова к работе.")
        print("="*70)

if __name__ == "__main__":
    demo = DemoSystem()
    demo.run_demo()