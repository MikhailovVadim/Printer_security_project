# demo/demo_environment.py - ИСПРАВЛЕННАЯ ВЕРСИЯ
"""
Полная виртуальная демонстрационная среда
"""

import threading
import time
import subprocess
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

class DemoEnvironment:
    """Управление виртуальной демонстрацией"""
    
    def __init__(self):
        self.components = {}
        self.running = False
        
    def start_full_demo(self):
        """Запуск полной демонстрации"""
        print("\n" + "=" * 70)
        print("🚀 VIRTUAL DEMONSTRATION OF PRINTER SECURITY SYSTEM")
        print("=" * 70)
        print("Starting all system components...")
        
        # 1. Запускаем виртуальный принтер
        print("\n1. 🖨️  Starting virtual printer...")
        from demo import virtual_printer
        virtual_printer.virtual_printer.start()
        time.sleep(2)
        
        # 2. Запускаем атакующие скрипты в отдельном потоке
        print("\n2. ⚔️  Starting demonstration attacks...")
        self.components['attacks'] = threading.Thread(
            target=self._run_demo_attacks,
            daemon=True
        )
        self.components['attacks'].start()
        
        self.running = True
        
        # 3. Показываем информацию
        print("\n" + "=" * 70)
        print("🎮 DEMONSTRATION STARTED")
        print("=" * 70)
        print("\n🌐 Open in browser:")
        print("   Security System: http://localhost:5000")
        print("   Virtual Printer: http://localhost:8080")
        print("\n📡 Now system will emulate:")
        print("   - Normal printing")
        print("   - New device detection")
        print("   - Printer attacks")
        print("   - Threat blocking")
        print("\n" + "=" * 70)
        
        # Держим демо активным
        try:
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop()
    
    def _run_demo_attacks(self):
        """Запуск демонстрационных атак"""
        attacks = [
            ("Normal printing", self._normal_print),
            ("Unknown device", self._unknown_device),
            ("Port scanning", self._port_scan),
            ("DoS attack", self._dos_attack),
            ("Hacking attempt", self._hacking_attempt),
        ]
        
        cycle = 0
        while self.running:
            print(f"\n[CYCLE {cycle + 1}] Demonstrating scenarios...")
            
            for attack_name, attack_func in attacks:
                if not self.running:
                    break
                    
                print(f"\n   🚀 Scenario: {attack_name}")
                attack_func()
                time.sleep(3)
            
            cycle += 1
            if cycle >= 2:  # Показать 2 цикла
                print("\n✅ Demonstration completed. System running in background.")
                break
    
    def _normal_print(self):
        """Нормальная печать с разрешенного устройства"""
        print("   📄 Sending test document to print...")
        try:
            import socket
            s = socket.socket()
            s.connect(('localhost', 9100))
            s.send(b'=== TEST DOCUMENT ===\n')
            s.send(b'Date: ' + time.strftime("%Y-%m-%d %H:%M:%S").encode() + b'\n')
            s.send(b'From: Allowed device (Admin PC)\n')
            s.send(b'Status: [OK] Print allowed by system\n')
            s.close()
            print("   ✅ Document sent (simulation)")
        except:
            print("   ⚠️  Simulation of document sending")
    
    def _unknown_device(self):
        """Попытка печати с неизвестного устройства"""
        print("   🤔 Unknown device trying to print...")
        try:
            import socket
            s = socket.socket()
            s.settimeout(2)
            s.connect(('localhost', 9100))
            s.send(b'Print attempt from new laptop in network\n')
            s.close()
            print("   ⚠️  System detected new device")
        except:
            print("   ⚠️  Simulation of new device")
    
    def _port_scan(self):
        """Сканирование портов принтера"""
        print("   🔍 Attacker scanning ports...")
        
        ports_to_check = [9100, 515, 631, 80, 443, 21, 22, 23]
        
        for port in ports_to_check:
            try:
                import socket
                s = socket.socket()
                s.settimeout(0.3)
                result = s.connect_ex(('localhost', port))
                if result == 0:
                    print(f"   📡 Port {port}: OPEN")
                else:
                    print(f"   📡 Port {port}: closed/filtered")
                s.close()
            except:
                print(f"   📡 Port {port}: check error")
            time.sleep(0.2)
    
    def _dos_attack(self):
        """DoS атака на принтер"""
        print("   💥 DoS attack on port 9100...")
        for i in range(5):
            print(f"   📦 Sending packet {i+1}/5")
            time.sleep(0.3)
        print("   🛡️  Security system blocking attack")
    
    def _hacking_attempt(self):
        """Попытка отправки вредоносного кода"""
        print("   🐛 Attempting PostScript code injection...")
        print("   ⚠️  Suspicious PostScript code detected")
        print("   🛡️  System blocking execution")
    
    def stop(self):
        """Остановка демонстрации"""
        self.running = False
        print("\n🛑 Stopping demonstration...")
        
        # Останавливаем виртуальный принтер
        from demo import virtual_printer
        virtual_printer.virtual_printer.stop()
        
        print("✅ Demonstration completed")
        print("=" * 70)

def start_demo():
    """Функция для запуска демо из main.py"""
    demo = DemoEnvironment()
    demo.start_full_demo()

if __name__ == "__main__":
    start_demo()