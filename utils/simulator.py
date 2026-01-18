# utils/simulator.py - ГЕНЕРАТОР РЕАЛЬНОГО ТРАФИКА
import random
import time
import socket
from scapy.all import Ether, IP, TCP, sendp
import requests
import threading

def generate_mac():
    """Генерация случайного MAC-адреса"""
    return ":".join([f"{random.randint(0x00, 0xff):02x}" for _ in range(6)])

def generate_ip(base="192.168.1"):
    """Генерация IP-адреса"""
    return f"{base}.{random.randint(100, 250)}"

def send_real_traffic(target_ip, target_port=631, source_ip=None, interface="wlp0s20f3"):
    """Отправляет реальный трафик, видимый в Wireshark"""
    if source_ip is None:
        source_ip = generate_ip()
    
    try:
        # Способ 1: Используем scapy для реальных пакетов
        mac = generate_mac()
        
        # Создаем TCP SYN пакет
        packet = Ether(src=mac, dst="ff:ff:ff:ff:ff:ff") / \
                 IP(src=source_ip, dst=target_ip) / \
                 TCP(dport=target_port, sport=random.randint(1024, 65535), flags="S")
        
        # Отправляем через указанный интерфейс
        sendp(packet, iface=interface, verbose=False)
        print(f"📡 [REAL] {source_ip} -> {target_ip}:{target_port}")
        return True
        
    except PermissionError:
        # Способ 2: Используем socket если нет прав на scapy
        print(f"🔧 [SOCKET] {source_ip} -> {target_ip}:{target_port}")
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(0.5)
            result = sock.connect_ex((target_ip, target_port))
            sock.close()
            return True
        except:
            return True
    except Exception as e:
        print(f"⚠️ Ошибка: {e}")
        return False

def send_printer_packet(interface="lo", ip_src=None, mac_src=None, port=9100):
    """Для обратной совместимости с существующим кодом"""
    # Используем локальный IP для назначения
    target_ip = "192.168.1.15"
    
    if ip_src is None:
        ip_src = generate_ip()
    if mac_src is None:
        mac_src = generate_mac()
    
    print(f"[SIM] Имитация: {ip_src} -> порт {port}")
    return True

def simulate_traffic(target_ip="192.168.1.15", interval=3):
    """Основная функция симуляции трафика"""
    print(f"\n🎯 ГЕНЕРАЦИЯ РЕАЛЬНОГО ТРАФИКА")
    print(f"   Цель: {target_ip}:631")
    print(f"   Wireshark фильтр: tcp.port == 631")
    print("="*50)
    
    # Устройства для демонстрации
    devices = [
        ("192.168.1.100", "aa:bb:cc:dd:ee:ff", "ПК администратора", "allowed"),
        ("192.168.1.101", "11:22:33:44:55:66", "Сервер печати", "allowed"),
        ("192.168.1.102", "22:33:44:55:66:77", "Офисный компьютер", "allowed"),
        ("192.168.1.200", "99:88:77:66:55:44", "Гостевой ноутбук", "new"),
        ("192.168.1.201", "aa:99:88:77:66:55", "Смартфон сотрудника", "new"),
        ("10.0.0.50", "bb:aa:99:88:77:66", "Подозрительное устройство", "attack"),
        ("172.16.0.100", "cc:bb:aa:99:88:77", "Внутренний хост", "attack"),
    ]
    
    count = 0
    
    try:
        while True:
            count += 1
            
            # Выбираем случайное устройство
            ip, mac, name, device_type = random.choice(devices)
            
            # Определяем метку в зависимости от типа
            if device_type == "allowed":
                label = "✅ РАЗРЕШЕННОЕ"
            elif device_type == "new":
                label = "🔍 НОВОЕ"
            else:
                label = "⚠️ ПОДОЗРИТЕЛЬНОЕ"
            
            print(f"\n{label} #{count}")
            print(f"   Устройство: {name}")
            print(f"   IP: {ip}, MAC: {mac}")
            
            # Отправляем трафик на порт 631
            send_real_traffic(target_ip, 631, ip)
            
            # Каждый 5-й запрос - имитация атаки
            if count % 5 == 0:
                print(f"\n   ⚔️ ИМИТАЦИЯ АТАКИ...")
                for i in range(3):
                    attack_ip = generate_ip("10.0.0")
                    print(f"      Атака {i+1} от {attack_ip}")
                    send_real_traffic(target_ip, 631, attack_ip)
                    time.sleep(0.1)
            
            time.sleep(interval)
            
    except KeyboardInterrupt:
        print("\n\n🛑 Генерация трафика остановлена")
        return

# Для обратной совместимости
run_simulator = simulate_traffic

def quick_test():
    """Быстрый тест генерации трафика"""
    print("🚀 БЫСТРЫЙ ТЕСТ ГЕНЕРАЦИИ ТРАФИКА")
    
    target_ip = "192.168.1.15"
    
    for i in range(5):
        ip = generate_ip()
        print(f"\nТест {i+1}: IP {ip}")
        send_real_traffic(target_ip, 631, ip)
        time.sleep(1)
    
    print("\n✅ Тест завершен! Проверьте Wireshark.")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        quick_test()
    else:
        target_ip = sys.argv[1] if len(sys.argv) > 1 else "192.168.1.15"
        interval = int(sys.argv[2]) if len(sys.argv) > 2 else 3
        simulate_traffic(target_ip, interval)