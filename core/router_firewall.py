#!/usr/bin/env python3
# router_firewall.py - С АРГУМЕНТАМИ КОМАНДНОЙ СТРОКИ

import subprocess
import sys
import os

def setup_printer_firewall():
    """Настройка фаервола для принтера - ОСНОВНАЯ ФУНКЦИЯ"""
    # ... ваш существующий код до if __name__ == "__main__" ...
    
def add_allowed_ip(ip_address):
    """Добавить IP в правила"""
    if os.geteuid() != 0:
        print("❌ Требуются права sudo!")
        return False
    
    PRINTER_IP = "127.0.0.1"
    ports = [9100, 515, 631]
    
    print(f"\n➕ Добавление IP {ip_address}...")
    
    for port in ports:
        # 1. Добавляем DNAT правило
        subprocess.run([
            'iptables', '-t', 'nat', '-A', 'PREROUTING',
            '-s', ip_address,
            '-p', 'tcp', '--dport', str(port),
            '-j', 'DNAT', '--to-destination', f'{PRINTER_IP}:{port}'
        ], capture_output=True)
        
        # 2. Добавляем FORWARD правило
        subprocess.run([
            'iptables', '-A', 'FORWARD',
            '-s', ip_address,
            '-d', PRINTER_IP,
            '-p', 'tcp', '--dport', str(port),
            '-j', 'ACCEPT'
        ], capture_output=True)
    
    print(f"✅ IP {ip_address} добавлен")
    return True

def block_ip(ip_address):
    """Блокировать IP"""
    if os.geteuid() != 0:
        print("❌ Требуются права sudo!")
        return False
    
    print(f"\n🚫 Блокировка IP {ip_address}...")
    
    PRINTER_IP = "127.0.0.1"
    ports = [9100, 515, 631]
    
    for port in ports:
        # Удаляем DNAT правило
        subprocess.run([
            'iptables', '-t', 'nat', '-D', 'PREROUTING',
            '-s', ip_address,
            '-p', 'tcp', '--dport', str(port),
            '-j', 'DNAT', '--to-destination', f'{PRINTER_IP}:{port}'
        ], capture_output=True)
        
        # Удаляем FORWARD правило
        subprocess.run([
            'iptables', '-D', 'FORWARD',
            '-s', ip_address,
            '-d', PRINTER_IP,
            '-p', 'tcp', '--dport', str(port),
            '-j', 'ACCEPT'
        ], capture_output=True)
    
    print(f"✅ IP {ip_address} заблокирован")
    return True

def check_firewall():
    """Проверить правила"""
    print("\n📋 ПРОВЕРКА ПРАВИЛ ФАЕРВОЛА")
    print("="*50)
    
    print("\n1. PREROUTING (DNAT правила):")
    subprocess.run(['iptables', '-t', 'nat', '-L', 'PREROUTING', '-n', '--line-numbers'])
    
    print("\n2. FORWARD правила:")
    subprocess.run(['iptables', '-L', 'FORWARD', '-n', '--line-numbers'])
    
    print("\n3. POSTROUTING (MASQUERADE):")
    subprocess.run(['iptables', '-t', 'nat', '-L', 'POSTROUTING', '-n', '--line-numbers'])
    
    return True

def clear_firewall():
    """Очистить все правила"""
    print("\n🧹 Очистка правил фаервола...")
    
    # Очищаем таблицы
    subprocess.run(['iptables', '-t', 'nat', '-F'], capture_output=True)
    subprocess.run(['iptables', '-F'], capture_output=True)
    
    # Сбрасываем политики
    subprocess.run(['iptables', '-P', 'INPUT', 'ACCEPT'], capture_output=True)
    subprocess.run(['iptables', '-P', 'FORWARD', 'ACCEPT'], capture_output=True)
    subprocess.run(['iptables', '-P', 'OUTPUT', 'ACCEPT'], capture_output=True)
    
    print("✅ Все правила очищены")
    return True

if __name__ == "__main__":
    # ПАРСИНГ АРГУМЕНТОВ КОМАНДНОЙ СТРОКИ
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "--setup":
            setup_printer_firewall()
        elif command == "--add" and len(sys.argv) > 2:
            add_allowed_ip(sys.argv[2])
        elif command == "--block" and len(sys.argv) > 2:
            block_ip(sys.argv[2])
        elif command == "--check":
            check_firewall()
        elif command == "--clear":
            clear_firewall()
        elif command == "--help":
            print("""
Использование:
  sudo python3 router_firewall.py --setup     # Настроить фаервол
  sudo python3 router_firewall.py --add IP    # Добавить разрешенный IP
  sudo python3 router_firewall.py --block IP  # Заблокировать IP
  sudo python3 router_firewall.py --check     # Показать правила
  sudo python3 router_firewall.py --clear     # Очистить все правила
  sudo python3 router_firewall.py --help      # Эта справка
            """)
        else:
            print(f"❌ Неизвестная команда: {command}")
            print("💡 Используйте --help для справки")
    else:
        # По умолчанию запускаем настройку
        setup_printer_firewall()