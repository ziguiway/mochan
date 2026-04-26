"""
WiFi 管理器
管理 ESP32 的 WiFi 连接
支持 AP 模式（配网）和 STA 模式（连接路由器）
"""

import network
import time
import json
import os


class WiFiManager:
    """WiFi 管理器"""

    MODE_AP = 'ap'          # 热点模式（配网）
    MODE_STA = 'sta'        #  station 模式（连接路由器）
    MODE_APSTA = 'apsta'    # 混合模式

    def __init__(self, config=None):
        """
        初始化 WiFi 管理器

        参数:
            config: 配置字典
        """
        self._config = config or {}
        self._sta = network.WLAN(network.STA_IF)
        self._ap = network.WLAN(network.AP_IF)
        self._mode = self.MODE_AP
        self._connected = False
        self._ap_ssid = 'mochan'
        self._ap_password = ''  # 默认无密码，方便配网

        # 保存配网信息的文件
        self._wifi_config_file = '/wifi_config.json'

    def start_ap_mode(self, ssid=None, password=None):
        """
        启动 AP 模式（热点）

        参数:
            ssid: 热点名称
            password: 热点密码

        返回:
            是否成功
        """
        try:
            # 关闭 STA
            self._sta.active(False)

            # 启动 AP
            self._ap.active(True)
            ssid = ssid or self._ap_ssid
            password = password or self._ap_password

            if password:
                self._ap.config(essid=ssid, password=password, authmode=network.AUTH_WPA_WPA2_PSK)
            else:
                self._ap.config(essid=ssid, authmode=network.AUTH_OPEN)

            self._mode = self.MODE_AP
            print(f"AP 模式已启动: {ssid}")
            print(f"IP: {self._ap.ifconfig()[0]}")
            return True

        except Exception as e:
            print(f"启动 AP 模式失败: {e}")
            return False

    def connect_sta(self, ssid, password, timeout=20):
        """
        连接 WiFi（STA 模式）

        参数:
            ssid: WiFi 名称
            password: WiFi 密码
            timeout: 超时时间（秒）

        返回:
            是否成功
        """
        try:
            print(f"正在连接 WiFi: {ssid}...")

            # 激活 STA
            self._sta.active(True)

            # 如果已经连接，先断开
            if self._sta.isconnected():
                self._sta.disconnect()
                time.sleep(1)

            # 连接 WiFi
            self._sta.connect(ssid, password)

            # 等待连接
            for i in range(timeout * 2):
                if self._sta.isconnected():
                    self._connected = True
                    self._mode = self.MODE_STA

                    ip = self._sta.ifconfig()[0]
                    print(f"WiFi 连接成功！")
                    print(f"IP: {ip}")
                    print(f"网关: {self._sta.ifconfig()[2]}")
                    return True

                time.sleep(0.5)
                print(f"等待连接... {i+1}/{timeout*2}")

            print("WiFi 连接超时")
            self._connected = False
            return False

        except Exception as e:
            print(f"连接 WiFi 失败: {e}")
            self._connected = False
            return False

    def auto_connect(self):
        """
        自动连接已保存的 WiFi

        返回:
            是否成功
        """
        wifi_config = self.load_wifi_config()

        if wifi_config and wifi_config.get('ssid'):
            print(f"尝试连接已保存的 WiFi: {wifi_config['ssid']}")
            success = self.connect_sta(wifi_config['ssid'], wifi_config['password'])

            if success:
                return True
            else:
                print("自动连接失败，进入配网模式")
                return False
        else:
            print("未找到 WiFi 配置，进入配网模式")
            return False

    def save_wifi_config(self, ssid, password):
        """
        保存 WiFi 配置

        参数:
            ssid: WiFi 名称
            password: WiFi 密码

        返回:
            是否成功
        """
        try:
            config = {
                'ssid': ssid,
                'password': password,
                'saved_at': time.time()
            }

            with open(self._wifi_config_file, 'w') as f:
                json.dump(config, f)

            print(f"WiFi 配置已保存: {ssid}")
            return True

        except Exception as e:
            print(f"保存 WiFi 配置失败: {e}")
            return False

    def load_wifi_config(self):
        """
        加载 WiFi 配置

        返回:
            配置字典或 None
        """
        try:
            if self._wifi_config_file in os.listdir('/'):
                with open(self._wifi_config_file, 'r') as f:
                    config = json.load(f)
                return config
            return None

        except Exception as e:
            print(f"加载 WiFi 配置失败: {e}")
            return None

    def clear_wifi_config(self):
        """
        清除 WiFi 配置

        返回:
            是否成功
        """
        try:
            if self._wifi_config_file in os.listdir('/'):
                os.remove(self._wifi_config_file)
                print("WiFi 配置已清除")
            return True

        except Exception as e:
            print(f"清除 WiFi 配置失败: {e}")
            return False

    def is_connected(self):
        """检查是否已连接 WiFi"""
        if self._mode == self.MODE_STA:
            return self._sta.isconnected()
        return False

    def get_ip(self):
        """获取当前 IP 地址"""
        if self._mode == self.MODE_STA and self._sta.isconnected():
            return self._sta.ifconfig()[0]
        elif self._mode == self.MODE_AP:
            return self._ap.ifconfig()[0]
        return None

    def get_mode(self):
        """获取当前模式"""
        return self._mode

    def scan_networks(self):
        """
        扫描可用的 WiFi 网络

        返回:
            网络列表 [{'ssid': ..., 'rssi': ..., 'channel': ...}]
        """
        try:
            self._sta.active(True)
            networks = self._sta.scan()

            result = []
            for net in networks:
                ssid = net[0].decode('utf-8') if isinstance(net[0], bytes) else net[0]
                result.append({
                    'ssid': ssid,
                    'rssi': net[3],      # 信号强度
                    'channel': net[2],   # 信道
                    'security': net[4]   # 加密方式
                })

            # 按信号强度排序
            result.sort(key=lambda x: x['rssi'], reverse=True)
            return result

        except Exception as e:
            print(f"扫描 WiFi 失败: {e}")
            return []

    def disconnect(self):
        """断开 WiFi 连接"""
        if self._sta.isconnected():
            self._sta.disconnect()
            self._connected = False
            print("WiFi 已断开")

    def get_status(self):
        """
        获取 WiFi 状态

        返回:
            状态字典
        """
        status = {
            'mode': self._mode,
            'connected': self.is_connected(),
            'ip': self.get_ip(),
        }

        if self._mode == self.MODE_STA:
            status['ssid'] = self._sta.config('essid') if self._sta.isconnected() else None
            status['rssi'] = self._sta.status('rssi') if self._sta.isconnected() else None

        return status
