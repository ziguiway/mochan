"""
智能家居控制器
支持多种接入方式：Home Assistant / 米家 miio / HomeKit
"""

import json
import time


class SmartHomeController:
    """智能家居控制器"""

    # 接入方式
    BACKEND_HA = 'homeassistant'      # Home Assistant
    BACKEND_MIIO = 'miio'             # 米家 miio 协议
    BACKEND_HOMEKIT = 'homekit'       # HomeKit 协议

    def __init__(self, backend=None, config=None):
        """
        初始化智能家居控制器

        参数:
            backend: 接入方式 ('homeassistant', 'miio', 'homekit')
            config: 配置字典
        """
        self._config = config or {}
        self._backend = backend or self._config.get('smarthome_backend', self.BACKEND_MIIO)

        # 初始化对应的后端
        self._ha_controller = None
        self._miio_controller = None
        self._homekit_controller = None

        if self._backend == self.BACKEND_HA:
            self._init_ha()
        elif self._backend == self.BACKEND_MIIO:
            self._init_miio()
        elif self._backend == self.BACKEND_HOMEKIT:
            self._init_homekit()

        # 设备别名映射（简化用户指令）
        self._device_aliases = {
            # 灯光
            '灯': 'light.living_room_light',
            '客厅灯': 'light.living_room_light',
            '卧室灯': 'light.bedroom_light',
            '厨房灯': 'light.kitchen_light',
            '台灯': 'light.desk_lamp',
            # 开关
            '插座': 'switch.living_room_socket',
            '电视': 'switch.tv',
            # 空调
            '空调': 'climate.living_room_ac',
            '客厅空调': 'climate.living_room_ac',
            '卧室空调': 'climate.bedroom_ac',
            # 窗帘
            '窗帘': 'cover.living_room_curtain',
            '客厅窗帘': 'cover.living_room_curtain',
        }

        # 动作映射
        self._action_map = {
            '开': 'turn_on',
            '打开': 'turn_on',
            '关': 'turn_off',
            '关闭': 'turn_off',
            'toggle': 'toggle',
        }

    def _init_ha(self):
        """初始化 Home Assistant 后端"""
        ha_url = self._config.get('ha_url', '')
        ha_token = self._config.get('ha_token', '')
        if ha_url and ha_token:
            self._ha_controller = HomeAssistantController(ha_url, ha_token)

    def _init_miio(self):
        """初始化米家 miio 后端"""
        from .miio_client import MiioClient
        self._miio_controller = MiioClient()

        # 从配置加载设备
        devices = self._config.get('miio_devices', {})
        for name, device_info in devices.items():
            self._miio_controller.add_device(
                name,
                device_info['ip'],
                device_info['token'],
                device_info.get('model')
            )

    def _init_homekit(self):
        """初始化 HomeKit 后端"""
        # HomeKit 实现较复杂，需要 HAP 协议
        # 这里预留接口
        self._homekit_controller = None

    def set_alias(self, name, entity_id):
        """
        设置设备别名

        参数:
            name: 别名
            entity_id: 设备 ID
        """
        self._device_aliases[name] = entity_id

    def control(self, device_name, action, **kwargs):
        """
        控制设备

        参数:
            device_name: 设备名称（别名）
            action: 动作（开/关/打开/关闭）
            **kwargs: 额外参数（如温度、亮度等）

        返回:
            (成功, 回复文本)
        """
        if not self.is_enabled():
            return False, "智能家居功能未配置"

        # 根据后端调用对应控制器
        if self._backend == self.BACKEND_HA and self._ha_controller:
            return self._ha_controller.control(device_name, action, **kwargs)
        elif self._backend == self.BACKEND_MIIO and self._miio_controller:
            return self._miio_control(device_name, action, **kwargs)
        elif self._backend == self.BACKEND_HOMEKIT and self._homekit_controller:
            return False, "HomeKit 后端尚未实现"
        else:
            return False, "智能家居后端未初始化"

    def _miio_control(self, device_name, action, **kwargs):
        """使用 miio 控制设备"""
        # 转换动作
        miio_action = 'on' if action in ['开', '打开', 'turn_on'] else 'off'

        success, result = self._miio_controller.control(device_name, miio_action)

        if success:
            action_text = '打开' if miio_action == 'on' else '关闭'
            return True, f"已{action_text}{device_name}"
        else:
            return False, f"控制失败：{result}"

    def parse_command(self, text):
        """
        解析自然语言控制指令

        参数:
            text: 用户输入，如"开灯"、"打开客厅灯"、"空调26度"

        返回:
            (device_name, action, params) 或 None
        """
        text = text.strip().lower()

        # 匹配 "开XX" / "打开XX"
        import ure

        # 模式1: 打开/开 + 设备名
        match = ure.search(r'(打开|开|关|关闭)(\S+)', text)
        if match:
            action = match.group(1)
            device = match.group(2)
            return (device, action, {})

        # 模式2: 设备名 + 打开/关
        match = ure.search(r'(\S+)(打开|开|关|关闭)', text)
        if match:
            device = match.group(1)
            action = match.group(2)
            return (device, action, {})

        # 模式3: XX温度/亮度设置
        match = ure.search(r'(\S+)(\d+)度', text)
        if match:
            device = match.group(1)
            value = int(match.group(2))
            # 判断是温度还是亮度
            if '空调' in text or '暖气' in text:
                return (device, 'turn_on', {'temperature': value})
            elif '灯' in text:
                return (device, 'turn_on', {'brightness_pct': value})

        return None

    def execute_command(self, text):
        """
        执行自然语言控制指令

        参数:
            text: 用户输入

        返回:
            回复文本
        """
        parsed = self.parse_command(text)
        if not parsed:
            return None

        device_name, action, params = parsed
        success, reply = self.control(device_name, action, **params)
        return reply if success else None

    def get_device_list(self):
        """
        获取已配置的设备列表

        返回:
            设备列表字符串
        """
        if self._backend == self.BACKEND_MIIO and self._miio_controller:
            devices = list(self._miio_controller._devices.keys())
            if not devices:
                return "未配置任何米家设备"
            return "已配置的米家设备：\n" + "\n".join(f"• {name}" for name in devices)
        else:
            if not self._device_aliases:
                return "未配置任何设备"
            return "已配置的设备：\n" + "\n".join(f"• {name}" for name in self._device_aliases.keys())

    def is_enabled(self):
        """检查是否已启用"""
        if self._backend == self.BACKEND_HA:
            return self._ha_controller is not None
        elif self._backend == self.BACKEND_MIIO:
            return self._miio_controller is not None and len(self._miio_controller._devices) > 0
        elif self._backend == self.BACKEND_HOMEKIT:
            return self._homekit_controller is not None
        return False

    def discover_miio_devices(self, timeout=5):
        """
        发现米家设备（仅 miio 模式）

        参数:
            timeout: 发现超时时间（秒）

        返回:
            发现的设备列表 [{'ip': ..., 'device_id': ...}]
        """
        if self._backend == self.BACKEND_MIIO and self._miio_controller:
            devices = self._miio_controller.discover_devices(timeout)
            return devices
        return []

    def add_discovered_device(self, name, ip, token, model=None):
        """
        添加发现的设备到配置

        参数:
            name: 设备别名
            ip: 设备 IP
            token: 设备 Token
            model: 设备型号（可选）

        返回:
            是否成功
        """
        if self._backend == self.BACKEND_MIIO and self._miio_controller:
            self._miio_controller.add_device(name, ip, token, model)
            return True
        return False

    def get_device_info(self, ip, token):
        """
        获取设备详细信息

        参数:
            ip: 设备 IP
            token: 设备 Token

        返回:
            (成功, 设备信息)
        """
        if self._backend == self.BACKEND_MIIO and self._miio_controller:
            return self._miio_controller.get_device_info(ip, token)
        return False, "不支持此功能"


class HomeAssistantController:
    """Home Assistant 控制器"""

    def __init__(self, ha_url, ha_token):
        self._ha_url = ha_url
        self._ha_token = ha_token

    def control(self, device_name, action, **kwargs):
        """控制设备"""
        import urequests

        # 查找 entity_id
        entity_id = self._device_aliases.get(device_name)
        if not entity_id:
            return False, f"找不到设备：{device_name}"

        # 转换动作
        ha_action = 'turn_on' if action in ['开', '打开'] else 'turn_off'

        domain = entity_id.split('.')[0]
        url = f"{self._ha_url}/api/services/{domain}/{ha_action}"

        headers = {
            'Authorization': f'Bearer {self._ha_token}',
            'Content-Type': 'application/json',
        }

        data = {'entity_id': entity_id}
        data.update(kwargs)

        try:
            response = urequests.post(url, headers=headers, json=data, timeout=10)
            if response.status_code == 200:
                return True, f"已{'打开' if ha_action == 'turn_on' else '关闭'}{device_name}"
            else:
                return False, f"控制失败，状态码：{response.status_code}"
        except Exception as e:
            return False, f"请求失败：{str(e)}"
