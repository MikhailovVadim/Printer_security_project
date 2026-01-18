# web/web_interface.py
"""
Упрощённый рабочий веб-интерфейс с поддержкой email-кнопок
"""

from flask import Flask, render_template_string, request, jsonify, redirect, url_for
import sqlite3
import config
import database
from core.firewall_manager import firewall
from core.auto_blocker import auto_blocker
import json
from datetime import datetime

app = Flask(__name__)

# ==================== ГЛАВНАЯ СТРАНИЦА ====================

@app.route('/')
def index():
    """Главная страница"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Защита принтеров</title>
        <style>
            body { font-family: Arial, sans-serif; max-width: 800px; margin: 50px auto; padding: 20px; }
            .header { background: #007bff; color: white; padding: 20px; border-radius: 10px; text-align: center; }
            .menu { margin: 30px 0; }
            .btn { display: block; padding: 15px; margin: 10px 0; background: #f8f9fa; 
                  border-radius: 5px; text-decoration: none; color: #333; border-left: 5px solid #007bff; }
            .btn:hover { background: #e9ecef; }
            .device-card { background: white; border: 1px solid #ddd; padding: 15px; margin: 10px 0; border-radius: 5px; }
            .allow-btn { background: #28a745; color: white; padding: 8px 15px; border: none; border-radius: 3px; cursor: pointer; }
            .block-btn { background: #dc3545; color: white; padding: 8px 15px; border: none; border-radius: 3px; cursor: pointer; }
        </style>
    </head>
    <body>
        <div class="header">
            <h1>🖨️ Система защиты сетевых принтеров</h1>
            <p>Веб-интерфейс управления доступом</p>
        </div>
        
        <div class="menu">
            <a href="/pending" class="btn">📋 Ожидающие устройства</a>
            <a href="/whitelist" class="btn">⚙️ Управление белым списком</a> 
            <a href="/logs" class="btn">📊 Журнал подключений</a>
            <a href="/stats" class="btn">📈 Статистика</a>
            <a href="/firewall" class="btn">🔒 Управление блокировками</a>
        </div>
        
        <div style="background: #f8f9fa; padding: 20px; border-radius: 5px; margin-top: 30px;">
            <h3>📖 Как работает система:</h3>
            <p>1. <strong>Обнаружение</strong>: Система мониторит подключения к принтеру</p>
            <p>2. <strong>Блокировка</strong>: Неизвестные устройства блокируются автоматически</p>
            <p>3. <strong>Уведомление</strong>: Администратор получает email с кнопками действий</p>
            <p>4. <strong>Управление</strong>: Разрешить доступ через веб-интерфейс или email</p>
        </div>
    </body>
    </html>
    """

# ==================== ОЖИДАЮЩИЕ УСТРОЙСТВА ====================

@app.route('/pending')
def show_pending():
    """Ожидающие устройства с кнопками действий"""
    try:
        devices = database.get_all_pending_devices()
        
        if not devices:
            return "<h2>⏳ Нет ожидающих устройств</h2><a href='/'>Назад</a>"
        
        html = """
        <h2>⏳ Ожидающие устройства</h2>
        <p>Эти устройства пытались подключиться к принтеру:</p>
        """
        
        for device in devices:
            device_id, ip, mac, port, detected_time, status = device
            
            html += f"""
            <div class="device-card">
                <h3>Устройство: {ip}</h3>
                <p><strong>MAC:</strong> {mac}</p>
                <p><strong>Порт принтера:</strong> {port}</p>
                <p><strong>Время обнаружения:</strong> {detected_time}</p>
                <p><strong>ID устройства:</strong> {device_id}</p>
                <p><strong>Статус блокировки:</strong> {'🚫 ЗАБЛОКИРОВАНО' if auto_blocker.is_blocked(ip) else '✅ Не заблокировано'}</p>
                
                <div style="margin-top: 15px;">
                    <button class="allow-btn" onclick="allowDevice('{device_id}')">✅ Разрешить доступ</button>
                    <button class="block-btn" onclick="blockDevice('{device_id}')">❌ Заблокировать навсегда</button>
                </div>
            </div>
            """
        
        html += """
        <br><a href='/'>На главную</a>
        
        <script>
        function allowDevice(deviceId) {
            if (confirm('Разрешить этому устройству доступ к принтеру?')) {
                fetch('/api/allow_device', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({device_id: deviceId})
                })
                .then(response => response.json())
                .then(data => {
                    alert(data.message);
                    if (data.success) {
                        location.reload();
                    }
                })
                .catch(error => {
                    alert('Ошибка: ' + error);
                });
            }
        }
        
        function blockDevice(deviceId) {
            if (confirm('Заблокировать это устройство? Оно больше не сможет печатать.')) {
                fetch('/api/block_device', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({device_id: deviceId})
                })
                .then(response => response.json())
                .then(data => {
                    alert(data.message);
                    if (data.success) {
                        location.reload();
                    }
                })
                .catch(error => {
                    alert('Ошибка: ' + error);
                });
            }
        }
        </script>
        """
        
        return html
        
    except Exception as e:
        return f"<h2>❌ Ошибка</h2><p>{e}</p><a href='/'>Назад</a>"

# ==================== API ДЛЯ УПРАВЛЕНИЯ ====================

@app.route('/api/allow_device', methods=['POST'])
def api_allow_device():
    """API для разрешения устройства"""
    try:
        data = request.get_json()
        device_id = data.get('device_id')
        
        print(f"🔍 [DEBUG] api_allow_device вызван для device_id: {device_id}")
        
        if not device_id:
            return jsonify({"success": False, "error": "Не указан ID устройства"})
        
        # 1. Получаем информацию об устройстве
        device = database.get_pending_device(device_id)
        if not device:
            return jsonify({"success": False, "error": "Устройство не найдено"})
        
        _, ip, mac, port, _, _ = device
        
        # 2. РАЗБЛОКИРУЕМ в auto_blocker
        print(f"🔍 [DEBUG] Разблокируем {ip} через auto_blocker...")
        if not auto_blocker.approve_device(device_id):
            auto_blocker.unblock_by_ip(ip)
        
        # 3. Разблокируем в фаерволе
        firewall.unblock_ip(ip)
        
        # 4. Удаляем из auto_blocker.blocked_ips (двойная проверка)
        if ip in auto_blocker.blocked_ips:
            auto_blocker.blocked_ips.remove(ip)
        
        # 5. Добавляем в белый список
        database.add_allowed_device(ip, mac)
        
        # 6. Обновляем статус в pending_devices
        database.update_pending_device_status(device_id, 'approved')
        
        # 7. Логируем
        database.log_connection(ip, mac, port, "APPROVED_WEB_API")
        
        print(f"🔍 [DEBUG] Устройство {ip} успешно разрешено")
        
        return jsonify({
            "success": True,
            "message": f"Устройство {ip} успешно разрешено и разблокировано!",
            "device_id": device_id,
            "ip": ip
        })
        
    except Exception as e:
        print(f"🔍 [DEBUG] Ошибка: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/block_device', methods=['POST'])
def api_block_device():
    """API для блокировки устройства"""
    try:
        data = request.get_json()
        device_id = data.get('device_id')
        
        if not device_id:
            return jsonify({"success": False, "error": "Не указан ID устройства"})
        
        print(f"[WEB API] 🔴 Запрос на блокировку устройства ID: {device_id}")
        
        # 1. Получаем информацию об устройстве
        device = database.get_pending_device(device_id)
        if not device:
            return jsonify({"success": False, "error": "Устройство не найдено"})
        
        _, ip, mac, port, _, _ = device
        
        # 2. Блокируем в фаерволе
        firewall.block_ip(ip, "Заблокировано администратором через веб")
        
        # 3. Добавляем в blocked_ips auto_blocker
        auto_blocker.blocked_ips.add(ip)
        
        # 4. Обновляем статус
        database.update_pending_device_status(device_id, 'blocked')
        
        # 5. Логируем
        database.log_connection(ip, mac, port, "BLOCKED_WEB_API")
        
        print(f"[WEB API] ✅ Устройство {ip} заблокировано")
        
        return jsonify({
            "success": True,
            "message": f"Устройство {ip} заблокировано!",
            "device_id": device_id,
            "ip": ip
        })
        
    except Exception as e:
        print(f"[WEB API] ❌ Ошибка: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

# ==================== EMAIL КНОПКИ ====================

@app.route('/block/<device_id>')
def web_block_device(device_id):
    """Блокировка устройства через прямой URL (для email кнопок)"""
    try:
        device = database.get_pending_device(device_id)
        
        if not device:
            return "<h2>❌ Устройство не найдено</h2><a href='/pending'>Назад</a>"
        
        _, ip, mac, port, _, _ = device
        
        # Блокируем
        firewall.block_ip(ip, "Заблокировано через email")
        auto_blocker.blocked_ips.add(ip)
        database.update_pending_device_status(device_id, 'blocked')
        database.log_connection(ip, mac, port, "BLOCKED_EMAIL")
        
        return f"""
        <div style="text-align: center; margin-top: 50px;">
            <h1 style="color: red;">🚫 УСТРОЙСТВО ЗАБЛОКИРОВАНО!</h1>
            <h2>{ip}</h2>
            <p><strong>MAC:</strong> {mac}</p>
            <p><strong>Время:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            <p>Это устройство больше не сможет подключиться к принтеру.</p>
            
            <div style="margin: 30px;">
                <a href="/pending" style="background: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">
                    Вернуться к списку устройств
                </a>
            </div>
        </div>
        """
        
    except Exception as e:
        return f"<h2>❌ Ошибка блокировки</h2><p>{e}</p><a href='/pending'>Назад</a>"

@app.route('/allow/<device_id>')
def web_allow_device(device_id):
    """Разрешение устройства через прямой URL (для email кнопок)"""
    try:
        device = database.get_pending_device(device_id)
        
        if not device:
            return "<h2>❌ Устройство не найдено</h2><a href='/pending'>Назад</a>"
        
        _, ip, mac, port, _, _ = device
        
        # РАЗБЛОКИРУЕМ
        auto_blocker.approve_device(device_id)
        firewall.unblock_ip(ip)
        database.add_allowed_device(ip, mac)
        database.update_pending_device_status(device_id, 'approved')
        database.log_connection(ip, mac, port, "ALLOWED_EMAIL")
        
        return f"""
        <div style="text-align: center; margin-top: 50px;">
            <h1 style="color: green;">✅ УСТРОЙСТВО РАЗРЕШЕНО!</h1>
            <h2>{ip}</h2>
            <p><strong>MAC:</strong> {mac}</p>
            <p><strong>Время:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            <p>Это устройство добавлено в белый список и может печатать.</p>
            
            <div style="margin: 30px;">
                <a href="/pending" style="background: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">
                    Вернуться к списку устройств
                </a>
            </div>
        </div>
        """
        
    except Exception as e:
        return f"<h2>❌ Ошибка разрешения</h2><p>{e}</p><a href='/pending'>Назад</a>"

# ==================== УПРАВЛЕНИЕ БЕЛЫМ СПИСКОМ ====================

@app.route('/whitelist')
def show_whitelist_management():
    """Управление белым списком (просмотр и удаление)"""
    try:
        conn = sqlite3.connect(config.DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT ip, mac, first_seen FROM allowed_devices ORDER BY first_seen DESC")
        devices = cursor.fetchall()
        conn.close()
        
        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Управление белым списком</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                table { width: 100%; border-collapse: collapse; margin: 20px 0; }
                th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
                th { background-color: #f2f2f2; }
                .remove-btn { background-color: #dc3545; color: white; border: none; 
                             padding: 5px 10px; border-radius: 3px; cursor: pointer; }
                .remove-btn:hover { background-color: #c82333; }
                .add-btn { background-color: #28a745; color: white; border: none; 
                          padding: 5px 10px; border-radius: 3px; cursor: pointer; }
                input { padding: 5px; margin: 5px; width: 250px; }
            </style>
        </head>
        <body>
            <h2>⚙️ Управление белым списком</h2>
            <a href="/">← На главную</a>
            
            <h3>Текущие разрешённые устройства:</h3>
        """
        
        if devices:
            html += """
            <table>
                <tr>
                    <th>IP адрес</th>
                    <th>MAC адрес</th>
                    <th>Дата добавления</th>
                    <th>Действия</th>
                </tr>
            """
            
            for ip, mac, first_seen in devices:
                html += f"""
                <tr>
                    <td>{ip}</td>
                    <td>{mac}</td>
                    <td>{first_seen}</td>
                    <td>
                        <button class="remove-btn" onclick="removeFromWhitelist('{ip}', '{mac}')">
                            🗑️ Удалить
                        </button>
                    </td>
                </tr>
                """
            
            html += "</table>"
        else:
            html += "<p>📭 Белый список пуст</p>"
        
        html += """
        <br>
        <h3>Добавить устройство вручную:</h3>
        <div>
            <input type="text" id="newIp" placeholder="IP адрес (например: 192.168.1.100)" />
            <input type="text" id="newMac" placeholder="MAC адрес (например: aa:bb:cc:dd:ee:ff)" />
            <button class="add-btn" onclick="addToWhitelist()">➕ Добавить</button>
        </div>
        
        <script>
        function removeFromWhitelist(ip, mac) {
            if (confirm(`Удалить устройство ${ip} из белого списка?`)) {
                fetch('/api/remove_from_whitelist', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ip: ip, mac: mac})
                })
                .then(response => response.json())
                .then(data => {
                    alert(data.message);
                    if (data.success) {
                        location.reload();
                    }
                })
                .catch(error => {
                    alert('Ошибка: ' + error);
                });
            }
        }
        
        function addToWhitelist() {
            const ip = document.getElementById('newIp').value.trim();
            const mac = document.getElementById('newMac').value.trim();
            
            if (!ip) {
                alert('Введите IP адрес');
                return;
            }
            
            if (!mac) {
                alert('Введите MAC адрес');
                return;
            }
            
            if (confirm(`Добавить устройство ${ip} в белый список?`)) {
                fetch('/api/add_to_whitelist', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ip: ip, mac: mac})
                })
                .then(response => response.json())
                .then(data => {
                    alert(data.message);
                    if (data.success) {
                        location.reload();
                    }
                })
                .catch(error => {
                    alert('Ошибка: ' + error);
                });
            }
        }
        </script>
        </body>
        </html>
        """
        
        return html
        
    except Exception as e:
        return f"<h2>❌ Ошибка</h2><p>{e}</p><a href='/'>Назад</a>"

@app.route('/api/remove_from_whitelist', methods=['POST'])
def api_remove_from_whitelist():
    """API для удаления устройства из белого списка"""
    try:
        data = request.get_json()
        ip = data.get('ip', '')
        mac = data.get('mac', '')
        
        if not ip:
            return jsonify({'success': False, 'error': 'Не указан IP адрес'})
        
        conn = sqlite3.connect(config.DB_NAME)
        cursor = conn.cursor()
        
        if mac:
            cursor.execute("DELETE FROM allowed_devices WHERE ip = ? AND mac = ?", (ip, mac))
        else:
            cursor.execute("DELETE FROM allowed_devices WHERE ip = ?", (ip,))
        
        deleted_count = cursor.rowcount
        conn.commit()
        conn.close()
        
        if deleted_count > 0:
            database.log_connection(ip, mac or '', 0, "REMOVED_FROM_WHITELIST")
            print(f"[WEB API] 🗑️ Устройство {ip} удалено из белого списка")
            return jsonify({'success': True, 'message': f'Устройство {ip} удалено из белого списка'})
        else:
            return jsonify({'success': False, 'error': 'Устройство не найдено в белом списке'})
        
    except Exception as e:
        print(f"[WEB API] ❌ Ошибка удаления из белого списка: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/add_to_whitelist', methods=['POST'])
def api_add_to_whitelist():
    """API для добавления устройства в белый список"""
    try:
        data = request.get_json()
        ip = data.get('ip', '')
        mac = data.get('mac', '')
        
        if not ip or not mac:
            return jsonify({'success': False, 'error': 'Не указан IP или MAC адрес'})
        
        database.add_allowed_device(ip, mac)
        database.log_connection(ip, mac, 0, "ADDED_TO_WHITELIST_MANUAL")
        
        print(f"[WEB API] ➕ Устройство {ip} добавлено в белый список")
        
        return jsonify({
            'success': True, 
            'message': f'Устройство {ip} добавлено в белый список',
            'ip': ip,
            'mac': mac
        })
        
    except Exception as e:
        print(f"[WEB API] ❌ Ошибка добавления в белый список: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

# ==================== УПРАВЛЕНИЕ ФАЕРВОЛОМ ====================

@app.route('/api/block_ip', methods=['POST'])
def api_block_ip():
    """API для блокировки IP"""
    data = request.get_json()
    ip = data.get('ip', '')
    reason = data.get('reason', 'Ручная блокировка через веб-интерфейс')
    
    if not ip:
        return jsonify({'success': False, 'error': 'Не указан IP адрес'})
    
    if firewall.block_ip(ip, reason):
        auto_blocker.blocked_ips.add(ip)
        return jsonify({'success': True, 'message': f'IP {ip} заблокирован'})
    else:
        return jsonify({'success': False, 'error': 'Ошибка блокировки'})

@app.route('/api/unblock_ip', methods=['POST'])
def api_unblock_ip():
    """API для разблокировки IP"""
    data = request.get_json()
    ip = data.get('ip', '')
    
    if not ip:
        return jsonify({'success': False, 'error': 'Не указан IP адрес'})
    
    # 1. Разблокируем в фаерволе
    firewall.unblock_ip(ip)
    
    # 2. Удаляем из auto_blocker
    if ip in auto_blocker.blocked_ips:
        auto_blocker.blocked_ips.remove(ip)
    
    # 3. Ищем device_id по IP для очистки
    conn = sqlite3.connect(config.DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM pending_devices WHERE ip = ?", (ip,))
    device_row = cursor.fetchone()
    conn.close()
    
    if device_row:
        device_id = device_row[0]
        auto_blocker.approve_device(device_id)
    
    return jsonify({'success': True, 'message': f'IP {ip} разблокирован'})

# ==================== ДОПОЛНИТЕЛЬНЫЕ СТРАНИЦЫ ====================

@app.route('/logs')
def show_logs():
    """Логи подключений"""
    try:
        conn = sqlite3.connect(config.DB_NAME)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT timestamp, ip, mac, port, action 
            FROM connection_log 
            ORDER BY timestamp DESC 
            LIMIT 50
        """)
        logs = cursor.fetchall()
        conn.close()
        
        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Журнал подключений</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                table { width: 100%; border-collapse: collapse; margin: 20px 0; }
                th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
                th { background-color: #f2f2f2; }
                tr.allowed { background-color: #d4edda; }
                tr.blocked { background-color: #f8d7da; }
                tr.pending { background-color: #fff3cd; }
            </style>
        </head>
        <body>
            <h2>📊 Журнал подключений</h2>
            <a href="/">← На главную</a>
            <table>
            <tr><th>Время</th><th>IP</th><th>MAC</th><th>Порт</th><th>Действие</th></tr>
        """
        
        for timestamp, ip, mac, port, action in logs:
            row_class = ""
            if "ALLOW" in action or "APPROVED" in action:
                row_class = "allowed"
            elif "BLOCK" in action or "ATTACK" in action:
                row_class = "blocked"
            elif "PENDING" in action:
                row_class = "pending"
            
            html += f"""
            <tr class="{row_class}">
                <td>{timestamp}</td>
                <td>{ip}</td>
                <td>{mac}</td>
                <td>{port}</td>
                <td>{action}</td>
            </tr>
            """
        
        html += """
            </table>
            <p>Показано последние 50 записей</p>
        </body>
        </html>
        """
        
        return html
        
    except Exception as e:
        return f"<h2>❌ Ошибка</h2><p>{e}</p><a href='/'>Назад</a>"

@app.route('/stats')
def show_stats():
    """Статистика"""
    try:
        conn = sqlite3.connect(config.DB_NAME)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM allowed_devices")
        allowed = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM pending_devices WHERE status='pending'")
        pending = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM connection_log")
        total = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM connection_log WHERE action LIKE '%BLOCK%' OR action LIKE '%ATTACK%'")
        blocked = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM connection_log WHERE action LIKE '%ALLOW%' OR action LIKE '%APPROVED%'")
        allowed_connections = cursor.fetchone()[0]
        
        conn.close()
        
        effectiveness = 0
        if blocked + allowed_connections > 0:
            effectiveness = (blocked / (blocked + allowed_connections)) * 100
        
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Статистика</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .stats {{ background: #f8f9fa; padding: 20px; border-radius: 10px; margin: 20px 0; }}
                .stat-item {{ margin: 10px 0; padding: 10px; background: white; border-radius: 5px; }}
            </style>
        </head>
        <body>
            <h2>📈 Статистика системы</h2>
            <a href="/">← На главную</a>
            
            <div class="stats">
                <div class="stat-item"><strong>✅ Разрешённых устройств:</strong> {allowed}</div>
                <div class="stat-item"><strong>⏳ Ожидающих устройств:</strong> {pending}</div>
                <div class="stat-item"><strong>📝 Всего записей в логе:</strong> {total}</div>
                <div class="stat-item"><strong>🚫 Заблокированных атак:</strong> {blocked}</div>
                <div class="stat-item"><strong>📨 Успешных подключений:</strong> {allowed_connections}</div>
                <div class="stat-item"><strong>🎯 Эффективность защиты:</strong> {effectiveness:.1f}%</div>
            </div>
        </body>
        </html>
        """
        
    except Exception as e:
        return f"<h2>❌ Ошибка</h2><p>{e}</p><a href='/'>Назад</a>"

@app.route('/firewall')
def show_firewall():
    """Управление блокировками"""
    try:
        # Получаем заблокированные IP из обоих источников
        all_blocked = set()
        all_blocked.update(firewall.blocked_ips)
        all_blocked.update(auto_blocker.blocked_ips)
        blocked_ips = sorted(list(all_blocked))
        
        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Управление блокировками</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                .blocked-list { margin: 20px 0; padding: 15px; background: #f8f9fa; border-radius: 5px; }
                .blocked-item { padding: 8px; margin: 5px 0; background: white; border-left: 4px solid #dc3545; }
                button { margin-left: 10px; padding: 5px 10px; cursor: pointer; }
                .unblock-btn { background: #28a745; color: white; border: none; }
            </style>
        </head>
        <body>
            <h2>🔒 Управление блокировками</h2>
            <a href="/">← На главную</a>
            
            <h3>Заблокированные IP адреса:</h3>
        """
        
        if blocked_ips:
            html += "<div class='blocked-list'>"
            for ip in blocked_ips:
                html += f"""
                <div class="blocked-item">
                    {ip}
                    <button class="unblock-btn" onclick="unblockIP('{ip}')">🔓 Разблокировать</button>
                </div>
                """
            html += "</div>"
            html += f"<p>Всего заблокированных IP: {len(blocked_ips)}</p>"
        else:
            html += "<p>✅ Нет заблокированных IP адресов</p>"
        
        html += """
        <h3>Ручная блокировка IP:</h3>
        <div>
            <input type="text" id="ipToBlock" placeholder="192.168.1.100" />
            <input type="text" id="blockReason" placeholder="Причина блокировки" />
            <button onclick="blockIP()">🔒 Заблокировать</button>
        </div>
        
        <script>
        function unblockIP(ip) {
            if (confirm('Разблокировать IP ' + ip + '?')) {
                fetch('/api/unblock_ip', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ip: ip})
                })
                .then(response => response.json())
                .then(data => {
                    alert(data.message || 'IP разблокирован');
                    location.reload();
                })
                .catch(error => {
                    alert('Ошибка: ' + error);
                });
            }
        }
        
        function blockIP() {
            const ip = document.getElementById('ipToBlock').value;
            const reason = document.getElementById('blockReason').value;
            
            if (!ip) {
                alert('Введите IP адрес');
                return;
            }
            
            if (confirm('Заблокировать IP ' + ip + '?')) {
                fetch('/api/block_ip', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ip: ip, reason: reason})
                })
                .then(response => response.json())
                .then(data => {
                    alert(data.message || 'IP заблокирован');
                    location.reload();
                })
                .catch(error => {
                    alert('Ошибка: ' + error);
                });
            }
        }
        </script>
        </body>
        </html>
        """
        
        return html
        
    except Exception as e:
        return f"<h2>❌ Ошибка</h2><p>{e}</p><a href='/'>Назад</a>"

# ==================== ЗАПУСК СЕРВЕРА ====================

def start_web_interface():
    print(f"[WEB] 👉 Веб-интерфейс запущен! {config.BASE_WEB_URL}")
    print(f"[WEB] ⏸️  Для остановки нажмите Ctrl+C")
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)

if __name__ == '__main__':
    start_web_interface()