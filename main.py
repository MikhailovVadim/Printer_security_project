# main.py - УПРОЩЕННАЯ ВЕРСИЯ С ФАЕРВОЛОМ
import sys
import os

# Добавляем пути к папкам проекта в sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Теперь импортируем из папок
from core import database, config, monitor
from web import web_interface
from utils import simulator as utils_simulator

# Импорты стандартных библиотек
import threading
import time
import subprocess

# ГЛОБАЛЬНАЯ ПЕРЕМЕННАЯ для веб-сервера
WEB_SERVER_RUNNING = False
web_thread = None

def setup_firewall():
    """НАСТРОЙКА ФАЕРВОЛА - ПЕРВОЕ ДЕЛО!"""
    print("🔧 НАСТРОЙКА ФАЕРВОЛА ДЛЯ ПРИНТЕРА...")
    
    # Проверяем права
    if os.geteuid() != 0:
        print("❌ Запустите программу с sudo: sudo python3 main.py")
        return False
    
    try:
        # Ищем test_firewall.py
        firewall_script = os.path.join(os.path.dirname(__file__), "test_firewall.py")
        
        if os.path.exists(firewall_script):
            print("✅ Файл test_firewall.py найден, запускаем...")
            
            # Запускаем как отдельный процесс
            result = subprocess.run(
                [sys.executable, firewall_script],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                print("✅ Фаервол успешно настроен!")
                return True
            else:
                print(f"⚠️  Фаервол настроен с ошибками:\n{result.stderr}")
                return True  # Все равно продолжаем
        else:
            # Если файла нет, настраиваем вручную
            print("⚠️  Файл test_firewall.py не найден, настраиваем вручную...")
            return setup_firewall_manual()
            
    except Exception as e:
        print(f"❌ Ошибка настройки фаервола: {e}")
        print("⚠️  Продолжаем без фаервола...")
        return False

def setup_firewall_manual():
    """Ручная настройка фаервола для шлюза 192.168.1.1"""
    try:
        # НАСТРОЙКИ
        GATEWAY_IP = "192.168.1.1"  # IP шлюза (роутера)
        PRINTER_IP = "127.0.0.1"    # Виртуальный принтер
        PRINTER_PORTS = [631, 9100, 515]
        
        print(f"🔧 Настройка фаервола для шлюза")
        print(f"   Шлюз: {GATEWAY_IP}")
        print(f"   Принтер: {PRINTER_IP}")
        print(f"   Порты: {PRINTER_PORTS}")
        
        # 1. Очистка
        subprocess.run(['iptables', '-t', 'nat', '-F'], capture_output=True)
        subprocess.run(['iptables', '-F'], capture_output=True)
        
        # 2. Включаем форвардинг
        subprocess.run(['sysctl', '-w', 'net.ipv4.ip_forward=1'], capture_output=True)
        
        # 3. Разрешаем установленные соединения
        subprocess.run([
            'iptables', '-A', 'FORWARD',
            '-m', 'state', '--state', 'ESTABLISHED,RELATED',
            '-j', 'ACCEPT'
        ], capture_output=True)
        
        # 4. DNAT: пакеты на шлюз → виртуальному принтеру
        for ip, mac in config.ALLOWED_DEVICES:
            for port in PRINTER_PORTS:
                # ВАЖНО: destination = GATEWAY_IP (шлюз)
                subprocess.run([
                    'iptables', '-t', 'nat', '-A', 'PREROUTING',
                    '-s', ip,
                    '-d', GATEWAY_IP,  # ← ПАКЕТЫ НА ШЛЮЗ!
                    '-p', 'tcp', '--dport', str(port),
                    '-j', 'DNAT', '--to-destination', f'{PRINTER_IP}:{port}'
                ], capture_output=True)
                
                # FORWARD к localhost
                subprocess.run([
                    'iptables', '-A', 'FORWARD',
                    '-s', ip,
                    '-d', PRINTER_IP,
                    '-p', 'tcp', '--dport', str(port),
                    '-j', 'ACCEPT'
                ], capture_output=True)
            
            print(f"✅ {ip} → {GATEWAY_IP} → {PRINTER_IP}")
        
        # 5. Блокируем остальных
        for port in PRINTER_PORTS:
            subprocess.run([
                'iptables', '-A', 'FORWARD',
                '-d', PRINTER_IP,
                '-p', 'tcp', '--dport', str(port),
                '-j', 'DROP'
            ], capture_output=True)
        
        # 6. MASQUERADE
        subprocess.run([
            'iptables', '-t', 'nat', '-A', 'POSTROUTING',
            '-s', PRINTER_IP,
            '-j', 'MASQUERADE'
        ], capture_output=True)
        
        print("✅ Фаервол настроен вручную")
        return True
        
    except Exception as e:
        print(f"❌ Ошибка ручной настройки: {e}")
        return False

def start_web_server_in_background():
    """Запуск веб-сервера в фоновом режиме"""
    global WEB_SERVER_RUNNING, web_thread
    
    if WEB_SERVER_RUNNING:
        return True
    
    try:
        def run_web_server():
            try:
                # Отключаем вывод Flask
                import logging
                log = logging.getLogger('werkzeug')
                log.disabled = True
                
                web_interface.start_web_interface()
            except Exception as e:
                print(f"[WEB] ❌ Ошибка: {e}")
        
        web_thread = threading.Thread(target=run_web_server, daemon=True)
        web_thread.start()
        
        time.sleep(1)
        WEB_SERVER_RUNNING = True
        return True
        
    except Exception as e:
        print(f"[WEB] ❌ Ошибка: {e}")
        return False

def setup_database():
    """Настройка базы данных"""
    for ip, mac in config.ALLOWED_DEVICES:
        database.add_allowed_device(ip, mac)
    
    return True

def check_dependencies():
    """Проверка зависимостей Python"""
    print("[*] Проверка зависимостей...")
    
    dependencies = {
        'scapy': 'Для мониторинга сети',
        'flask': 'Для веб-интерфейса'
    }
    
    missing = []
    
    for dep, desc in dependencies.items():
        try:
            __import__(dep)
            print(f"  ✅ {dep}")
        except ImportError:
            print(f"  ❌ {dep}")
            missing.append(dep)
    
    if missing:
        print(f"\n[!] Установите: pip install " + " ".join(missing))
        return False
    
    return True

def print_menu():
    """Вывод главного меню"""
    print("\n" + "=" * 40)
    print("1. 📡 Реальный мониторинг (sudo)")
    print("2. 🧪 Тестовый режим")
    print("3. 🎮 Только эмулятор")
    print("4. ⚔️  Тест атак (test_suite.py)")
    print("5. 🌐 Проверить фаервол")
    print("6. 🚪 Выход")
    print("=" * 40)

def check_firewall():
    """Проверка правил фаервола"""
    print("\n🔍 ПРОВЕРКА ФАЕРВОЛА")
    
    print("\n📋 DNAT правила (перенаправление):")
    subprocess.run(['iptables', '-t', 'nat', '-L', 'PREROUTING', '-n', '-v'])
    
    print("\n📋 FORWARD правила (пересылка):")
    subprocess.run(['iptables', '-L', 'FORWARD', '-n', '-v'])
    
    print("\n📋 MASQUERADE:")
    subprocess.run(['iptables', '-t', 'nat', '-L', 'POSTROUTING', '-n', '-v'])

def main():
    """Главная функция программы"""
    print("=" * 50)
    print("🖨️  ЗАЩИТА СЕТЕВЫХ ПРИНТЕРОВ")
    print("=" * 50)
    
    # ПЕРВОЕ ДЕЛО - ФАЕРВОЛ!
    setup_firewall()
    
    # Потом остальное
    if not check_dependencies():
        print("[!] Установите зависимости и перезапустите")
        return
    
    setup_database()
    
    print("\n[*] Запуск веб-сервера...")
    if start_web_server_in_background():
        print(f"[*] Веб-интерфейс: http://localhost:5000")
    
    while True:
        print_menu()
        
        try:
            choice = input("\nВыбор (1-6): ").strip()
        except KeyboardInterrupt:
            print("\n\n[*] Выход.")
            break
        
        if choice == "1":
            print("\n" + "!" * 50)
            print("[!] РЕАЛЬНЫЙ МОНИТОРИНГ")
            print("!" * 50 + "\n")
            
            if os.geteuid() != 0:
                print("[!] ❌ Нужен sudo!")
                print("[!] Запустите: sudo python3 main.py")
                continue
            
            # ВМЕСТО 'lo' ИСПОЛЬЗУЙ ПРАВИЛЬНЫЙ ИНТЕРФЕЙС
            interface = "lo"  # ← ТВОЙ Wi-Fi ИНТЕРФЕЙС!
            
            print(f"[*] Мониторинг на интерфейсе '{interface}'")
            print("[*] Для теста в другом терминале:")
            print("[*] sudo python3 send_real_scapy_traffic.py")
            print("[*] Остановка: Ctrl+C\n")
            
            try:
                monitor.start_monitoring(interface=interface, mode="force_real")
            except KeyboardInterrupt:
                print("\n[*] Остановлено")
            
        elif choice == "2":
            print("\n[*] ТЕСТОВЫЙ РЕЖИМ...")
            print("[*] Интерфейс: 'lo'")
            print("[*] Остановка: Ctrl+C\n")
            
            try:
                monitor.start_monitoring(interface="lo", mode="emu")
            except KeyboardInterrupt:
                print("\n[*] Остановлено")
            
        elif choice == "3":
            print("\n[*] ЭМУЛЯТОР ТРАФИКА...")
            print("[*] Остановка: Ctrl+C\n")
            
            try:
                utils_simulator.run_simulator("lo", interval=2)
            except KeyboardInterrupt:
                print("\n[*] Остановлено")
        
        elif choice == "4":
            print("\n[*] ТЕСТ АТАК...")
            
            try:
                # Пробуем импортировать и запустить тесты
                sys.path.append('.')
                from tests.test_suite import TestSuite
                suite = TestSuite()
                suite.run_all_tests()
            except ImportError:
                print("[!] ❌ Файл tests/test_suite.py не найден")
                print("[!] Создайте папку tests/ и поместите туда test_suite.py")
            except Exception as e:
                print(f"[!] ❌ Ошибка: {e}")
        
        elif choice == "5":
            check_firewall()
        
        elif choice == "6":
            print("\n[*] Выход.")
            break
        
        else:
            print("\n[!] Неверный выбор")

if __name__ == "__main__":
    main()