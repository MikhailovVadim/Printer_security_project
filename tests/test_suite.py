import sys
import time
import random
import json
from datetime import datetime

sys.path.append('.')
import config
import database
import notification

class TestSuite:
    
    def __init__(self):
        self.results = {
            "tests": [],
            "passed": 0,
            "failed": 0,
            "start_time": datetime.now().isoformat()
        }
        
    def run_all_tests(self):
        print("\n" + "="*60)
        print("🧪 КОМПЛЕКСНОЕ ТЕСТИРОВАНИЕ СИСТЕМЫ ЗАЩИТЫ ПРИНТЕРОВ")
        print("="*60)
        
        self.test_database()
        self.test_notifications()
        self.test_filtering()
        self.test_attack_scenarios()
        self.test_performance()
        
        self.print_results()
        
    def test_database(self):
        print("\n1. 📊 ТЕСТ БАЗЫ ДАННЫХ")
        
        try:
            database.init_db()
            self.log_test("База данных инициализирована", True)
            
            test_devices = [
                ("192.168.1.50", "aa:11:22:33:44:55"),
                ("192.168.1.51", "bb:22:33:44:55:66")
            ]
            
            for ip, mac in test_devices:
                database.add_allowed_device(ip, mac)
                self.log_test(f"Добавлено устройство {ip}", True)
            
            for ip, mac in test_devices:
                if database.is_allowed(ip, mac):
                    self.log_test(f"Устройство {ip} найдено в БД", True)
                else:
                    self.log_test(f"Устройство {ip} не найдено", False)
            
            database.log_connection("192.168.1.100", "test:mac:00", 9100, "TEST")
            self.log_test("Логирование подключения", True)
            
        except Exception as e:
            self.log_test(f"Ошибка БД: {e}", False)
    
    def test_notifications(self):
        print("\n2. 📧 ТЕСТ УВЕДОМЛЕНИЙ")
        
        try:
            notification.send_notification("Тестовое уведомление системы")
            self.log_test("Консольные уведомления работают", True)
            
            if config.ENABLE_EMAIL_NOTIFY:
                result = notification.send_new_device_notification(
                    "192.168.1.200", 
                    "test:mac:01", 
                    9100
                )
                if result:
                    self.log_test("Email уведомления отправляются", True)
                else:
                    self.log_test("Email уведомления не отправились", False)
            else:
                self.log_test("Email уведомления отключены (нормально)", True)
                
        except Exception as e:
            self.log_test(f"Ошибка уведомлений: {e}", False)
    
    def test_filtering(self):
        print("\n3. 🛡️ ТЕСТ ФИЛЬТРАЦИИ ЧЕРЕЗ БЕЛЫЙ СПИСОК")
        
        try:
            # Очищаем старые данные
            conn = database.sqlite3.connect(config.DB_NAME)
            cursor = conn.cursor()
            cursor.execute("DELETE FROM allowed_devices")
            cursor.execute("DELETE FROM pending_devices")
            conn.commit()
            conn.close()
            
            # Добавляем устройства ПРАВИЛЬНЫМ способом
            whitelist_devices = [
                ("192.168.1.100", "aa:bb:cc:dd:ee:ff", "Разрешённый ПК"),
                ("192.168.1.101", "11:22:33:44:55:66", "Разрешённый сервер")
            ]
            
            for ip, mac, desc in whitelist_devices:
                # Правильный путь: через функцию добавления
                database.add_allowed_device(ip, mac)
                print(f"   ✅ Добавлено в белый список: {desc} ({ip})")
            
            # Тестируем различные сценарии
            test_cases = [
                # (ip, mac, should_be_allowed, description)
                ("192.168.1.100", "aa:bb:cc:dd:ee:ff", True, "Точное совпадение IP и MAC"),
                ("192.168.1.100", "wrong:mac:00", False, "Правильный IP, неправильный MAC"),
                ("wrong.ip.101", "aa:bb:cc:dd:ee:ff", False, "Неправильный IP, правильный MAC"),
                ("192.168.1.200", "unknown:mac:00", False, "Полностью неизвестное устройство"),
            ]
            
            all_passed = True
            for ip, mac, expected, desc in test_cases:
                result = database.is_allowed(ip, mac)
                
                if result == expected:
                    status = "✅" if expected else "🚫"
                    print(f"   {status} {desc}: {'разрешён' if expected else 'заблокирован'} как ожидалось")
                else:
                    print(f"   ❌ ОШИБКА: {desc}")
                    print(f"      Ожидалось: {'разрешён' if expected else 'заблокирован'}")
                    print(f"      Получено: {'разрешён' if result else 'заблокирован'}")
                    all_passed = False
            
            self.log_test("Фильтрация через белый список", all_passed)
                    
        except Exception as e:
            self.log_test(f"Ошибка теста фильтрации: {e}", False)
    
    def test_attack_scenarios(self):
        print("\n4. ⚔️ ТЕСТ АТАК И УЯЗВИМОСТЕЙ")
        
        attack_scenarios = [
            ("DoS атака", self.test_dos_attack),
            ("Сканирование портов", self.test_port_scan),
            ("Подделка MAC", self.test_mac_spoofing),
            ("Неавторизованный доступ", self.test_unauthorized_access),
        ]
        
        for name, test_func in attack_scenarios:
            print(f"\n   📋 {name}:")
            test_func()
    
    def test_dos_attack(self):
        try:
            for i in range(20):
                ip = f"192.168.1.{150 + i}"
                database.log_connection(ip, f"dos:mac:{i:02d}", 9100, "DOS_TEST")
                time.sleep(0.01)
            
            conn = database.sqlite3.connect(config.DB_NAME)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM connection_log WHERE action='DOS_TEST'")
            count = cursor.fetchone()[0]
            conn.close()
            
            if count >= 20:
                self.log_test(f"Зафиксировано {count} DoS подключений", True)
            else:
                self.log_test(f"Зафиксировано только {count} подключений", False)
                
        except Exception as e:
            self.log_test(f"Ошибка теста DoS: {e}", False)
    
    def test_port_scan(self):
        try:
            ports = [9100, 515, 631, 80, 443, 22]
            for port in ports:
                database.log_connection(
                    "192.168.1.150", 
                    "scan:mac:00", 
                    port, 
                    f"PORT_SCAN_{port}"
                )
            
            self.log_test("Сканирование портов зафиксировано", True)
        except Exception as e:
            self.log_test(f"Ошибка теста сканирования: {e}", False)
    
    def test_mac_spoofing(self):
        try:
            ip = "192.168.1.160"
            for i in range(3):
                mac = f"spoof:mac:{i:02d}"
                database.log_connection(ip, mac, 9100, f"MAC_SPOOF_{i}")
            
            self.log_test("Подделка MAC адресов зафиксирована", True)
        except Exception as e:
            self.log_test(f"Ошибка теста подделки MAC: {e}", False)
    
    def test_unauthorized_access(self):
        try:
            database.log_connection(
                "10.0.0.50",
                "unauth:mac:00", 
                9100, 
                "UNAUTHORIZED_ACCESS"
            )
            
            conn = database.sqlite3.connect(config.DB_NAME)
            cursor = conn.cursor()
            cursor.execute(
                "SELECT COUNT(*) FROM connection_log WHERE ip='10.0.0.50'"
            )
            count = cursor.fetchone()[0]
            conn.close()
            
            if count > 0:
                self.log_test("Неавторизованный доступ зафиксирован", True)
            else:
                self.log_test("Неавторизованный доступ не зафиксирован", False)
                
        except Exception as e:
            self.log_test(f"Ошибка теста доступа: {e}", False)
    
    def test_performance(self):
        print("\n5. ⚡ ТЕСТ ПРОИЗВОДИТЕЛЬНОСТИ")
        
        try:
            start_time = time.time()
            
            for i in range(100):
                database.log_connection(
                    f"192.168.1.{i}", 
                    f"perf:mac:{i:02d}", 
                    9100, 
                    "PERFORMANCE_TEST"
                )
            
            db_time = time.time() - start_time
            
            start_time = time.time()
            for i in range(1000):
                database.is_allowed("192.168.1.100", "aa:bb:cc:dd:ee:ff")
            
            check_time = time.time() - start_time
            
            self.log_test(f"Скорость записи: {100/db_time:.1f} записей/сек", True)
            self.log_test(f"Скорость проверки: {1000/check_time:.1f} проверок/сек", True)
            
        except Exception as e:
            self.log_test(f"Ошибка теста производительности: {e}", False)
    
    def log_test(self, description, passed):
        status = "✅ ПРОЙДЕН" if passed else "❌ ПРОВАЛЕН"
        print(f"   {status}: {description}")
        
        self.results["tests"].append({
            "description": description,
            "passed": passed,
            "timestamp": datetime.now().isoformat()
        })
        
        if passed:
            self.results["passed"] += 1
        else:
            self.results["failed"] += 1
    
    def print_results(self):
        print("\n" + "="*60)
        print("📊 ИТОГИ ТЕСТИРОВАНИЯ")
        print("="*60)
        
        total = self.results["passed"] + self.results["failed"]
        percentage = (self.results["passed"] / total * 100) if total > 0 else 0
        
        print(f"Всего тестов: {total}")
        print(f"✅ Пройдено: {self.results['passed']}")
        print(f"❌ Провалено: {self.results['failed']}")
        print(f"📈 Успешность: {percentage:.1f}%")
        
        self.results["end_time"] = datetime.now().isoformat()
        self.results["percentage"] = percentage
        
        with open("test_results.json", "w") as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        
        print(f"\n📄 Результаты сохранены в test_results.json")
        
        if percentage >= 80:
            print("\n🎉 СИСТЕМА ГОТОВА К РАБОТЕ!")
        else:
            print("\n⚠️  ТРЕБУЕТСЯ ДОРАБОТКА")

if __name__ == "__main__":
    suite = TestSuite()
    suite.run_all_tests()