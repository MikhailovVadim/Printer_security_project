"""
Автоматическая блокировка новых устройств до одобрения администратором
"""

import threading
import time
from datetime import datetime, timedelta
import database

class AutoBlocker:
    def __init__(self, router_mode=False):
        self.pending_blocks = {}  # device_id -> информация об устройстве
        self.blocked_ips = set()  # IP которые заблокированы
        self.lock = threading.Lock()
        self.router_mode = router_mode  # Режим роутера
        
        # Настройки
        self.ENABLE_AUTO_BLOCK = True
        self.BLOCK_TIMEOUT = 3600  # 1 час
        
        if router_mode:
            print("[AUTO-BLOCKER] ✅ Режим РОУТЕРА активирован")
        else:
            print("[AUTO-BLOCKER] ✅ Режим ПК активирован")
    
    def block_new_device(self, device_id, ip, mac, port):
        """Заблокировать новое устройство"""
        # Проверяем белый список
        if database.is_allowed(ip, mac):
            print(f"[AUTO-BLOCKER] ⚠️ {ip} в белом списке - НЕ блокируем!")
            
            # Если в белом списке - сразу перенаправляем на принтер (для роутера)
            if self.router_mode:
                self._forward_to_printer_router(ip, f"Белый список: {device_id}")
            return False  # НЕ блокируем!
        
        with self.lock:
            # Проверяем, не заблокирован ли уже
            if ip in self.blocked_ips:
                print(f"[AUTO-BLOCKER] ⚠️ IP {ip} уже заблокирован")
                return True
            
            # Блокируем через фаервол
            try:
                if self.router_mode:
                    # Для роутера используем router_firewall
                    from .router_firewall import router_firewall
                    success = router_firewall.block_ip(ip, f"Новое устройство: {device_id}")
                else:
                    # Для ПК используем обычный файрвол
                    from .real_firewall import firewall
                    success = firewall.block_ip(ip, f"Новое устройство: {device_id}")
                
                if success:
                    # Сохраняем информацию
                    self.pending_blocks[device_id] = {
                        'ip': ip,
                        'mac': mac,
                        'port': port,
                        'blocked_at': datetime.now(),
                        'unblock_at': datetime.now() + timedelta(seconds=self.BLOCK_TIMEOUT),
                        'is_router_mode': self.router_mode
                    }
                    
                    self.blocked_ips.add(ip)
                    
                    print(f"[AUTO-BLOCKER] 🚫 Заблокирован IP {ip}")
                    print(f"[AUTO-BLOCKER] ⏳ Блокировка на {self.BLOCK_TIMEOUT} сек")
                    return True
                else:
                    print(f"[AUTO-BLOCKER] ❌ Не удалось заблокировать")
                    return False
                
            except Exception as e:
                print(f"[AUTO-BLOCKER] ❌ Ошибка: {e}")
                return False
    
    def approve_device(self, device_id, forward_to_printer=True):
        """Одобрить устройство"""
        with self.lock:
            if device_id in self.pending_blocks:
                device_info = self.pending_blocks[device_id]
                ip = device_info['ip']
                mac = device_info['mac']
                is_router = device_info.get('is_router_mode', False)
                
                try:
                    # 1. Разблокируем
                    if is_router:
                        from .router_firewall import router_firewall
                        router_firewall.unblock_ip(ip)
                        
                        # Для роутера - перенаправляем на принтер
                        if forward_to_printer:
                            router_firewall.forward_to_printer(ip, f"Одобрено: {device_id}")
                    else:
                        from .real_firewall import firewall
                        firewall.unblock_ip(ip)
                    
                    # 2. Добавляем в белый список
                    database.add_allowed_device(ip, mac)
                    
                    # 3. Обновляем статус в pending_devices
                    database.update_pending_device_status(device_id, 'approved')
                    
                    # 4. Удаляем из наших списков
                    self.blocked_ips.discard(ip)
                    del self.pending_blocks[device_id]
                    
                    print(f"[AUTO-BLOCKER] ✅ {ip} одобрен" + 
                          (" и перенаправлен" if is_router and forward_to_printer else ""))
                    
                    return True
                    
                except Exception as e:
                    print(f"[AUTO-BLOCKER] ❌ Ошибка: {e}")
                    return False
            else:
                print(f"[AUTO-BLOCKER] ⚠️ Устройство {device_id} не найдено")
                return False
    
    def unblock_by_ip(self, ip):
        """Разблокировать устройство по IP"""
        with self.lock:
            # Ищем device_id по IP
            device_id_to_remove = None
            for device_id, info in self.pending_blocks.items():
                if info['ip'] == ip:
                    device_id_to_remove = device_id
                    break
            
            if device_id_to_remove:
                return self.approve_device(device_id_to_remove)
            
            # Если не нашли в pending_blocks
            if ip in self.blocked_ips:
                try:
                    # Пробуем разблокировать в обоих файрволах
                    try:
                        from .real_firewall import firewall
                        firewall.unblock_ip(ip)
                    except:
                        pass
                    
                    try:
                        from .router_firewall import router_firewall
                        router_firewall.unblock_ip(ip)
                    except:
                        pass
                    
                    self.blocked_ips.discard(ip)
                    print(f"[AUTO-BLOCKER] ✅ IP {ip} разблокирован")
                    return True
                except Exception as e:
                    print(f"[AUTO-BLOCKER] ❌ Ошибка: {e}")
            
            return False
    
    def is_blocked(self, ip):
        """Проверка, заблокирован ли IP"""
        with self.lock:
            return ip in self.blocked_ips
    
    def cleanup_old_blocks(self):
        """Очистка старых блокировок"""
        with self.lock:
            now = datetime.now()
            to_remove = []
            
            for device_id, info in self.pending_blocks.items():
                if now > info['unblock_at']:
                    # Автоматически разблокируем
                    ip = info['ip']
                    try:
                        if info.get('is_router_mode', False):
                            from .router_firewall import router_firewall
                            router_firewall.unblock_ip(ip)
                        else:
                            from .real_firewall import firewall
                            firewall.unblock_ip(ip)
                        
                        self.blocked_ips.discard(ip)
                        to_remove.append(device_id)
                        
                        print(f"[AUTO-BLOCKER] ⏰ Автоматическая разблокировка {ip}")
                    except:
                        pass
            
            for device_id in to_remove:
                del self.pending_blocks[device_id]
    
    def _forward_to_printer_router(self, ip, reason=""):
        """Перенаправить на принтер (только для роутера)"""
        try:
            from .router_firewall import router_firewall
            return router_firewall.forward_to_printer(ip, reason)
        except:
            return False
    
    def get_status(self):
        """Статус системы"""
        with self.lock:
            return {
                'router_mode': self.router_mode,
                'pending_count': len(self.pending_blocks),
                'blocked_count': len(self.blocked_ips),
                'blocked_ips': list(self.blocked_ips),
                'pending_devices': list(self.pending_blocks.keys())
            }

# Глобальный экземпляр (по умолчанию ПК режим)
auto_blocker = AutoBlocker(router_mode=False)