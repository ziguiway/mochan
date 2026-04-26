import network
import socket
import json

class WebServer:
    """Web 服务器 - 提供远程控制界面和配置管理"""

    def __init__(self, config_manager=None, port=80, ssid='mochan', password='',
                 web_root='/web'):
        """
        初始化 Web 服务器

        参数:
            config_manager: 配置管理器实例
            port: 服务器端口
            ssid: WiFi 热点名称
            password: WiFi 密码
            web_root: 网页文件根目录
        """
        self._port = port
        self._ssid = ssid
        self._password = password
        self._server = None
        self._ap = None
        self._config = config_manager
        self._web_root = web_root

        # 回调函数
        self.on_move_forward = None
        self.on_move_backward = None
        self.on_move_left = None
        self.on_move_right = None
        self.on_stop = None
        self.on_mode_change = None
        self.on_config_change = None

    def start(self):
        """启动 WiFi 热点和 Web 服务器"""
        # 设置 WiFi 热点
        self._ap = network.WLAN(network.AP_IF)
        self._ap.active(True)
        self._ap.config(essid=self._ssid, password=self._password)

        # 启动服务器
        addr = socket.getaddrinfo('0.0.0.0', self._port)[0][-1]
        self._server = socket.socket()
        self._server.bind(addr)
        self._server.listen(5)
        self._server.setblocking(False)

        print(f'WiFi 热点已启动: {self._ssid}')
        print(f'Web 服务器运行在端口 {self._port}')
        print(f'配置页面: http://192.168.4.1')

    def stop(self):
        """停止服务器"""
        if self._server:
            self._server.close()
            self._server = None
        if self._ap:
            self._ap.active(False)
            self._ap = None

    def handle_client(self):
        """处理客户端请求（非阻塞）"""
        if not self._server:
            return

        try:
            client, addr = self._server.accept()
            self._process_request(client)
        except OSError:
            pass

    def _process_request(self, client):
        """处理 HTTP 请求"""
        try:
            request = client.recv(2048).decode('utf-8')
            lines = request.split('\r\n')

            if len(lines) > 0:
                first_line = lines[0]
                parts = first_line.split(' ')

                if len(parts) >= 2:
                    method = parts[0]
                    path = parts[1]
                    self._route(method, path, request, client)

        except Exception as e:
            print(f"处理请求错误: {e}")
        finally:
            client.close()

    def _route(self, method, path, request, client):
        """路由处理"""
        # API 路由
        if path == '/api/config/current':
            self._handle_get_config(client)
        elif path == '/api/config/basic' and method == 'POST':
            self._handle_save_basic(request, client)
        elif path == '/api/config/advanced' and method == 'POST':
            self._handle_save_advanced(request, client)
        elif path == '/api/smarthome/discover':
            self._handle_discover_devices(client)
        elif path == '/api/smarthome/devices':
            self._handle_get_devices(client)
        elif path == '/api/smarthome/add' and method == 'POST':
            self._handle_add_device(request, client)
        elif path == '/api/smarthome/control' and method == 'POST':
            self._handle_control_device(request, client)
        elif path == '/api/wifi/connect' and method == 'POST':
            self._handle_wifi_connect(request, client)
        elif path == '/api/wifi/status':
            self._handle_wifi_status(client)
        elif path == '/api/wifi/scan':
            self._handle_wifi_scan(client)
        # 静态文件路由
        elif path == '/' or path == '/index.html':
            self._send_file(client, 'index.html', 'text/html')
        elif path == '/app.js':
            self._send_file(client, 'app.js', 'application/javascript')
        elif path == '/style.css':
            self._send_file(client, 'style.css', 'text/css')
        # 控制路由
        elif path == '/f':
            self._trigger_callback(self.on_move_forward)
            self._send_json(client, {'success': True})
        elif path == '/b':
            self._trigger_callback(self.on_move_backward)
            self._send_json(client, {'success': True})
        elif path == '/l':
            self._trigger_callback(self.on_move_left)
            self._send_json(client, {'success': True})
        elif path == '/r':
            self._trigger_callback(self.on_move_right)
            self._send_json(client, {'success': True})
        elif path == '/s':
            self._trigger_callback(self.on_stop)
            self._send_json(client, {'success': True})
        elif path == '/mode_off':
            self._trigger_callback(self.on_mode_change, 'off')
            self._send_json(client, {'success': True})
        elif path == '/mode_soft':
            self._trigger_callback(self.on_mode_change, 'soft')
            self._send_json(client, {'success': True})
        elif path == '/mode_normal':
            self._trigger_callback(self.on_mode_change, 'normal')
            self._send_json(client, {'success': True})
        else:
            self._send_file(client, 'index.html', 'text/html')

    def _send_file(self, client, filename, content_type):
        """发送静态文件"""
        try:
            # 防止路径遍历攻击
            import os
            filepath = self._web_root + '/' + filename
            # 规范化路径并检查是否在 web_root 内
            real_path = os.path.normpath(filepath)
            real_root = os.path.normpath(self._web_root)
            if not real_path.startswith(real_root):
                print(f"非法路径访问: {filename}")
                self._send_404(client)
                return

            # MicroPython 的 open() 不支持 encoding 参数
            with open(filepath, 'r') as f:
                content = f.read()

            response = 'HTTP/1.1 200 OK\r\n'
            response += f'Content-Type: {content_type}; charset=utf-8\r\n'
            response += f'Content-Length: {len(content)}\r\n'
            response += '\r\n'
            response += content
            self._send_all(client, response.encode())
        except Exception as e:
            print(f"读取文件失败: {e}")
            self._send_404(client)

    def _send_404(self, client):
        """发送 404 响应"""
        client.send(b'HTTP/1.1 404 Not Found\r\n\r\n')

    def _handle_get_config(self, client):
        """获取当前配置"""
        config = {}
        if self._config:
            try:
                config = self._config.get_all()
            except Exception as e:
                print(f"获取配置失败: {e}")

        # 添加一些默认值
        defaults = {
            'wifi_ssid': 'mochan',
            'voice_enabled': True,
            'llm_enabled': True,
            'tts_enabled': True,
            'asr_enabled': True,
            'personality': 'cute',
            'wake_words': '莫酱,小莫',
            'llm_api_type': 'custom',
            'llm_model': 'kimi-k2.5',
            'tts_api_type': 'manbo',
            'tts_voice': 'zh-CN-XiaoxiaoNeural',
            'default_city': '北京',
            'pin_motor_lf': 0,
            'pin_motor_rf': 2,
            'pin_oled_sda': 8,
            'pin_oled_scl': 9
        }

        # 合并配置
        for key, value in defaults.items():
            if key not in config or config[key] is None:
                config[key] = value

        self._send_json(client, config)

    def _handle_save_basic(self, request, client):
        """保存基础配置"""
        try:
            # 解析 JSON 数据
            body = self._parse_body(request)
            data = json.loads(body) if body else {}

            if self._config:
                # 保存 WiFi 配置
                if 'wifi_ssid' in data:
                    self._config.set('wifi_ssid', data['wifi_ssid'])
                if 'wifi_password' in data:
                    self._config.set('wifi_password', data['wifi_password'])

                # 保存功能开关
                self._config.set('voice_enabled', data.get('voice_enabled', True))
                self._config.set('llm_enabled', data.get('llm_enabled', True))
                self._config.set('tts_enabled', data.get('tts_enabled', True))
                self._config.set('asr_enabled', data.get('asr_enabled', True))

                # 保存性格和唤醒词
                self._config.set('personality', data.get('personality', 'cute'))
                self._config.set('wake_words', data.get('wake_words', '莫酱,小莫'))

                # 保存到文件
                self._config.save()

            # 触发配置变更回调
            self._trigger_callback(self.on_config_change, 'basic', data)

            self._send_json(client, {'success': True, 'message': '基础设置已保存'})
        except Exception as e:
            self._send_json(client, {'success': False, 'message': f'保存失败: {str(e)}'})

    def _handle_save_advanced(self, request, client):
        """保存高级配置"""
        try:
            body = self._parse_body(request)
            data = json.loads(body) if body else {}

            if self._config:
                # LLM 配置
                if 'llm_api_type' in data:
                    self._config.set('llm_api_type', data['llm_api_type'])
                if 'llm_api_key' in data:
                    self._config.set('llm_api_key', data['llm_api_key'])
                if 'llm_api_url' in data:
                    self._config.set('llm_api_url', data['llm_api_url'])
                if 'llm_model' in data:
                    self._config.set('llm_model', data['llm_model'])

                # TTS 配置
                if 'tts_api_type' in data:
                    self._config.set('tts_api_type', data['tts_api_type'])
                if 'tts_voice' in data:
                    self._config.set('tts_voice', data['tts_voice'])

                # ASR 配置
                if 'asr_api_key' in data:
                    self._config.set('asr_api_key', data['asr_api_key'])
                if 'asr_secret_key' in data:
                    self._config.set('asr_secret_key', data['asr_secret_key'])

                # 天气配置
                if 'weather_api_key' in data:
                    self._config.set('weather_api_key', data['weather_api_key'])
                if 'default_city' in data:
                    self._config.set('default_city', data['default_city'])

                # 引脚配置
                if 'pin_motor_lf' in data:
                    self._config.set('motor_lf', data['pin_motor_lf'])
                if 'pin_motor_rf' in data:
                    self._config.set('motor_rf', data['pin_motor_rf'])
                if 'pin_oled_sda' in data:
                    self._config.set('oled_sda', data['pin_oled_sda'])
                if 'pin_oled_scl' in data:
                    self._config.set('oled_scl', data['pin_oled_scl'])

                self._config.save()

            self._trigger_callback(self.on_config_change, 'advanced', data)
            self._send_json(client, {'success': True, 'message': '高级设置已保存'})
        except Exception as e:
            self._send_json(client, {'success': False, 'message': f'保存失败: {str(e)}'})

    def _parse_body(self, request):
        """解析请求体"""
        if '\r\n\r\n' in request:
            header, body = request.split('\r\n\r\n', 1)
            return body
        return ''

    def _handle_discover_devices(self, client):
        """发现米家设备"""
        try:
            from modules.smarthome.controller import SmartHomeController
            controller = SmartHomeController(backend='miio', config={})
            devices = controller.discover_miio_devices(timeout=5)

            self._send_json(client, {
                'success': True,
                'devices': devices,
                'count': len(devices)
            })
        except Exception as e:
            self._send_json(client, {
                'success': False,
                'message': f'发现设备失败: {str(e)}'
            })

    def _handle_get_devices(self, client):
        """获取已配置的设备列表"""
        try:
            devices = []
            if self._config:
                miio_devices = self._config.get('miio_devices', {})
                for name, info in miio_devices.items():
                    devices.append({
                        'name': name,
                        'ip': info.get('ip', ''),
                        'model': info.get('model', 'unknown')
                    })

            self._send_json(client, {
                'success': True,
                'devices': devices,
                'count': len(devices)
            })
        except Exception as e:
            self._send_json(client, {
                'success': False,
                'message': f'获取设备失败: {str(e)}'
            })

    def _handle_add_device(self, request, client):
        """添加设备"""
        try:
            body = self._parse_body(request)
            data = json.loads(body) if body else {}

            name = data.get('name')
            ip = data.get('ip')
            token = data.get('token')
            model = data.get('model', '')

            if not name or not ip or not token:
                self._send_json(client, {
                    'success': False,
                    'message': '缺少必要参数：name, ip, token'
                })
                return

            if self._config:
                miio_devices = self._config.get('miio_devices', {})
                miio_devices[name] = {
                    'ip': ip,
                    'token': token,
                    'model': model
                }
                self._config.set('miio_devices', miio_devices)
                self._config.save()

            self._send_json(client, {
                'success': True,
                'message': f'设备 {name} 已添加'
            })
        except Exception as e:
            self._send_json(client, {
                'success': False,
                'message': f'添加设备失败: {str(e)}'
            })

    def _handle_control_device(self, request, client):
        """控制设备"""
        try:
            body = self._parse_body(request)
            data = json.loads(body) if body else {}

            device_name = data.get('device')
            action = data.get('action', 'on')

            if not device_name:
                self._send_json(client, {
                    'success': False,
                    'message': '缺少设备名称'
                })
                return

            from modules.smarthome.controller import SmartHomeController
            controller = SmartHomeController(backend='miio', config=self._config.get_all() if self._config else {})
            success, message = controller.control(device_name, action)

            self._send_json(client, {
                'success': success,
                'message': message
            })
        except Exception as e:
            self._send_json(client, {
                'success': False,
                'message': f'控制设备失败: {str(e)}'
            })

    def _handle_wifi_connect(self, request, client):
        """处理 WiFi 连接请求"""
        try:
            body = self._parse_body(request)
            data = json.loads(body) if body else {}

            ssid = data.get('ssid')
            password = data.get('password', '')

            if not ssid:
                self._send_json(client, {
                    'success': False,
                    'message': '缺少 WiFi 名称'
                })
                return

            # 使用 WiFiManager 连接
            from modules.wifi_manager import WiFiManager
            wifi = WiFiManager()

            # 先保存配置
            wifi.save_wifi_config(ssid, password)

            # 尝试连接
            success = wifi.connect_sta(ssid, password)

            if success:
                ip = wifi.get_ip()
                self._send_json(client, {
                    'success': True,
                    'message': f'已连接到 {ssid}',
                    'ip': ip
                })
            else:
                self._send_json(client, {
                    'success': False,
                    'message': '连接失败，请检查 WiFi 名称和密码'
                })

        except Exception as e:
            self._send_json(client, {
                'success': False,
                'message': f'连接失败: {str(e)}'
            })

    def _handle_wifi_status(self, client):
        """获取 WiFi 状态"""
        try:
            from modules.wifi_manager import WiFiManager
            wifi = WiFiManager()
            status = wifi.get_status()

            self._send_json(client, {
                'success': True,
                'status': status
            })
        except Exception as e:
            self._send_json(client, {
                'success': False,
                'message': f'获取状态失败: {str(e)}'
            })

    def _handle_wifi_scan(self, client):
        """扫描可用 WiFi"""
        try:
            from modules.wifi_manager import WiFiManager
            wifi = WiFiManager()
            networks = wifi.scan_networks()

            self._send_json(client, {
                'success': True,
                'networks': networks
            })
        except Exception as e:
            self._send_json(client, {
                'success': False,
                'message': f'扫描失败: {str(e)}'
            })

    def _send_json(self, client, data):
        """发送 JSON 响应"""
        body = json.dumps(data)
        response = 'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n\r\n' + body
        self._send_all(client, response.encode())

    def _send_all(self, client, data):
        """发送所有数据（处理发送不完整的情况）"""
        total_sent = 0
        while total_sent < len(data):
            sent = client.send(data[total_sent:])
            if sent == 0:
                raise RuntimeError("socket 连接断开")
            total_sent += sent

    def _trigger_callback(self, callback, *args):
        """触发回调函数"""
        if callback:
            try:
                if args:
                    callback(*args)
                else:
                    callback()
            except Exception as e:
                print(f"回调执行错误: {e}")
