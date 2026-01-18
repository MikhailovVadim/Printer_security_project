# core/monitor.py - ИСПРАВЛЕННАЯ ВЕРСИЯ (работает с force_real)
"""
Мониторинг трафика к принтеру на 127.0.0.1:631
"""

from scapy.all import sniff, IP, TCP, Ether, send
import database
import notification
import config
import threading
import time
import random
import socket
import subprocess

def check_root_permissions():
    """Проверка прав root для мониторинга сети"""
    try:
        s = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(0x0003))
        s.close()
        return True
    except PermissionError:
        return False
    except Exception:
        return False

def setup_iptables_blockchain():
    """Настроить iptables цепочку для блокировки"""
    try:
        print("[IPTABLES] 🔧 Настройка правил...")
        
        # Удаляем старые цепочки если есть
        subprocess.run(['iptables', '-X', 'PRINTER_FILTER'], capture_output=True)
        
        # Создаем новую цепочку
        subprocess.run(['iptables', '-N', 'PRINTER_FILTER'], capture_output=True)
        
        # Логируем и блокируем в цепочке
        subprocess.run([
            'iptables', '-A', 'PRINTER_FILTER',
            '-j', 'LOG', '--log-prefix', '[PRINTER_BLOCK] ', '--log-level', '4'
        ], capture_output=True)
        
        subprocess.run([
            'iptables', '-A', 'PRINTER_FILTER',
            '-j', 'DROP'
        ], capture_output=True)
        
        # Подключаем цепочку в INPUT для localhost
        subprocess.run([
            'iptables', '-I', 'INPUT', '1',
            '-d', '127.0.0.1',
            '-p', 'tcp', '-m', 'multiport', '--dports', '631,9100,515',
            '-j', 'PRINTER_FILTER'
        ], capture_output=True)
        
        print("[IPTABLES] ✅ Правила настроены")
        return True
        
    except Exception as e:
        print(f"[IPTABLES] ❌ Ошибка: {e}")
        return False

def block_ip_in_iptables(ip_address):
    """Добавить IP в iptables блокировку"""
    try:
        # Вставляем правило в НАЧАЛО цепочки (перед логированием)
        subprocess.run([
            'iptables', '-I', 'PRINTER_FILTER', '1',
            '-s', ip_address,
            '-j', 'DROP'
        ], capture_output=True)
        
        print(f"[IPTABLES] 🚫 Заблокирован: {ip_address}")
        return True
        
    except Exception as e:
        print(f"[IPTABLES] ❌ Ошибка блокировки {ip_address}: {e}")
        return False

def emulate_packet_handler():
    """Эмуляция трафика для тестового режима"""
    print("[EMU] 🧪 Запуск эмулятора трафика")
    
    while True:
        event_type = random.choice(['known', 'new', 'attack'])
        
        if event_type == 'known':
            ip = f"192.168.1.{random.randint(100, 120)}"
            mac = ":".join([f"{random.choice(['aa','bb','cc','dd','ee','ff'])}" for _ in range(6)])
            port = random.choice(config.TRACKED_PORTS)
            
            print(f"[EMU] 📡 Разрешенное устройство: {ip} -> порт {port}")
            
            if not database.is_allowed(ip, mac):
                print(f"[EMU] 🆕 (но в известном диапазоне): {ip}")
                notification.send_new_device_notification(ip, mac, port)
                database.log_connection(ip, mac, port, "PENDING_APPROVAL")
            else:
                database.log_connection(ip, mac, port, "ALLOWED_EMU")
        
        elif event_type == 'new':
            ip = f"192.168.1.{random.randint(150, 250)}"
            mac = ":".join([f"{random.randint(0x00, 0xff):02x}" for _ in range(6)])
            port = random.choice(config.TRACKED_PORTS)
            
            print(f"[EMU] 🆕 НОВОЕ УСТРОЙСТВО: {ip} -> порт {port}")
            
            notification.send_new_device_notification(ip, mac, port)
            
            device_id = notification.generate_device_id(ip, mac)
            database.save_pending_device(device_id, ip, mac, port)
            
            from core.auto_blocker import auto_blocker
            auto_blocker.block_new_device(device_id, ip, mac, port)
            
            database.log_connection(ip, mac, port, "PENDING_APPROVAL")
        
        else:
            ip = f"10.0.0.{random.randint(1, 50)}"
            mac = ":".join([f"{random.randint(0x00, 0xff):02x}" for _ in range(6)])
            port = random.choice(config.TRACKED_PORTS)
            
            print(f"[EMU] ⚔️  Атака: {ip} -> порт {port}")
            database.log_connection(ip, mac, port, "ATTACK_DETECTED")
            
            from core.auto_blocker import auto_blocker
            attack_device_id = f"attack_{ip}_{int(time.time())}"
            attack_mac = "attack:mac:addr"
            auto_blocker.block_new_device(attack_device_id, ip, attack_mac, port)
        
        time.sleep(random.uniform(2.0, 5.0))

def packet_handler(packet):
    """Обработчик пакетов БЕЗ DNS ошибок"""
    try:
        if IP in packet and TCP in packet:
            ip_src = packet[IP].src
            ip_dst = packet[IP].dst
            dst_port = packet[TCP].dport
            
            if dst_port in [631, 9100, 515]:
                # 1. Проверяем SecurityManager
                try:
                    from core.security_manager import security
                    is_allowed, reason = security.check_security(ip_src)
                    
                    if not is_allowed:
                        # БЛОКИРОВКА
                        print(f"🚫 {ip_src} ({reason})")
                        
                        security.register_failed_attempt(ip_src)
                        block_ip_in_iptables(ip_src)
                        
                        # RST с IP адресом напрямую
                        try:
                            rst = IP(src=str(ip_dst), dst=str(ip_src))/TCP(
                                sport=dst_port, 
                                dport=packet[TCP].sport,
                                flags="R", 
                                seq=0
                            )
                            send(rst, verbose=0)
                        except:
                            pass
                        return
                    
                except ImportError:
                    pass
                
                # 2. Разрешено - пересылаем
                mac_src = packet[Ether].src if Ether in packet else "unknown"
                if database.is_allowed(ip_src, mac_src):
                    print(f"✅ {ip_src}")
                    
                    # Пересылка БЕЗ DNS - копируем пакет как есть
                    try:
                        # Создаем копию пакета с явными IP
                        new_packet = IP(src=str(ip_src), dst=str(ip_dst))/TCP(
                            sport=packet[TCP].sport,
                            dport=packet[TCP].dport,
                            flags=packet[TCP].flags,
                            seq=packet[TCP].seq,
                            ack=packet[TCP].ack
                        )
                        
                        # Добавляем payload если есть
                        if packet.haslayer(Raw):
                            new_packet = new_packet / packet[Raw].load
                        
                        send(new_packet, verbose=0)
                    except Exception as e:
                        # Тихая ошибка
                        pass
                    
                    database.log_connection(ip_src, mac_src, dst_port, "ALLOWED")
                    return
                
                # 3. Новое устройство
                print(f"🆕 {ip_src}")
                
    except Exception:
        pass
def start_monitoring(interface=None, mode="auto"):
    """Запуск мониторинга сети
    mode: "auto" - автоматически выбирает, "real" - только реальный, "emu" - только эмуляция
    """
    if interface is None:
        interface = "lo"
    
    print(f"[*] Запуск мониторинга на интерфейсе {interface}")
    print(f"[*] Отслеживаем порты: 631, 9100, 515 (принтер)")
    
    # Настраиваем iptables при запуске реального мониторинга
    if mode in ["real", "force_real"]:
        setup_iptables_blockchain()
    
    # ВАЖНОЕ ИСПРАВЛЕНИЕ: Обработка режимов
    if mode == "emu":
        print("[!] 🧪 Режим эмуляции (принудительный)")
        emulate_packet_handler()
        return
    elif mode == "real" or mode == "force_real":
        print("[!] 📡 Режим реального мониторинга (принудительный)")
        # Пропускаем автоматические проверки, идем к реальному мониторингу
        pass
    elif interface == "lo":  # auto mode + lo interface
        print("[!] 🧪 Loopback интерфейс - режим эмуляции")
        emulate_packet_handler()
        return
    
    # Проверка прав (только если не принудительный режим)
    if mode != "force_real":
        has_permissions = check_root_permissions()
        
        if not has_permissions:
            print("[!] 🧪 Нет прав root - режим эмуляции")
            emulate_packet_handler()
            return
    
    # ========== РЕАЛЬНЫЙ МОНИТОРИНГ ==========
    try:
        filter_str = "tcp port 631 or tcp port 9100 or tcp port 515"
        
        print(f"[*] 📡 Начинаем РЕАЛЬНЫЙ мониторинг...")
        print(f"[*] 🎯 Фильтр: {filter_str}")
        print(f"[*] 📍 Интерфейс: {interface}")
        print(f"[*] 👉 Для теста запустите в другом терминале:")
        print(f"[*] 👉 sudo python3 send_real_scapy_traffic.py")
        print(f"[*] ⏸️  Для остановки нажмите Ctrl+C")
        
        # Запускаем сниффинг
        sniff(
            iface=interface, 
            filter=filter_str, 
            prn=packet_handler, 
            store=False
        )
        
    except KeyboardInterrupt:
        print("\n[*] Мониторинг остановлен")
    except PermissionError:
        print("[!] ❌ Ошибка: нужны права root/sudo!")
        print("[!] 💡 Запустите: sudo python3 main.py")
        print("[!] 🧪 Переключение в режим эмуляции...")
        emulate_packet_handler()
    except Exception as e:
        print(f"[!] ❌ Ошибка мониторинга: {e}")
        print("[!] 🧪 Переключение в режим эмуляции...")
        emulate_packet_handler()

def monitor_real_traffic():
    """Проверка доступности принтера"""
    print("[REAL] 🔍 Проверка принтера...")
    
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        sock.connect(("127.0.0.1", 631))
        sock.close()
        print("[REAL] ✅ Принтер доступен на 127.0.0.1:631")
        return True
    except ConnectionRefusedError:
        print("[REAL] ❌ Принтер недоступен")
        return False
    except Exception as e:
        print(f"[REAL] ❌ Ошибка: {e}")
        return False

# Для тестирования
if __name__ == "__main__":
    print("🧪 ТЕСТ МОНИТОРИНГА")
    print("=" * 50)
    print("1. Тест эмуляции (без root)")
    print("2. Тест подключения к принтеру")
    print("3. Реальный мониторинг (с send_real_scapy_traffic.py)")
    print("=" * 50)
    
    choice = input("Выберите тест (1-3): ")
    
    if choice == "1":
        emulate_packet_handler()
    elif choice == "2":
        monitor_real_traffic()
    else:
        start_monitoring(mode="force_real")