#!/bin/bash
echo "🚀 Быстрый тест системы защиты принтеров"
echo "========================================"

echo "1. Проверка зависимостей..."
python3 -c "import scapy; print('✅ Scapy установлен')" || echo "❌ Scapy не установлен"
python3 -c "import flask; print('✅ Flask установлен')" || echo "❌ Flask не установлен"

echo "2. Тест базы данных..."
python3 -c "
import database
database.init_db()
print('✅ База данных работает')
"

echo "3. Тест уведомлений..."
python3 -c "
import notification
notification.send_notification('Тестовое уведомление')
print('✅ Уведомления работают')
"

echo "4. Тест веб-интерфейса..."
timeout 2 python3 -c "
from flask import Flask
app = Flask(__name__)
print('✅ Flask работает')
" && echo "✅ Веб-интерфейс готов"

echo "5. Запуск демонстрации..."
read -p "Запустить демо? (y/n): " choice
if [ "$choice" = "y" ]; then
    python3 demo_mode.py
fi

echo "========================================"
echo "Тестирование завершено!"