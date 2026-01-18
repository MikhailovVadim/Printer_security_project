# demo/demo_launcher.py
"""
Простой запуск демонстрации одним кликом
"""

import os
import sys
import threading
import time

def check_dependencies():
    """Проверка зависимостей"""
    print("🔍 Проверка зависимостей...")
    
    try:
        import flask
        import scapy
        print("✅ Flask и Scapy установлены")
        return True
    except ImportError as e:
        print(f"❌ Отсутствует: {e}")
        print("\n📦 Установите зависимости:")
        print("   pip install flask scapy")
        return False

def launch_demo():
    """Запуск демонстрации"""
    print("\n" + "="*60)
    print("🖨️  ЗАПУСК ВИРТУАЛЬНОЙ ДЕМОНСТРАЦИИ")
    print("="*60)
    
    if not check_dependencies():
        return
    
    print("\n🚀 Запускаем компоненты системы...")
    
    # Импортируем здесь, чтобы избежать циклических импортов
    import subprocess
    import webbrowser
    
    processes = []
    
    try:
        # 1. Запускаем виртуальный принтер
        print("\n[1/3] 🖨️  Запуск виртуального принтера...")
        from demo.virtual_printer import virtual_printer
        printer_thread = threading.Thread(
            target=virtual_printer.start,
            daemon=True
        )
        printer_thread.start()
        time.sleep(2)
        
        # 2. Запускаем систему защиты
        print("[2/3] 🛡️  Запуск системы защиты...")
        # Запускаем main.py в отдельном потоке
        import main
        security_thread = threading.Thread(
            target=lambda: main.main(),
            daemon=True
        )
        security_thread.start()
        time.sleep(3)
        
        # 3. Открываем веб-интерфейсы
        print("[3/3] 🌐 Открытие веб-интерфейсов...")
        
        urls = [
            ("Система защиты", "http://localhost:5000"),
            ("Статус системы", "http://localhost:5000/stats"),
            ("Логи подключений", "http://localhost:5000/logs"),
        ]
        
        for name, url in urls:
            print(f"   🌐 {name}: {url}")
            try:
                webbrowser.open(url)
            except:
                pass
            time.sleep(1)
        
        print("\n" + "="*60)
        print("🎉 ДЕМОНСТРАЦИЯ ЗАПУЩЕНА!")
        print("="*60)
        
        print("\n📋 Что теперь можно сделать:")
        print("   1. Откройте http://localhost:5000 - система защиты")
        print("   2. Запустите тестовую атаку: python demo/test_attack.py")
        print("   3. Посмотрите логи в веб-интерфейсе")
        print("   4. Нажмите Ctrl+C для остановки")
        
        print("\n⚔️  Автоматические тесты запустятся через 5 секунд...")
        time.sleep(5)
        
        # Запускаем тестовые атаки
        print("\n" + "="*60)
        print("🧪 ЗАПУСК АВТОМАТИЧЕСКИХ ТЕСТОВ")
        print("="*60)
        
        from demo.test_attack import run_all_tests
        run_all_tests()
        
        # Держим программу активной
        print("\n🔄 Демонстрация продолжается в фоне...")
        print("Нажмите Ctrl+C для остановки")
        
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n\n🛑 Остановка демонстрации...")
        
        # Останавливаем принтер
        from demo.virtual_printer import virtual_printer
        virtual_printer.stop()
        
        print("✅ Демонстрация завершена")
    except Exception as e:
        print(f"\n❌ Ошибка при запуске демо: {e}")
        import traceback
        traceback.print_exc()

def quick_demo():
    """Быстрая демонстрация (без веб-интерфейса)"""
    print("\n⚡ БЫСТРАЯ ДЕМОНСТРАЦИЯ")
    print("-" * 40)
    
    # Запускаем только принтер и тесты
    from demo.virtual_printer import virtual_printer
    from demo.test_attack import run_all_tests
    
    print("Запуск виртуального принтера...")
    virtual_printer.start()
    time.sleep(2)
    
    print("\nЗапуск тестовых атак...")
    run_all_tests()
    
    print("\n✅ Демонстрация завершена")
    virtual_printer.stop()

if __name__ == "__main__":
    # Можно запустить как полную демонстрацию, так и быструю
    if len(sys.argv) > 1 and sys.argv[1] == "--quick":
        quick_demo()
    else:
        launch_demo()