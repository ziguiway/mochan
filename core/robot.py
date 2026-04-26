import random
import time
from modules.hardware.motor import MotorController
from modules.hardware.display import DisplayManager
from modules.hardware.audio import AudioManager
from modules.web.server import WebServer
from modules.voice.handler import VoiceHandler
from modules.voice.local_command import VoiceController
from modules.chat.llm import LLMClient
from modules.chat.dialog import DialogManager
from modules.voice.emotion import EmotionVoice

class Robot:
    """Mochan Robot 主类 - 管理所有模块"""
    
    # 随机模式
    MODE_OFF = 0
    MODE_SOFT = 1
    MODE_NORMAL = 2
    
    def __init__(self, config=None):
        """
        初始化机器人
        
        参数:
            config: 配置字典，包含引脚和其他设置
        """
        # 默认配置
        self._config = {
            # 电机引脚
            'motor_lf': 0,
            'motor_lb': 1,
            'motor_rf': 2,
            'motor_rb': 3,
            'motor_stby': 10,
            
            # OLED 引脚
            'oled_sda': 8,
            'oled_scl': 9,
            
            # INMP441 引脚
            'i2s_sck': 4,
            'i2s_ws': 5,
            'i2s_sd': 6,
            
            # 功能开关
            'voice_enabled': True,
            'wifi_ssid': 'mochan',
            'wifi_password': '',
            
            # 随机模式
            'default_mode': self.MODE_NORMAL
        }
        
        # 更新配置
        if config:
            self._config.update(config)
            
        # 初始化模块
        self._motor = None
        self._display = None
        self._web_server = None
        self._voice = None
        self._audio = None
        self._llm = None
        self._dialog = None

        # 状态
        self._random_mode = self._config['default_mode']
        self._manual_active = False
        self._last_tick = 0
        self._running = False
        
    def initialize(self):
        """初始化所有模块"""
        print("=" * 40)
        print("初始化 MOCHAN ROBOT")
        print("=" * 40)

        # 初始化显示（最先初始化，用于显示状态）
        self._init_display()

        # 初始化 WiFi（在 LLM 之前，需要联网）
        self._init_wifi()

        # 初始化电机
        self._init_motor()

        # 初始化音频管理器
        self._init_audio()

        # 初始化 Web 服务器
        self._init_web_server()

        # 初始化 LLM（需要 WiFi 联网）
        self._init_llm()

        # 初始化语音（必须在 DialogManager 之前）
        self._init_voice()

        # 初始化对话管理器（必须在 VoiceHandler 之后）
        self._init_dialog()

        # 设置随机种子
        random.seed(time.ticks_ms())
        self._last_tick = time.ticks_ms()

        print("=" * 40)
        print("初始化完成！")
        print("=" * 40)

    def _init_wifi(self):
        """初始化 WiFi"""
        print("初始化 WiFi...")

        from modules.wifi_manager import WiFiManager
        self._wifi = WiFiManager()

        # 尝试自动连接已保存的 WiFi
        if self._wifi.auto_connect():
            print("WiFi 已连接")
            if self._display:
                self._display.show_text("WiFi已连接\n" + self._wifi.get_ip())
        else:
            # 自动连接失败，启动 AP 模式等待配网
            print("启动配网模式...")
            self._wifi.start_ap_mode(ssid='mochan-setup')
            if self._display:
                self._display.show_text("配网模式\n连接: mochan-setup")

        print("WiFi 初始化完成")
        
    def _init_motor(self):
        """初始化电机模块"""
        print("初始化电机模块...")
        self._motor = MotorController(
            self._config['motor_lf'],
            self._config['motor_lb'],
            self._config['motor_rf'],
            self._config['motor_rb'],
            self._config['motor_stby']
        )
        self._motor.enable()
        print("电机模块初始化完成")
        
    def _init_display(self):
        """初始化显示模块"""
        print("初始化显示模块...")
        self._display = DisplayManager(
            self._config['oled_sda'],
            self._config['oled_scl']
        )
        self._display.begin()
        print("显示模块初始化完成")

    def _init_audio(self):
        """初始化音频管理器"""
        if not self._config.get('tts_enabled', True):
            print("TTS 功能已禁用")
            return

        print("初始化音频管理器...")
        tts_config = {
            'enabled': True,
            'api_type': self._config.get('tts_api_type', 'manbo'),
            'api_key': self._config.get('tts_api_key', ''),
            'voice': self._config.get('tts_voice', 'zh-CN-XiaoxiaoNeural'),
        }
        audio_config = {
            'bclk_pin': self._config.get('audio_bclk', 7),
            'lrc_pin': self._config.get('audio_lrc', 15),
            'din_pin': self._config.get('audio_din', 16),
            'sd_pin': self._config.get('audio_sd', None),
            'sample_rate': self._config.get('audio_sample_rate', 16000),
        }
        self._audio = AudioManager(tts_config=tts_config, audio_config=audio_config)
        print("音频管理器初始化完成")

    def _init_llm(self):
        """初始化 LLM 客户端"""
        if not self._config.get('llm_enabled', True):
            print("LLM 功能已禁用")
            return

        print("初始化 LLM 客户端...")
        self._llm = LLMClient(
            api_type=self._config.get('llm_api_type', 'custom'),
            api_key=self._config.get('llm_api_key', ''),
            api_url=self._config.get('llm_api_url', ''),
            model=self._config.get('llm_model', 'kimi-k2.5')
        )

        # 设置性格
        personality = self._config.get('personality', 'cute')
        EmotionVoice.set_personality(personality)
        # 同步更新 LLM 的系统提示词
        self._llm.update_personality()
        print(f"LLM 客户端初始化完成，性格: {personality}")

    def _init_dialog(self):
        """初始化对话管理器"""
        if not self._llm:
            print("LLM 未初始化，跳过对话管理器")
            return

        print("初始化对话管理器...")
        self._dialog = DialogManager(
            llm_client=self._llm,
            voice_handler=self._voice,
            display_manager=self._display,
            audio_manager=self._audio,
            config=self._config
        )

        # 绑定对话回调
        self._dialog.on_action = self._on_dialog_action
        self._dialog.on_speak_start = self._on_speak_start
        self._dialog.on_speak_end = self._on_speak_end

        print("对话管理器初始化完成")

    def _init_web_server(self):
        """初始化 Web 服务器"""
        print("初始化 Web 服务器...")

        # 创建配置管理器
        from mochan.config import ConfigManager
        config_manager = ConfigManager(self._config)

        self._web_server = WebServer(
            config_manager=config_manager,
            ssid=self._config['wifi_ssid'],
            password=self._config['wifi_password'],
            web_root='/mochan/web'
        )
        
        # 设置回调
        self._web_server.on_move_forward = self._on_web_forward
        self._web_server.on_move_backward = self._on_web_backward
        self._web_server.on_move_left = self._on_web_left
        self._web_server.on_move_right = self._on_web_right
        self._web_server.on_stop = self._on_web_stop
        self._web_server.on_mode_change = self._on_web_mode_change
        
        self._web_server.start()
        print("Web 服务器初始化完成")
        
    def _init_voice(self):
        """初始化语音模块"""
        if not self._config['voice_enabled']:
            print("语音功能已禁用")
            return

        print("初始化语音模块...")

        # 构建 ASR 配置
        asr_config = None
        if self._config.get('asr_enabled', False):
            asr_config = {
                'enabled': True,
                'api_key': self._config.get('asr_api_key', ''),
                'secret_key': self._config.get('asr_secret_key', ''),
                'wake_words': self._config.get('asr_wake_words', ['莫酱']),
                'wake_timeout': self._config.get('asr_wake_timeout', 30000),
            }

        self._voice = VoiceHandler(
            self._config['i2s_sck'],
            self._config['i2s_ws'],
            self._config['i2s_sd'],
            enabled=self._config['voice_enabled'],
            asr_config=asr_config
        )

        # 设置回调
        self._voice.on_command = self._on_voice_command
        self._voice.on_wake = self._on_voice_wake
        self._voice.on_text = self._on_voice_text

        self._voice.initialize()
        print("语音模块初始化完成")
        
    def run(self):
        """主循环"""
        self._running = True

        print("\nMOCHAN ROBOT 已启动！")
        print("语音命令说明:")
        print("  - 短促声音: 停止")
        print("  - 上升音调(中等): 前进")
        print("  - 下降音调(中等): 后退")
        print("  - 长音+音量变化: 左转/右转")

        while self._running:
            try:
                # 更新显示
                if self._display:
                    self._display.update()

                # 处理 Web 请求
                if self._web_server:
                    self._web_server.handle_client()

                # 更新语音
                if self._voice and self._voice.is_initialized():
                    self._voice.update()

                # 更新对话管理器
                if self._dialog:
                    self._dialog.update()

                # 更新电机（处理非阻塞 move_for）
                if self._motor:
                    self._motor.update()

                # 随机模式
                self._update_random_mode()

            except Exception as e:
                print(f"主循环异常: {e}")

            time.sleep_ms(10)
            
    def shutdown(self):
        """关闭机器人（释放所有资源）"""
        self._running = False
        self._motor.stop()
        self._motor.disable()

        if self._audio:
            self._audio.deinit()
        if self._web_server:
            self._web_server.stop()
        if self._voice:
            self._voice.deinit()
            
    def _update_random_mode(self):
        """更新随机模式"""
        if self._manual_active:
            return
            
        current_time = time.ticks_ms()
        if time.ticks_diff(current_time, self._last_tick) > 40:
            self._last_tick = current_time
            
            if self._random_mode == self.MODE_SOFT:
                if random.randint(1, 120) == 1:
                    self._random_move(1)
            elif self._random_mode == self.MODE_NORMAL:
                if random.randint(1, 100) == 1:
                    self._random_move(random.randint(1, 5))
                    
    def _random_move(self, count):
        """随机移动（非阻塞）"""
        # 只执行一次动作，由主循环定期调用
        action = random.randint(0, 4)
        duration = random.randint(50, 500)
        self._motor.move_for(action, duration)
            
    # ========== Web 回调 ==========
    def _on_web_forward(self):
        self._manual_active = True
        self._motor.move(MotorController.FORWARD)
        self._manual_active = False
        
    def _on_web_backward(self):
        self._manual_active = True
        self._motor.move(MotorController.BACKWARD)
        self._manual_active = False
        
    def _on_web_left(self):
        self._manual_active = True
        self._motor.move(MotorController.LEFT)
        self._manual_active = False
        
    def _on_web_right(self):
        self._manual_active = True
        self._motor.move(MotorController.RIGHT)
        self._manual_active = False
        
    def _on_web_stop(self):
        self._manual_active = True
        self._motor.stop()
        self._manual_active = False
        
    def _on_web_mode_change(self, mode):
        if mode == 'off':
            self._random_mode = self.MODE_OFF
        elif mode == 'soft':
            self._random_mode = self.MODE_SOFT
        elif mode == 'normal':
            self._random_mode = self.MODE_NORMAL
            
    # ========== 语音回调 ==========
    def _on_voice_command(self, command):
        """处理语音命令"""
        command_name = self._voice.get_command_name(command)
        print(f"执行语音命令: {command_name}")
        
        self._manual_active = True
        
        if command == VoiceController.CMD_FORWARD:
            self._motor.move_for(MotorController.FORWARD, 500)
            self._display.set_mood('happy')
        elif command == VoiceController.CMD_BACKWARD:
            self._motor.move_for(MotorController.BACKWARD, 500)
            self._display.set_mood('sad')
        elif command == VoiceController.CMD_LEFT:
            self._motor.move_for(MotorController.LEFT, 300)
        elif command == VoiceController.CMD_RIGHT:
            self._motor.move_for(MotorController.RIGHT, 300)
        elif command == VoiceController.CMD_STOP:
            self._motor.stop()
        elif command == VoiceController.CMD_SLEEP:
            self._random_mode = self.MODE_OFF
            self._motor.stop()
            
        self._manual_active = False
        
    def _on_voice_wake(self):
        """处理唤醒事件"""
        print("唤醒词 detected!")
        self._display.set_mood('surprised')
        time.sleep_ms(500)
        self._display.set_mood('default')

    def _on_voice_text(self, text):
        """处理 ASR 识别到的文本"""
        print(f"语音识别文本: {text}")
        if self._dialog:
            self._dialog.ask(text)

    def _on_dialog_action(self, action):
        """处理对话中的动作指令"""
        print(f"执行对话动作: {action}")
        if action == 'forward':
            self._motor.move_for(MotorController.FORWARD, 500)
        elif action == 'backward':
            self._motor.move_for(MotorController.BACKWARD, 500)
        elif action == 'left':
            self._motor.move_for(MotorController.LEFT, 300)
        elif action == 'right':
            self._motor.move_for(MotorController.RIGHT, 300)
        elif action == 'stop':
            self._motor.stop()

    def _on_speak_start(self):
        """播报开始"""
        if self._display:
            self._display.set_mood('happy')

    def _on_speak_end(self):
        """播报结束"""
        if self._display:
            self._display.set_mood('default')

    # ========== 公共接口 ==========
    def move(self, action, duration_ms=None):
        """
        移动机器人
        
        参数:
            action: 动作类型
            duration_ms: 持续时间（毫秒），None 表示持续移动
        """
        if duration_ms:
            self._motor.move_for(action, duration_ms)
        else:
            self._motor.move(action)
            
    def stop(self):
        """停止机器人"""
        self._motor.stop()
        
    def set_mode(self, mode):
        """
        设置随机模式
        
        参数:
            mode: 模式 (MODE_OFF, MODE_SOFT, MODE_NORMAL)
        """
        self._random_mode = mode
        
    def set_mood(self, mood):
        """
        设置眼睛情绪
        
        参数:
            mood: 情绪类型
        """
        self._display.set_mood(mood)
        
    def get_motor(self):
        """获取电机控制器"""
        return self._motor
        
    def get_display(self):
        """获取显示管理器"""
        return self._display
        
    def get_web_server(self):
        """获取 Web 服务器"""
        return self._web_server
        
    def get_voice(self):
        """获取语音处理器"""
        return self._voice
