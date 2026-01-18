# web/web_functions.py - ТОЛЬКО КОНСОЛЬНЫЕ ФУНКЦИИ
"""
Консольный менеджер для управления системой
"""

import sqlite3
from datetime import datetime
import config
import database

def show_pending_devices():
    """Показать ожидающие устройства"""
    devices = database.get_all_pending_devices()
    
    if not devices:
        print("\n📭 Нет ожидающих устройств")
        return
    
    print(f"\n⏳ Ожидающие устройства ({len(devices)}):")
    print("-" * 70)
    
    for i, device in enumerate(devices, 1):
        device_id, ip, mac, port, detected_time, status = device
        print(f"{i}. ID: {device_id}")
        print(f"   IP: {ip}, MAC: {mac}")
        print(f"   Порт: {port}, Время: {detected_time}")
        print("-" * 70)
    
    return devices

def show_allowed_devices():
    """Показать белый список"""
    devices = database.get_allowed_devices()
    
    if not devices:
        print("\n📭 Белый список пуст")
        return
    
    print(f"\n✅ Белый список ({len(devices)} устройств):")
    print("-" * 70)
    
    for i, (ip, mac) in enumerate(devices, 1):
        print(f"{i}. IP: {ip}")
        print(f"   MAC: {mac}")
        print("-" * 70)

def show_recent_logs(limit=20):
    """Показать последние логи"""
    conn = sqlite3.connect(config.DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT timestamp, ip, mac, port, action 
        FROM connection_log 
        ORDER BY timestamp DESC 
        LIMIT ?
    """, (limit,))
    
    logs = cursor.fetchall()
    conn.close()
    
    if not logs:
        print("\n📭 Логи отсутствуют")
        return
    
    print(f"\n📝 Последние {len(logs)} записей:")
    print("-" * 90)
    
    for i, log in enumerate(logs, 1):
        timestamp, ip, mac, port, action = log
        print(f"{i}. [{timestamp}]")
        print(f"   IP: {ip}, MAC: {mac}")
        print(f"   Порт: {port}, Действие: {action}")
        print("-" * 90)

def show_statistics():
    """Показать статистику"""
    conn = sqlite3.connect(config.DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM allowed_devices")
    allowed = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM pending_devices WHERE status='pending'")
    pending = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM connection_log")
    total_logs = cursor.fetchone()[0]
    
    # Сегодняшние логи
    today = datetime.now().strftime('%Y-%m-%d')
    cursor.execute("SELECT COUNT(*) FROM connection_log WHERE timestamp LIKE ?", 
                  (f"{today}%",))
    today_logs = cursor.fetchone()[0]
    
    conn.close()
    
    print("\n" + "=" * 40)
    print("📊 СТАТИСТИКА СИСТЕМЫ")
    print("=" * 40)
    print(f"✅ Разрешённых устройств: {allowed}")
    print(f"⏳ Ожидающих устройств: {pending}")
    print(f"📝 Всего записей в логе: {total_logs}")
    print(f"📅 Записей сегодня: {today_logs}")
    print("=" * 40)

def approve_device_interactive():
    """Интерактивное одобрение устройства"""
    devices = database.get_all_pending_devices()
    
    if not devices:
        print("\n📭 Нет ожидающих устройств")
        return
    
    print("\nВыберите устройство для одобрения:")
    for i, device in enumerate(devices, 1):
        _, ip, mac, _, detected_time, _ = device
        print(f"{i}. {ip} ({mac}) - {detected_time}")
    
    try:
        choice = int(input("\nНомер устройства: "))
        if 1 <= choice <= len(devices):
            device_id = devices[choice-1][0]
            device = database.get_pending_device(device_id)
            
            if device:
                _, ip, mac, port, _, _ = device
                database.add_allowed_device(ip, mac)
                database.update_pending_device_status(device_id, 'approved')
                database.log_connection(ip, mac, port, "APPROVED_CONSOLE")
                print(f"\n✅ Устройство {ip} одобрено!")
            else:
                print("\n❌ Устройство не найдено")
        else:
            print("\n❌ Неверный номер")
    except (ValueError, IndexError):
        print("\n❌ Неверный ввод")

def reject_device_interactive():
    """Интерактивное отклонение устройства"""
    devices = database.get_all_pending_devices()
    
    if not devices:
        print("\n📭 Нет ожидающих устройств")
        return
    
    print("\nВыберите устройство для отклонения:")
    for i, device in enumerate(devices, 1):
        _, ip, mac, _, detected_time, _ = device
        print(f"{i}. {ip} ({mac}) - {detected_time}")
    
    try:
        choice = int(input("\nНомер устройства: "))
        if 1 <= choice <= len(devices):
            device_id = devices[choice-1][0]
            device = database.get_pending_device(device_id)
            
            if device:
                _, ip, mac, port, _, _ = device
                database.update_pending_device_status(device_id, 'rejected')
                database.log_connection(ip, mac, port, "REJECTED_CONSOLE")
                print(f"\n❌ Устройство {ip} отклонено!")
            else:
                print("\n❌ Устройство не найдено")
        else:
            print("\n❌ Неверный номер")
    except (ValueError, IndexError):
        print("\n❌ Неверный ввод")

def add_to_whitelist_manual():
    """Добавить устройство в белый список вручную"""
    print("\n➕ Добавление устройства в белый список")
    
    ip = input("IP адрес: ").strip()
    mac = input("MAC адрес: ").strip()
    
    if not ip or not mac:
        print("\n❌ IP и MAC адреса обязательны")
        return
    
    if database.is_allowed(ip, mac):
        print("\n⚠️ Устройство уже в белом списке")
        return
    
    try:
        database.add_allowed_device(ip, mac)
        database.log_connection(ip, mac, 0, "ADDED_MANUALLY")
        print(f"\n✅ Устройство {ip} добавлено в белый список!")
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")

def remove_from_whitelist_interactive():
    """Удалить устройство из белого списка"""
    devices = database.get_allowed_devices()
    
    if not devices:
        print("\n📭 Белый список пуст")
        return
    
    print("\nВыберите устройство для удаления:")
    for i, (ip, mac) in enumerate(devices, 1):
        print(f"{i}. {ip} ({mac})")
    
    try:
        choice = int(input("\nНомер устройства: "))
        if 1 <= choice <= len(devices):
            ip_to_remove = devices[choice-1][0]
            
            conn = sqlite3.connect(config.DB_NAME)
            cursor = conn.cursor()
            cursor.execute("DELETE FROM allowed_devices WHERE ip = ?", (ip_to_remove,))
            conn.commit()
            conn.close()
            
            database.log_connection(ip_to_remove, "", 0, "REMOVED_FROM_WHITELIST")
            print(f"\n🗑️ Устройство {ip_to_remove} удалено из белого списка!")
        else:
            print("\n❌ Неверный номер")
    except (ValueError, IndexError):
        print("\n❌ Неверный ввод")

def show_menu():
    """Главное меню консольного менеджера"""
    while True:
        print("\n" + "=" * 50)
        print("🖨️  КОНСОЛЬНЫЙ МЕНЕДЖЕР ПРИНТЕРОВ")
        print("=" * 50)
        print("1. 📋 Показать ожидающие устройства")
        print("2. ✅ Показать белый список")
        print("3. 📊 Показать статистику")
        print("4. 📝 Показать последние логи")
        print("5. 👍 Одобрить устройство")
        print("6. 👎 Отклонить устройство")
        print("7. ➕ Добавить в белый список")
        print("8. 🗑️ Удалить из белого списка")
        print("9. 🚪 Выход")
        print("=" * 50)
        
        try:
            choice = input("\nВыберите действие (1-9): ").strip()
        except KeyboardInterrupt:
            print("\n\n🚪 Выход из программы")
            break
        
        if choice == "1":
            show_pending_devices()
        elif choice == "2":
            show_allowed_devices()
        elif choice == "3":
            show_statistics()
        elif choice == "4":
            limit = input("Сколько записей показать? (по умолчанию 20): ").strip()
            limit = int(limit) if limit.isdigit() else 20
            show_recent_logs(limit)
        elif choice == "5":
            approve_device_interactive()
        elif choice == "6":
            reject_device_interactive()
        elif choice == "7":
            add_to_whitelist_manual()
        elif choice == "8":
            remove_from_whitelist_interactive()
        elif choice == "9":
            print("\n🚪 Выход из программы")
            break
        else:
            print("\n❌ Неверный выбор. Попробуйте снова.")

if __name__ == "__main__":
    show_menu()