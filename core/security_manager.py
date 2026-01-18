# core/security_manager.py - ПОЛНОСТЬЮ ИСПРАВЛЕННЫЙ С ИНТЕГРАЦИЕЙ
import time
import threading
import subprocess
import sys
import os
from collections import defaultdict

# ИСПРАВЛЕННЫЕ ИМПОРТЫ:
try:
    from . import database
    from .real_firewall import firewall  # ВМЕСТО import firewall
except ImportError:
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(__file__)))
    from core import database
    from core.real_firewall import firewall

class FirewallIntegrator:
    """Интеграция с router_firewall.py"""
    
    @staticmethod
    def get_router_firewall_path():
        """Получить путь к router_firewall.py"""
        return os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "router_firewall.py"
        )
    
    @staticmethod
    def call_router_firewall(action, ip=None):
        """Вызов router_firewall.py с аргументами"""
        try:
            script_path = FirewallIntegrator.get_router_firewall_path()
            
            if not os.path.exists(script_path):
                print(f"⚠️  Файл {script_path} не найден")
                return False
            
            cmd = [sys.executable, script_path]
            
            if action == "setup":
                cmd.append("--setup")
            elif action == "add" and ip:
                cmd.extend(["--add", ip])
            elif action == "block" and ip:
                cmd.extend(["--block", ip])
            elif action == "check":
                cmd.append("--check")
            elif action == "clear":
                cmd.append("--clear")
            else:
                print(f"❌ Неизвестное действие: {action}")
                return False
            
            # Проверяем права
            if os.geteuid() != 0:
                print(f"⚠️  Требуются права sudo для {action}")
                # Попробуем с sudo
                cmd = ['sudo'] + cmd
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                print(f"✅ router_firewall.py: {action} {ip if ip else ''} успешно")
                return True
            else:
                if result.stderr:
                    print(f"❌ router_firewall.py ошибка: {result.stderr[:200]}")
                return False
                
        except subprocess.TimeoutExpired:
            print(f"❌ router_firewall.py timeout для {action}")
            return False
        except Exception as e:
            print(f"❌ Ошибка вызова router_firewall.py: {e}")
            return False
    
    @staticmethod
    def is_available():
        """Проверить доступность router_firewall.py"""
        return os.path.exists(FirewallIntegrator.get_router_firewall_path())

class SecurityManager:
    """Управление безопасностью"""
    
    def __init__(self):
        self.failed_attempts = defaultdict(int)
        self.temporary_blocks = {}
        self.blacklist = set()
        self.lock = threading.Lock()
        self.firewall_integrator = FirewallIntegrator()  # ← ДОБАВЛЕНО
        self.allowed_ips = set()  # ← ДОБАВЛЕНО: белый список
        
        self.MAX_ATTEMPTS = 5
        self.BLOCK_TIME = 300
        
        # Загружаем начальные разрешенные IP
        self._load_initial_ips()  # ← ДОБАВЛЕНО
    
    def _load_initial_ips(self):
        """Загрузить начальные разрешенные IP"""
        try:
            # Из config.py или другого источника
            from . import config
            for ip, mac in config.ALLOWED_DEVICES:
                self.allowed_ips.add(ip)
                print(f"[SECURITY] ✅ Начальный IP: {ip}")
        except:
            # Значения по умолчанию
            default_ips = ["127.0.0.1", "192.168.1.100", "192.168.1.101"]
            for ip in default_ips:
                self.allowed_ips.add(ip)
                print(f"[SECURITY] ✅ Дефолтный IP: {ip}")
    
    def check_security(self, ip_address):
        """Проверка безопасности для IP"""
        with self.lock:
            # 1. Проверка blacklist
            if ip_address in self.blacklist:
                return False, "PERMANENT_BLOCK"
            
            # 2. Проверка временной блокировки
            if ip_address in self.temporary_blocks:
                if time.time() < self.temporary_blocks[ip_address]:
                    return False, "TEMPORARY_BLOCK"
                else:
                    del self.temporary_blocks[ip_address]
                    self.failed_attempts[ip_address] = 0
            
            # 3. Проверка белого списка
            if ip_address not in self.allowed_ips:
                return False, "NOT_ALLOWED"
            
            return True, "ALLOWED"
    
    def register_failed_attempt(self, ip_address):
        """Регистрация неудачной попытки"""
        with self.lock:
            self.failed_attempts[ip_address] += 1
            
            if self.failed_attempts[ip_address] >= self.MAX_ATTEMPTS:
                block_until = time.time() + self.BLOCK_TIME
                self.temporary_blocks[ip_address] = block_until
                
                print(f"[SECURITY] 🚫 Временная блокировка {ip_address} на {self.BLOCK_TIME} сек")
                
                # Блокируем в фаерволе
                if self.firewall_integrator.is_available():
                    self.firewall_integrator.call_router_firewall("block", ip_address)
                else:
                    firewall.block_ip(ip_address)
                
                database.log_connection(ip_address, "", 0, 
                    f"TEMPORARY_BLOCK: слишком много попыток")
                
                return True
        
        return False
    
    def add_to_blacklist(self, ip_address, reason=""):
        """Добавление в постоянный blacklist"""
        with self.lock:
            self.blacklist.add(ip_address)
            
            # Удаляем из белого списка если был там
            if ip_address in self.allowed_ips:
                self.allowed_ips.remove(ip_address)
            
            # Блокируем в фаерволе
            if self.firewall_integrator.is_available():
                self.firewall_integrator.call_router_firewall("block", ip_address)
            else:
                firewall.block_ip(ip_address)
            
            print(f"[SECURITY] ⚫ IP {ip_address} добавлен в blacklist: {reason}")
            database.log_connection(ip_address, "", 0, 
                f"BLACKLISTED: {reason}")
    
    def remove_from_blacklist(self, ip_address):
        """Удаление из blacklist"""
        with self.lock:
            if ip_address in self.blacklist:
                self.blacklist.remove(ip_address)
                
                if self.firewall_integrator.is_available():
                    # Разблокируем в фаерволе
                    self.firewall_integrator.call_router_firewall("add", ip_address)
                else:
                    firewall.unblock_ip(ip_address)
                
                return True
        return False
    
    # === ДОБАВЛЕННЫЕ МЕТОДЫ ДЛЯ УПРАВЛЕНИЯ БЕЛЫМ СПИСКОМ ===
    
    def add_allowed_ip(self, ip_address):
        """Добавить IP в белый список"""
        with self.lock:
            if ip_address not in self.allowed_ips:
                self.allowed_ips.add(ip_address)
                print(f"[SECURITY] ✅ Добавлен в белый список: {ip_address}")
                
                # Добавляем в фаервол
                if self.firewall_integrator.is_available():
                    return self.firewall_integrator.call_router_firewall("add", ip_address)
                else:
                    # Используем старый метод
                    firewall.allow_ip(ip_address)
                    return True
            return False
    
    def remove_allowed_ip(self, ip_address):
        """Удалить IP из белого списка"""
        with self.lock:
            if ip_address in self.allowed_ips:
                self.allowed_ips.remove(ip_address)
                print(f"[SECURITY] 🚫 Удален из белого списка: {ip_address}")
                
                # Блокируем в фаерволе
                if self.firewall_integrator.is_available():
                    return self.firewall_integrator.call_router_firewall("block", ip_address)
                else:
                    firewall.block_ip(ip_address)
                    return True
            return False
    
    def get_allowed_ips(self):
        """Получить список разрешенных IP"""
        with self.lock:
            return list(self.allowed_ips)
    
    def setup_firewall(self):
        """Настроить фаервол"""
        if self.firewall_integrator.is_available():
            return self.firewall_integrator.call_router_firewall("setup")
        else:
            print("[SECURITY] ⚠️  router_firewall.py не найден, используем старый фаервол")
            return False
    
    def update_firewall_for_ip(self, ip_address, action="add"):
        """Обновить правила фаервола для IP"""
        if action == "add":
            return self.add_allowed_ip(ip_address)
        elif action == "block":
            return self.remove_allowed_ip(ip_address)
        return False
    
    def get_security_status(self, ip_address):
        """Получение статуса безопасности IP"""
        with self.lock:
            status = {
                'ip': ip_address,
                'in_blacklist': ip_address in self.blacklist,
                'in_allowed_list': ip_address in self.allowed_ips,  # ← ДОБАВЛЕНО
                'failed_attempts': self.failed_attempts.get(ip_address, 0),
                'max_attempts': self.MAX_ATTEMPTS
            }
            
            if ip_address in self.temporary_blocks:
                remaining = self.temporary_blocks[ip_address] - time.time()
                status['temporary_block'] = True
                status['block_remaining'] = max(0, int(remaining))
            else:
                status['temporary_block'] = False
            
            return status

# Глобальный менеджер безопасности
security = SecurityManager()

# ========== ФУНКЦИИ ДЛЯ ВЕБ-ИНТЕРФЕЙСА ==========

def get_security_info():
    """Получить информацию о безопасности для веб-интерфейса"""
    return {
        'total_allowed': len(security.allowed_ips),
        'total_blocked': len(security.blacklist),
        'temporary_blocks': len(security.temporary_blocks),
        'failed_attempts': dict(security.failed_attempts),
        'max_attempts': security.MAX_ATTEMPTS,
        'block_time': security.BLOCK_TIME
    }

def add_ip_to_whitelist(ip_address):
    """Добавить IP в белый список (для веб-интерфейса)"""
    return security.add_allowed_ip(ip_address)

def remove_ip_from_whitelist(ip_address):
    """Удалить IP из белого списка (для веб-интерфейса)"""
    return security.remove_allowed_ip(ip_address)

def setup_firewall_rules():
    """Настроить правила фаервола (для веб-интерфейса)"""
    return security.setup_firewall()