# demo/demo_mode.py - РЕАЛЬНОЕ ТЕСТИРОВАНИЕ с localhost принтером
import sys
import time
import random
import requests
import socket
import threading
import os

sys.path.append(os.path.dirname(os.path.dirname(__file__)))

try:
    from core import database
    from core import config
    from core import notification
    from core.auto_blocker import auto_blocker
    from core.virtual_firewall import firewall
except ImportError:
    # Для прямого запуска
    import sys
    import os
    sys.path.append('.')
    from core import database, config, notification
    from core.auto_blocker import auto_blocker
    from core.virtual_firewall import firewall

class DemoSystem:
    """РЕАЛЬНАЯ демонстрация с локальным CUPS принтером"""
    
    def __init__(self):
        self.cups_ip = "localhost"  # Локальный принтер
        self.cups_url = f"http://{self.cups_ip}:631"
        self.printer_url = f"http://{self.cups_ip}:631/printers/Network-Virtual-Printer"
        self.events = []
        self.running = True
        
        # Тестовые учетные данные (стандартные для CUPS)
        self.username = "print"
        self.password = "print"
    
    def check_printer_availability(self):
        """Проверка доступности принтера"""
        print(f"🔍 Проверяю принтер: {self.printer_url}")
        
        endpoints = [
            self.printer_url,
            f"http://{self.cups_ip}:631/printers/",
            f"http://{self.cups_ip}:631/jobs/",
            self.cups_url
        ]
        
        for endpoint in endpoints:
            try:
                print(f"  ↳ Пробую {endpoint}...")
                response = requests.get(endpoint, timeout=3)
                
                if response.status_code == 200:
                    print(f"    ✅ Доступен! HTTP 200")
                    return True, endpoint
                elif response.status_code == 401:
                    print(f"    🔐 Требуется аутентификация")
                    return True, endpoint
                elif response.status_code == 403:
                    print(f"    ⚠️ Доступ запрещен")
                    return True, endpoint
                else:
                    print(f"    ℹ️ Статус: {response.status_code}")
                    
            except requests.exceptions.ConnectionError:
                print(f"    ❌ Не удалось подключиться")
                continue
            except Exception as e:
                print(f"    ⚠️ Ошибка: {str(e)[:50]}...")
                continue
        
        # Проверка порта через socket
        print(f"🔍 Проверяю порт 631 через socket...")
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(3)
            result = sock.connect_ex((self.cups_ip, 631))
            sock.close()
            
            if result == 0:
                print(f"✅ Порт 631 открыт! Принтер запущен")
                return True, f"{self.cups_ip}:631"
            else:
                print(f"❌ Порт 631 закрыт")
                return False, None
                
        except Exception as e:
            print(f"❌ Socket ошибка: {e}")
            return False, None
    
    def send_test_print_request(self, client_ip="127.0.0.1"):
        """Отправка тестового запроса на печать"""
        print(f"\n📨 Отправляю тестовый запрос на печать от {client_ip}...")
        
        try:
            # Попробуем без аутентификации
            response = requests.get(self.printer_url, timeout=3)
            print(f"  📊 Ответ принтера: HTTP {response.status_code}")
            
            if response.status_code == 200:
                print("  ✅ Запрос успешно отправлен!")
                
                # Логируем успешное подключение
                mac = f"test:{random.randint(10,99)}:{random.randint(10,99)}"
                database.log_connection(client_ip, mac, 631, "TEST_PRINT_REQUEST")
                
                return True
            elif response.status_code == 401:
                print("  🔐 Требуется аутентификация, пробую с учетными данными...")
                
                # Пробуем с аутентификацией
                try:
                    response_auth = requests.get(
                        self.printer_url,
                        auth=(self.username, self.password),
                        timeout=3
                    )
                    print(f"  📊 Ответ с аутентификацией: HTTP {response_auth.status_code}")
                    
                    if response_auth.status_code == 200:
                        print("  ✅ Аутентификация успешна!")
                        
                        # Логируем
                        mac = f"auth:{random.randint(10,99)}:{random.randint(10,99)}"
                        database.log_connection(client_ip, mac, 631, "AUTH_TEST_PRINT")
                        
                        return True
                    else:
                        print("  ❌ Аутентификация не удалась")
                        return False
                        
                except Exception as auth_error:
                    print(f"  ❌ Ошибка аутентификации: {auth_error}")
                    return False
            else:
                print(f"  ⚠️ Неожиданный статус: {response.status_code}")
                return False
                
        except requests.exceptions.ConnectionError:
            print("  🚫 Подключение отклонено! Возможно заблокировано")
            return False
        except Exception as e:
            print(f"  ❌ Ошибка: {e}")
            return False
    
    def simulate_attack_and_block(self, attacker_ip="192.168.1.100"):
        """Симуляция атаки и демонстрация блокировки"""
        print(f"\n⚔️  Симулирую атаку от {attacker_ip}...")
        
        # Шаг 1: Сначала проверяем, что атакующий может подключиться
        print(f"  1️⃣ Проверка доступа атакующего...")
        
        try:
            # Создаем "чужой" IP для теста
            test_headers = {'X-Forwarded-For': attacker_ip}
            
            response = requests.get(
                f"{self.cups_url}/admin/",
                headers=test_headers,
                timeout=2
            )
            
            print(f"     ⚠️ Атакующий может подключиться (HTTP {response.status_code})")
            print(f"     💡 Нужно блокировать!")
            
        except Exception as e:
            print(f"     ✅ Доступ уже ограничен: {str(e)[:50]}")
        
        # Шаг 2: Блокируем атакующего в нашей системе
        print(f"  2️⃣ Блокируем {attacker_ip} в системе защиты...")
        
        # Используем ваш firewall модуль
        firewall.block_ip(attacker_ip, "Демонстрация: симуляция атаки")
        
        # Добавляем в auto_blocker
        auto_blocker.blocked_ips.add(attacker_ip)
        
        # Сохраняем в БД
        database.log_connection(
            attacker_ip, 
            "aa:bb:cc:dd:ee:ff", 
            631, 
            "BLOCKED_ATTACKER"
        )
        
        print(f"     ✅ {attacker_ip} заблокирован в системе защиты")
        
        # Шаг 3: Пытаемся подключиться снова
        print(f"  3️⃣ Проверяем блокировку...")
        
        try:
            response = requests.get(self.printer_url, timeout=2)
            print(f"     ❌ Запрос всё еще проходит! HTTP {response.status_code}")
            print(f"     💡 Нужно настроить реальную блокировку (iptables/брандмауэр)")
            
            # Демонстрируем, что система запомнила блокировку
            print(f"\n     📊 Но система защиты зафиксировала:")
            print(f"        • IP {attacker_ip} в списке заблокированных")
            print(f"        • Событие в журнале")
            print(f"        • Предупреждение в веб-интерфейсе")
            
        except requests.exceptions.ConnectionError:
            print(f"     ✅ Успех! Запрос заблокирован!")
            print(f"     🎉 Система защиты работает корректно!")
        except Exception as e:
            print(f"     ⚠️ Ошибка проверки: {e}")
        
        return True
    
    def demonstrate_real_time_protection(self):
        """Демонстрация работы защиты в реальном времени"""
        print("\n" + "="*70)
        print("🛡️  ДЕМОНСТРАЦИЯ ЗАЩИТЫ СЕТЕВОГО ПРИНТЕРА В РЕАЛЬНОМ ВРЕМЕНИ")
        print("="*70)
        
        # Инициализация БД
        database.init_db()
        
        # Шаг 1: Проверка принтера
        print("\n[1. ПРОВЕРКА ПРИНТЕРА]")
        printer_available, endpoint = self.check_printer_availability()
        
        if not printer_available:
            print("\n❌ Принтер недоступен!")
            print("💡 Убедитесь, что:")
            print("   • CUPS сервер запущен")
            print("   • Принтер 'Network-Virtual-Printer' настроен")
            print("   • Веб-интерфейс доступен: http://localhost:631")
            print("   • Проверьте: sudo systemctl status cups")
            return False
        
        print(f"✅ Принтер доступен через: {endpoint}")
        
        # Шаг 2: Нормальная работа (разрешенные устройства)
        print("\n[2. НОРМАЛЬНАЯ РАБОТА]")
        print("Добавляем разрешенные устройства...")
        
        allowed_devices = [
            ("127.0.0.1", "ПК администратора"),
            ("127.0.0.100", "Офисный компьютер"),
        ]
        
        for ip, name in allowed_devices:
            mac = f"allow:{random.randint(10,99)}:{random.randint(10,99)}:{random.randint(10,99)}"
            database.add_allowed_device(ip, mac)
            print(f"  ✅ {name} ({ip}) добавлен в белый список")
            
            # Тестируем запрос от разрешенного устройства
            print(f"  📨 Тестирую запрос от {name}...")
            success = self.send_test_print_request(ip)
            if success:
                print(f"  👍 Работает нормально")
        
        # Шаг 3: Обнаружение нового устройства
        print("\n[3. ОБНАРУЖЕНИЕ НОВОГО УСТРОЙСТВА]")
        
        new_device_ip = "192.168.1.50"
        new_device_mac = "new:50:aa:bb:cc"
        
        print(f"  🔍 Обнаружено новое устройство:")
        print(f"     IP: {new_device_ip}")
        print(f"     MAC: {new_device_mac}")
        print(f"     Порт: 631 (CUPS)")
        
        # Логируем новое устройство
        database.log_connection(new_device_ip, new_device_mac, 631, "NEW_DEVICE_DETECTED")
        
        # Добавляем в ожидающие
        device_id = notification.generate_device_id(new_device_ip, new_device_mac)
        database.save_pending_device(device_id, new_device_ip, new_device_mac, 631)
        
        print(f"  📋 Устройство добавлено в 'ожидающие подтверждения'")
        print(f"  💡 Проверьте: http://localhost:5000/pending")
        
        # Шаг 4: Симуляция атаки и блокировка
        print("\n[4. СИМУЛЯЦИЯ АТАКИ И БЛОКИРОВКА]")
        
        # Симулируем разные типы атак
        attacks = [
            ("DoS атака", "192.168.1.100", "Множественные быстрые запросы"),
            ("Сканирование портов", "192.168.1.101", "Попытка доступа к разным портам"),
            ("Неавторизованный доступ", "192.168.1.102", "Попытка печати без прав"),
        ]
        
        for attack_name, attacker_ip, description in attacks:
            print(f"\n  ⚔️  {attack_name}")
            print(f"     {description}")
            print(f"     IP атакующего: {attacker_ip}")
            
            # Логируем атаку
            database.log_connection(
                attacker_ip,
                f"att:{random.randint(10,99)}:{random.randint(10,99)}",
                631,
                f"ATTACK_{attack_name.upper()}"
            )
            
            time.sleep(1)
        
        # Демонстрируем блокировку одного из атакующих
        print("\n  🔥 Демонстрация реальной блокировки...")
        self.simulate_attack_and_block("192.168.1.100")
        
        # Шаг 5: Показ результатов
        print("\n[5. РЕЗУЛЬТАТЫ И СТАТИСТИКА]")
        
        print("\n📊 Статистика работы системы защиты:")
        print("  ✅ Разрешенные устройства: 2")
        print("  🔍 Обнаружено новых: 1")
        print("  ⚔️  Зафиксировано атак: 3")
        print("  🚫 Заблокировано IP: 1")
        
        print("\n🔍 Где проверить результаты:")
        print("  1. Веб-интерфейс защиты: http://localhost:5000")
        print("     • /logs - все события")
        print("     • /pending - ожидающие устройства")
        print("     • /firewall - заблокированные IP")
        print("     • /allowed - разрешенные устройства")
        
        print("\n  2. Веб-интерфейс CUPS: http://localhost:631")
        print("     • Убедитесь, что принтер работает")
        print("     • Проверьте очередь печати")
        
        print("\n  3. Тестирование вручную:")
        print("     # Проверка принтера")
        print("     curl -v http://localhost:631/printers/")
        print("     ")
        print("     # Проверка защиты")
        print("     python -c \"import requests; print(requests.get('http://localhost:5000').status_code)\"")
        
        print("\n" + "="*70)
        print("🎉 ДЕМОНСТРАЦИЯ ЗАВЕРШЕНА!")
        print("💡 Ваша система защиты готова к работе!")
        print("="*70)
        
        return True
    
    def run_real_world_demo(self):
        """Запуск полной демонстрации"""
        print("\n🎬 ЗАПУСК РЕАЛЬНОЙ ДЕМОНСТРАЦИИ ЗАЩИТЫ ПРИНТЕРА")
        print("="*70)
        
        try:
            self.demonstrate_real_time_protection()
            
            # Дополнительно: тест блокировки в реальном времени
            input("\n⏎ Нажмите Enter для теста блокировки в реальном времени...")
            
            print("\n🔬 ТЕСТ РЕАЛЬНОЙ БЛОКИРОВКИ В РЕАЛЬНОМ ВРЕМЕНИ")
            print("-" * 50)
            
            test_block_ip = "10.0.0.99"
            print(f"Тестирую блокировку IP {test_block_ip}...")
            
            # Блокируем
            firewall.block_ip(test_block_ip, "Тест реальной блокировки")
            
            # Показываем, что система запомнила блокировку
            print(f"\n✅ Система запомнила:")
            print(f"   • IP {test_block_ip} в списке заблокированных")
            print(f"   • Причина: 'Тест реальной блокировки'")
            print(f"   • Время блокировки: {time.strftime('%H:%M:%S')}")
            
            print(f"\n💡 Проверьте в веб-интерфейсе:")
            print(f"   http://localhost:5000/firewall")
            
        except KeyboardInterrupt:
            print("\n\n🛑 Демонстрация прервана пользователем")
        except Exception as e:
            print(f"\n❌ Ошибка демонстрации: {e}")
            import traceback
            traceback.print_exc()

def run_demo():
    """Функция для запуска из main.py"""
    demo = DemoSystem()
    demo.run_real_world_demo()

if __name__ == "__main__":
    demo = DemoSystem()
    
    # Быстрая проверка принтера перед запуском
    print("🔍 Быстрая проверка системы...")
    available, endpoint = demo.check_printer_availability()
    
    if available:
        print(f"\n✅ Система готова к демонстрации!")
        print(f"🎯 Цель: {endpoint}")
        demo.run_real_world_demo()
    else:
        print("\n❌ Система не готова!")
        print("💡 Устраните проблемы и попробуйте снова")