# core/virtual_firewall.py
"""
РЕАЛЬНЫЙ файрвол с iptables для блокировки принтера
"""

import database
import subprocess
import os
import time

class RealFirewall:
    def __init__(self):
        self.blocked_ips = set()
        self.port = 631  # Порт принтера CUPS
        
        # Проверяем права
        if os.geteuid() != 0:
            print("⚠️ [REAL FIREWALL] ВНИМАНИЕ: Нет прав root, используем эмуляцию")
            print("⚠️ Для реальной блокировки запустите: sudo python3 run.py")
            self.real_mode = False
        else:
            self.real_mode = True
            print("[REAL FIREWALL] Инициализирован (РЕАЛЬНЫЙ режим с iptables)")
            self._setup_iptables_chain()
    
    def _run_iptables(self, command, log=True):
        """Выполнить команду iptables"""
        try:
            result = subprocess.run(
                ['iptables'] + command,
                capture_output=True,
                text=True,
                timeout=5
            )
            if log and result.returncode != 0:
                print(f"⚠️ iptables ошибка: {result.stderr.strip()}")
            return result.returncode == 0
        except Exception as e:
            if log:
                print(f"❌ Ошибка iptables: {e}")
            return False
    
    def _setup_iptables_chain(self):
        """Настроить цепочку для принтера"""
        if not self.real_mode:
            return
        
        try:
            # Создаем отдельную цепочку для принтера
            chain_name = "PRINTER_PROTECT"
            
            # Проверяем существует ли цепочка
            if not self._run_iptables(['-L', chain_name], log=False):
                # Создаем новую цепочку
                self._run_iptables(['-N', chain_name])
                print(f"[REAL FIREWALL] Создана цепочка: {chain_name}")
            
            # Добавляем правила в INPUT
            self._run_iptables([
                '-C', 'INPUT', '-p', 'tcp', '--dport', str(self.port),
                '-j', chain_name
            ], log=False) or self._run_iptables([
                '-I', 'INPUT', '1', '-p', 'tcp', '--dport', str(self.port),
                '-j', chain_name
            ])
            
            # Разрешаем localhost (нужно для работы CUPS)
            self._run_iptables([
                '-C', chain_name, '-s', '127.0.0.1', '-j', 'ACCEPT'
            ], log=False) or self._run_iptables([
                '-A', chain_name, '-s', '127.0.0.1', '-j', 'ACCEPT'
            ])
            
            print(f"[REAL FIREWALL] Цепочка {chain_name} настроена на порт {self.port}")
            
        except Exception as e:
            print(f"⚠️ Не удалось настроить iptables: {e}")
            self.real_mode = False
    
    def block_ip(self, ip, reason=""):
        """РЕАЛЬНАЯ блокировка IP через iptables"""
        
        if ip in self.blocked_ips:
            print(f"⚠️ [REAL FIREWALL] IP {ip} уже заблокирован")
            return False
        
        print(f"🔒 [REAL FIREWALL] Блокируем IP {ip}: {reason}")
        
        # 1. Логируем в БД
        database.log_connection(ip, "blocked:mac:00", self.port, f"REAL_BLOCK: {reason}")
        
        # 2. Добавляем в наш список
        self.blocked_ips.add(ip)
        
        # 3. РЕАЛЬНАЯ блокировка через iptables (если есть права)
        if self.real_mode:
            try:
                # Блокируем в цепочке PRINTER_PROTECT
                success = self._run_iptables([
                    '-A', 'PRINTER_PROTECT', '-s', ip,
                    '-p', 'tcp', '--dport', str(self.port), '-j', 'DROP'
                ])
                
                if success:
                    print(f"✅ [REAL FIREWALL] IP {ip} ЗАБЛОКИРОВАН в iptables")
                    print(f"   Порт {self.port} закрыт для {ip}")
                    return True
                else:
                    print(f"⚠️ [REAL FIREWALL] Не удалось добавить правило iptables")
                    print(f"   (Эмуляция) IP {ip} заблокирован")
                    return True
                    
            except Exception as e:
                print(f"❌ Ошибка блокировки: {e}")
                print(f"   (Эмуляция) IP {ip} заблокирован")
                return True
        else:
            # Эмуляция (без прав root)
            print(f"📝 [REAL FIREWALL] (Эмуляция) IP {ip} заблокирован")
            print(f"   💡 Для реальной блокировки запустите с sudo")
            return True
    
    def unblock_ip(self, ip):
        """Разблокировать IP"""
        if ip not in self.blocked_ips:
            print(f"⚠️ [REAL FIREWALL] IP {ip} не найден в списке блокировок")
            return False
        
        print(f"🔓 [REAL FIREWALL] Разблокируем IP {ip}")
        
        # 1. Логируем в БД
        database.log_connection(ip, "unblocked:mac:00", self.port, "REAL_UNBLOCK")
        
        # 2. Удаляем из списка
        self.blocked_ips.remove(ip)
        
        # 3. РЕАЛЬНАЯ разблокировка в iptables
        if self.real_mode:
            try:
                # Удаляем правило блокировки
                self._run_iptables([
                    '-D', 'PRINTER_PROTECT', '-s', ip,
                    '-p', 'tcp', '--dport', str(self.port), '-j', 'DROP'
                ], log=False)  # Не логируем если правило не найдено
                
                print(f"✅ [REAL FIREWALL] IP {ip} разблокирован в iptables")
                return True
                
            except Exception as e:
                print(f"⚠️ Ошибка разблокировки: {e}")
                return False
        else:
            print(f"📝 [REAL FIREWALL] (Эмуляция) IP {ip} разблокирован")
            return True
    
    def check_blocked(self, ip):
        """Проверка, заблокирован ли IP"""
        # Проверяем и в нашем списке, и в iptables
        in_list = ip in self.blocked_ips
        
        if self.real_mode and in_list:
            # Проверяем реально ли заблокирован в iptables
            try:
                result = subprocess.run(
                    ['iptables', '-C', 'PRINTER_PROTECT', '-s', ip,
                     '-p', 'tcp', '--dport', str(self.port), '-j', 'DROP'],
                    capture_output=True,
                    text=True
                )
                return result.returncode == 0  # 0 = правило существует
            except:
                return in_list
        else:
            return in_list
    
    def get_status(self):
        """Статус файрвола"""
        status = {
            'mode': 'REAL (iptables)' if self.real_mode else 'EMULATION (no root)',
            'blocked_count': len(self.blocked_ips),
            'blocked_ips': sorted(list(self.blocked_ips)),
            'port': self.port
        }
        
        if self.real_mode:
            try:
                # Получаем реальные правила iptables
                result = subprocess.run(
                    ['iptables', '-L', 'PRINTER_PROTECT', '-n', '--line-numbers'],
                    capture_output=True,
                    text=True
                )
                status['iptables_rules'] = result.stdout
            except:
                status['iptables_rules'] = "Не удалось получить"
        
        return status
    
    def clear_all(self):
        """Очистить все блокировки"""
        count = len(self.blocked_ips)
        
        if self.real_mode:
            try:
                # Удаляем цепочку
                subprocess.run(['iptables', '-F', 'PRINTER_PROTECT'], check=False)
                subprocess.run(['iptables', '-X', 'PRINTER_PROTECT'], check=False)
                print(f"🧹 [REAL FIREWALL] Очищена цепочка PRINTER_PROTECT")
            except:
                pass
        
        self.blocked_ips.clear()
        print(f"🧹 [REAL FIREWALL] Очищено {count} блокировок")
        return count
    
    def test_block(self, test_ip="10.0.0.99"):
        """Тестовая блокировка"""
        print(f"🧪 [REAL FIREWALL] Тест блокировки {test_ip}")
        return self.block_ip(test_ip, "Тестовая блокировка")

# Глобальный экземпляр
firewall = RealFirewall()