"""
Запуск тестового SMTP сервера для отладки email
"""

import sys
import subprocess
import os

print("🚀 ЗАПУСК ТЕСТОВОГО SMTP СЕРВЕРА")
print("=" * 50)
print("Сервер будет показывать все отправленные письма в консоли")
print("Порт: 1025")
print("Хост: localhost")
print("=" * 50)
print("\n📧 ОЖИДАЕМЫЙ ВЫВОД ПИСЕМ:")
print("---------- НАЧАЛО ПИСЬМА ----------")
print("От: printer-security@localhost")
print("Кому: admin@localhost")
print("Тема: 🚨 Принтер: новое устройство ...")
print("Ссылки для разрешения/блокировки")
print("----------- КОНЕЦ ПИСЬМА -----------")
print("=" * 50)
print("\nНажмите Ctrl+C для остановки\n")

try:
    # Запускаем встроенный SMTP сервер Python
    os.system("python -m smtpd -c DebuggingServer -n localhost:1025")
except KeyboardInterrupt:
    print("\n🛑 SMTP сервер остановлен")
except Exception as e:
    print(f"❌ Ошибка запуска SMTP: {e}")
    print("\n💡 Альтернативные команды:")
    print("1. python -m smtpd -n localhost:1025")
    print("2. python -m aiosmtpd -n -l localhost:1025")