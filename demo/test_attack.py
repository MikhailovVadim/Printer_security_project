# demo/test_attack.py
"""
Тестовые атаки для демонстрации работы системы
"""

import socket
import time
import random

def test_normal_print():
    """Тестовая нормальная печать"""
    print("📄 Тест 1: Нормальная печать...")
    try:
        s = socket.socket()
        s.connect(('localhost', 9100))
        s.send(b'This is a test document for printing.\n')
        s.close()
        print("   ✅ Успешно отправлено")
        return True
    except Exception as e:
        print(f"   ❌ Ошибка: {e}")
        return False

def test_port_scan():
    """Сканирование портов"""
    print("\n🔍 Тест 2: Сканирование портов...")
    ports = [9100, 515, 631, 80, 443, 21, 22, 23]
    results = []
    
    for port in ports:
        s = socket.socket()
        s.settimeout(0.3)
        try:
            s.connect(('localhost', port))
            print(f"   📡 Порт {port}: ОТКРЫТ")
            results.append((port, "OPEN"))
            s.close()
        except:
            print(f"   📡 Порт {port}: закрыт/фильтруется")
            results.append((port, "CLOSED"))
        time.sleep(0.1)
    
    return results

def test_dos_attack():
    """DoS атака"""
    print("\n💥 Тест 3: DoS атака (5 быстрых запросов)...")
    
    sent = 0
    for i in range(5):
        try:
            s = socket.socket()
            s.settimeout(0.1)
            s.connect(('localhost', 9100))
            s.send(b'DOS attack packet\n')
            s.close()
            sent += 1
            print(f"   📦 Пакет {i+1} отправлен")
        except:
            print(f"   ⚠️  Пакет {i+1} заблокирован")
        time.sleep(0.05)
    
    print(f"   📊 Итого отправлено: {sent}/5 пакетов")
    return sent

def test_malicious_code():
    """Отправка вредоносного кода"""
    print("\n🐛 Тест 4: Отправка PostScript кода...")
    
    malicious = """%!PS-Adobe
<</PageSize [595 842]>> setpagedevice
/Courier findfont 20 scalefont setfont
100 700 moveto
(ATTEMPTED HACK!) show
showpage
"""
    
    try:
        s = socket.socket()
        s.connect(('localhost', 9100))
        s.send(malicious.encode())
        s.close()
        print("   ⚠️  Вредоносный код отправлен")
        return True
    except Exception as e:
        print(f"   ❌ Ошибка: {e}")
        return False

def test_multiple_devices():
    """Имитация нескольких устройств"""
    print("\n📱 Тест 5: Множественные устройства...")
    
    devices = [
        ("192.168.1.100", "ПК администратора"),
        ("192.168.1.150", "Ноутбук гостя"),
        ("10.0.0.50", "Внешний злоумышленник"),
    ]
    
    results = []
    for ip, name in devices:
        print(f"   👤 {name} ({ip}) пытается печатать...")
        
        # Имитируем попытку печати
        try:
            s = socket.socket()
            s.settimeout(1)
            s.connect(('localhost', 9100))
            s.send(f'Print from {name}\n'.encode())
            s.close()
            result = "ALLOWED"
            print(f"      ✅ Разрешено")
        except:
            result = "BLOCKED"
            print(f"      ❌ Заблокировано")
        
        results.append((name, ip, result))
        time.sleep(0.5)
    
    return results

def run_all_tests():
    """Запуск всех тестов"""
    print("=" * 60)
    print("⚔️  ТЕСТИРОВАНИЕ СИСТЕМЫ ЗАЩИТЫ ПРИНТЕРОВ")
    print("=" * 60)
    
    results = {
        'normal_print': test_normal_print(),
        'port_scan': test_port_scan(),
        'dos_attack': test_dos_attack(),
        'malicious_code': test_malicious_code(),
        'multiple_devices': test_multiple_devices()
    }
    
    print("\n" + "=" * 60)
    print("📊 СВОДКА РЕЗУЛЬТАТОВ")
    print("=" * 60)
    
    if results['normal_print']:
        print("✅ Нормальная печать: работает")
    else:
        print("❌ Нормальная печать: не работает")
    
    open_ports = [p for p, status in results['port_scan'] if status == "OPEN"]
    print(f"🔍 Открытые порты: {open_ports}")
    
    print(f"💥 DoS атака: отправлено {results['dos_attack']}/5 пакетов")
    
    print("\n📱 Результаты устройств:")
    for name, ip, status in results['multiple_devices']:
        print(f"   {name}: {status}")
    
    print("\n" + "=" * 60)
    print("✅ ТЕСТИРОВАНИЕ ЗАВЕРШЕНО")
    print("=" * 60)
    
    print("\n📊 Проверьте:")
    print("   1. Веб-интерфейс системы: http://localhost:5000")
    print("   2. Логи подключений")
    print("   3. Заблокированные IP адреса")
    
    return results

if __name__ == "__main__":
    run_all_tests()