# run.py - УЛУЧШЕННАЯ ВЕРСИЯ
import sys
import os

print("[SYSTEM] Настройка путей импорта...")

# Получаем корневую папку
project_root = os.path.dirname(os.path.abspath(__file__))

# Добавляем ВСЕ возможные пути
paths_to_add = [
    project_root,  # корень
    os.path.join(project_root, 'core'),
    os.path.join(project_root, 'demo'), 
    os.path.join(project_root, 'web'),
    os.path.join(project_root, 'utils'),
    os.path.join(project_root, 'tests'),
]

for path in paths_to_add:
    if os.path.exists(path):
        sys.path.insert(0, path)
        print(f"  ✅ Добавлен путь: {path}")

print(f"[SYSTEM] Всего путей: {len(sys.path)}")
print(f"[SYSTEM] Запуск системы...\n")

# Теперь импортируем main
try:
    import main
    main.main()
except ImportError as e:
    print(f"❌ Ошибка импорта: {e}")
    print("\n📋 Проверьте:")
    print("1. Файл main.py в корневой папке")
    print("2. Файл core/virtual_firewall.py существует")
    print("3. В core/security_manager.py импорт virtual_firewall")
    import traceback
    traceback.print_exc()