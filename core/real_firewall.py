# core/real_firewall.py - ДЛЯ NFTABLES (ИСПРАВЛЕННЫЙ)
"""
РЕАЛЬНЫЙ файрвол для современных систем (nftables) - БЕЗ ВЫВОДА
"""

import subprocess
import os
import database

class RealFirewall:
    def __init__(self):
        self.blocked_ips = set()
        self.has_root = os.geteuid() == 0
        
        if self.has_root:
            # Создаем правила для nftables
            self._setup_nftables()
    
    def _setup_nftables(self):
        """Настройка nftables для блокировки принтера - БЕЗ ВЫВОДА"""
        try:
            # Очищаем старую таблицу если есть
            subprocess.run(['nft', 'delete', 'table', 'inet', 'printer_security'], 
                          capture_output=True, text=True)
            
            # Создаем таблицу для нашего приложения
            cmds = [
                # Создаем таблицу
                ['nft', 'add', 'table', 'inet', 'printer_security'],
                # Создаем цепочку input
                ['nft', 'add', 'chain', 'inet', 'printer_security', 'input', 
                 '{ type filter hook input priority 0; policy accept; }'],
                # Разрешаем установленные соединения
                ['nft', 'add', 'rule', 'inet', 'printer_security', 'input',
                 'ct state established,related', 'accept'],
                # Разрешаем localhost
                ['nft', 'add', 'rule', 'inet', 'printer_security', 'input',
                 'iif lo', 'accept'],
            ]
            
            for cmd in cmds:
                subprocess.run(cmd, capture_output=True, text=True)
            
        except Exception:
            pass
    
    def block_ip(self, ip, reason=""):
        """РЕАЛЬНАЯ блокировка через nftables - НЕ блокируем белый список!"""
        
        # ВАЖНО: НИКОГДА не блокируем IP из белого списка!
        if database.is_allowed(ip, "unknown"):  # Проверяем по IP
            return False  # ВОЗВРАЩАЕМ False, а не True!
        
        if ip in self.blocked_ips:
            return True
        
        try:
            # Блокируем только если НЕ в белом списке
            cmd = ['nft', 'add', 'rule', 'inet', 'printer_security', 'input',
                   'ip', 'saddr', ip, 'drop']
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                self.blocked_ips.add(ip)
                database.log_connection(ip, "nftables:blocked", 0, f"BLOCK: {reason}")
                return True
                
        except Exception:
            pass
        
        return False
    
    def unblock_ip(self, ip):
        """Разблокировка IP в nftables - БЕЗ ВЫВОДА"""
        
        if not self.has_root:
            self.blocked_ips.discard(ip)
            return True
        
        try:
            # Простой способ: удаляем ВСЕ правила с этим IP
            cmd = ['nft', 'delete', 'rule', 'inet', 'printer_security', 'input',
                   'ip', 'saddr', ip, 'drop']
            
            subprocess.run(cmd, capture_output=True, text=True)
            
            self.blocked_ips.discard(ip)
            
            database.log_connection(ip, "nftables:unblocked", 0, "UNBLOCK")
            return True
            
        except Exception:
            # Если не удалось удалить, просто сбрасываем цепочку
            try:
                subprocess.run(['nft', 'flush', 'chain', 'inet', 'printer_security', 'input'], 
                              capture_output=True, text=True)
                # Восстанавливаем базовые правила
                self._setup_nftables()
                self.blocked_ips.discard(ip)
                return True
            except:
                return False
    
    def check_blocked(self, ip):
        """Проверка блокировки в nftables - БЕЗ ВЫВОДА"""
        if not self.has_root:
            return ip in self.blocked_ips
        
        try:
            cmd = ['nft', 'list', 'ruleset']
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            # Ищем IP в правилах drop (без проверки dport!)
            lines = result.stdout.split('\n')
            for line in lines:
                if ip in line and 'drop' in line and 'printer_security' in line:
                    return True
            return False
            
        except Exception:
            return ip in self.blocked_ips
    
    def cleanup(self):
        """Очистка nftables - БЕЗ ВЫВОДА"""
        if not self.has_root:
            return
        
        try:
            cmd = ['nft', 'delete', 'table', 'inet', 'printer_security']
            subprocess.run(cmd, capture_output=True, text=True)
            self.blocked_ips.clear()
        except Exception:
            pass
# В core/real_firewall.py добавь:
def add_dnat_for_allowed(self):
    """Добавить DNAT для всех разрешенных IP"""
    try:
        from core import config
        for ip, mac in config.ALLOWED_DEVICES:
            # iptables
            subprocess.run([
                'iptables', '-t', 'nat', '-A', 'PREROUTING',
                '-s', ip, '-p', 'tcp', '--dport', '631',
                '-j', 'DNAT', '--to-destination', '192.168.50.10:631'
            ], capture_output=True)
            # nftables
            subprocess.run([
                'nft', 'add', 'rule', 'inet', 'printer_security', 'prerouting',
                'ip', 'saddr', ip, 'tcp', 'dport', '631',
                'dnat', 'to', '192.168.50.10:631'
            ], capture_output=True)
            print(f"DNAT: {ip} -> 192.168.50.10:631")
    except:
        pass
# Глобальный экземпляр
firewall = RealFirewall()