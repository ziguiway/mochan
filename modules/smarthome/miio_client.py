"""
米家设备控制客户端
使用 miio 协议直接控制米家智能设备
支持：灯、插座、空调、扫地机器人等
"""

import json
import time
import struct


class MiioClient:
    """米家设备控制客户端"""

    # miio 协议常量
    MIIO_PORT = 54321
    HELLO_PACKET = bytes.fromhex('21310020ffffffffffffffffffffffffffffffffffffffffffffffffffffffff')

    def __init__(self, ip=None, token=None):
        """
        初始化米家客户端

        参数:
            ip: 设备 IP 地址（可选，单设备控制）
            token: 设备 Token（可选，单设备控制）
        """
        self._ip = ip
        self._token = token
        self._devices = {}  # 设备列表
        self._device_id = None
        self._stamp = None

    def add_device(self, name, ip, token, model=None):
        """
        添加设备

        参数:
            name: 设备别名，如'客厅灯'
            ip: 设备 IP 地址
            token: 设备 Token
            model: 设备型号（可选）
        """
        self._devices[name] = {
            'ip': ip,
            'token': token,
            'model': model
        }

    def control(self, device_name, command, **params):
        """
        控制设备

        参数:
            device_name: 设备别名
            command: 命令（on/off/toggle/status）
            **params: 额外参数

        返回:
            (成功, 结果)
        """
        device = self._devices.get(device_name)
        if not device:
            return False, f"找不到设备：{device_name}"

        try:
            # 构建 miio 命令
            if command == 'on':
                return self._send_command(device, {'method': 'set_power', 'params': ['on']})
            elif command == 'off':
                return self._send_command(device, {'method': 'set_power', 'params': ['off']})
            elif command == 'toggle':
                # 先获取状态，然后切换
                success, status = self._get_status(device)
                if success:
                    current = status.get('power', 'off')
                    new_state = 'off' if current == 'on' else 'on'
                    return self._send_command(device, {'method': 'set_power', 'params': [new_state]})
            elif command == 'status':
                return self._get_status(device)
            else:
                return False, f"不支持的命令：{command}"

        except Exception as e:
            return False, f"控制失败：{str(e)}"

    def _send_command(self, device, command):
        """
        发送 miio 命令

        参数:
            device: 设备信息字典
            command: 命令字典

        返回:
            (成功, 结果)
        """
        try:
            import socket
            import hashlib

            ip = device['ip']
            token = device['token']

            # 先握手获取设备 ID 和时间戳
            success, handshake_data = self._handshake(ip)
            if not success:
                return False, handshake_data

            device_id = handshake_data['device_id']
            stamp = handshake_data['stamp']

            # 构建命令包
            command_json = json.dumps(command)
            packet = self._build_packet(token, device_id, stamp, command_json)

            # 发送命令
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(5)
            sock.sendto(packet, (ip, self.MIIO_PORT))

            data, addr = sock.recvfrom(1024)
            sock.close()

            if len(data) >= 32:
                # 解析响应
                response = self._parse_response(data, token)
                if response:
                    return True, response
                else:
                    return False, "解析响应失败"
            else:
                return False, "响应数据异常"

        except Exception as e:
            return False, f"通信失败：{str(e)}"

    def _handshake(self, ip):
        """
        与设备握手

        参数:
            ip: 设备 IP

        返回:
            (成功, {'device_id': ..., 'stamp': ...})
        """
        try:
            import socket

            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(5)

            # 发送握手包
            sock.sendto(self.HELLO_PACKET, (ip, self.MIIO_PORT))

            data, addr = sock.recvfrom(1024)
            sock.close()

            if len(data) >= 32:
                device_id = data[8:12]
                stamp = data[12:16]
                return True, {
                    'device_id': device_id,
                    'stamp': stamp
                }
            else:
                return False, "握手响应异常"

        except Exception as e:
            return False, f"握手失败：{str(e)}"

    def _build_packet(self, token, device_id, stamp, data):
        """
        构建 miio 协议数据包

        参数:
            token: 设备 Token
            device_id: 设备 ID
            stamp: 时间戳
            data: JSON 数据

        返回:
            数据包字节
        """
        import hashlib

        # 将 token 转为字节
        token_bytes = bytes.fromhex(token.replace(' ', ''))

        # 构建头部
        magic = b'!1'
        length = 32 + len(data.encode('utf-8'))
        unknown = b'\x00\x00'
        device_id_bytes = device_id if isinstance(device_id, bytes) else bytes.fromhex(device_id)
        stamp_bytes = stamp if isinstance(stamp, bytes) else struct.pack('>I', int(stamp.hex(), 16) if isinstance(stamp, bytes) else stamp)

        # 计算 MD5 校验
        header = magic + struct.pack('>H', length) + unknown + device_id_bytes + stamp_bytes
        checksum = hashlib.md5(header + token_bytes + data.encode('utf-8')).digest()

        return header + checksum + data.encode('utf-8')

    def _parse_response(self, data, token):
        """
        解析 miio 响应

        参数:
            data: 响应数据
            token: 设备 Token

        返回:
            解析后的字典
        """
        try:
            if len(data) > 32:
                json_data = data[32:].decode('utf-8')
                return json.loads(json_data)
            return None
        except:
            return None

    def _get_status(self, device):
        """获取设备状态"""
        return self._send_command(device, {'method': 'get_status', 'params': []})

    def discover_devices(self, timeout=5):
        """
        发现局域网内的米家设备

        参数:
            timeout: 超时时间（秒）

        返回:
            设备列表 [{'ip': ..., 'device_id': ..., 'raw': ...}]
        """
        try:
            import socket

            devices = []
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.settimeout(timeout)

            # 发送发现广播
            sock.sendto(self.HELLO_PACKET, ('255.255.255.255', self.MIIO_PORT))

            start_time = time.time()
            while time.time() - start_time < timeout:
                try:
                    data, addr = sock.recvfrom(1024)
                    if len(data) >= 32:
                        ip = addr[0]
                        device_id = data[8:12].hex()
                        stamp = data[12:16].hex()

                        devices.append({
                            'ip': ip,
                            'device_id': device_id,
                            'stamp': stamp,
                            'raw': data.hex()
                        })
                except socket.timeout:
                    break
                except:
                    continue

            sock.close()
            return devices

        except Exception as e:
            print(f"发现设备失败: {e}")
            return []

    def get_device_info(self, ip, token):
        """
        获取设备详细信息

        参数:
            ip: 设备 IP
            token: 设备 Token

        返回:
            (成功, 设备信息字典)
        """
        device = {'ip': ip, 'token': token}
        success, result = self._send_command(device, {'method': 'miIO.info', 'params': []})

        if success and isinstance(result, dict):
            info = result.get('result', {})
            return True, {
                'model': info.get('model', 'unknown'),
                'fw_version': info.get('fw_ver', 'unknown'),
                'hw_version': info.get('hw_ver', 'unknown'),
                'mac': info.get('mac', 'unknown'),
                'wifi_fw': info.get('wifi_fw_ver', 'unknown'),
            }
        else:
            return False, result


class MiioDevice:
    """米家设备基类"""

    def __init__(self, ip, token, model=None):
        self.ip = ip
        self.token = token
        self.model = model
        self._client = MiioClient()
        self._client.add_device('default', ip, token, model)

    def on(self):
        """打开设备"""
        return self._client.control('default', 'on')

    def off(self):
        """关闭设备"""
        return self._client.control('default', 'off')

    def status(self):
        """获取状态"""
        return self._client.control('default', 'status')


class MiioLight(MiioDevice):
    """米家灯"""

    def set_brightness(self, brightness):
        """
        设置亮度

        参数:
            brightness: 亮度 0-100
        """
        return self._client._send_command(
            {'ip': self.ip, 'token': self.token},
            {'method': 'set_bright', 'params': [brightness]}
        )

    def set_color_temp(self, color_temp):
        """
        设置色温

        参数:
            color_temp: 色温 2700-6500
        """
        return self._client._send_command(
            {'ip': self.ip, 'token': self.token},
            {'method': 'set_ct_abx', 'params': [color_temp, 'smooth', 500]}
        )


class MiioPlug(MiioDevice):
    """米家智能插座"""
    pass


class MiioAirConditioner(MiioDevice):
    """米家空调伴侣"""

    def set_temperature(self, temperature):
        """
        设置温度

        参数:
            temperature: 温度 16-30
        """
        return self._client._send_command(
            {'ip': self.ip, 'token': self.token},
            {'method': 'set_temp', 'params': [temperature]}
        )

    def set_mode(self, mode):
        """
        设置模式

        参数:
            mode: cool/heat/dry/fan/auto
        """
        return self._client._send_command(
            {'ip': self.ip, 'token': self.token},
            {'method': 'set_mode', 'params': [mode]}
        )
