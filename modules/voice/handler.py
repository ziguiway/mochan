from drivers.inmp441 import INMP441
from modules.voice.local_command import VoiceController
from modules.voice.asr import ASRClient, WakeWordDetector
import time

class VoiceHandler:
    """语音处理器 - 封装语音控制功能"""
    
    def __init__(self, sck_pin, ws_pin, sd_pin, enabled=True, asr_config=None):
        """
        初始化语音处理器
        
        参数:
            sck_pin: I2S SCK 引脚
            ws_pin: I2S WS 引脚
            sd_pin: I2S SD 引脚
            enabled: 是否启用语音功能
            asr_config: ASR 配置字典
                {
                    'enabled': True,           # 是否启用 ASR
                    'api_key': '',             # 百度 API Key
                    'secret_key': '',          # 百度 Secret Key
                    'wake_words': ['莫酱'],     # 唤醒词列表
                    'wake_timeout': 30000,     # 唤醒后活跃超时（毫秒）
                    'sample_rate': 16000,      # 采样率
                }
        """
        self._enabled = enabled
        self._mic = None
        self._controller = None
        self._initialized = False
        
        # 引脚配置
        self._sck_pin = sck_pin
        self._ws_pin = ws_pin
        self._sd_pin = sd_pin
        
        # ASR 配置
        self._asr_config = asr_config or {}
        self._asr_enabled = self._asr_config.get('enabled', False)
        self._asr_client = None
        self._wake_detector = None
        self._is_recording = False
        self._recorded_audio = bytearray()
        self._max_record_time = 5000  # 最大录音时间（毫秒）
        self._record_start_time = 0
        self._silence_start = 0  # 静音开始时间

        # 回调函数
        self.on_command = None
        self.on_wake = None
        self.on_text = None  # ASR 文本识别回调
        
    def initialize(self):
        """初始化语音模块"""
        if not self._enabled:
            print("语音功能已禁用")
            return False
            
        try:
            self._mic = INMP441(self._sck_pin, self._ws_pin, self._sd_pin)
            self._controller = VoiceController(self._mic)
            
            # 校准噪声（用于音频电平检测）
            self._controller.calibrate_noise_floor(1000)
            
            # 初始化 ASR（优先使用 ASR 处理语音）
            if self._asr_enabled:
                self._init_asr()
                print("ASR 模式：使用百度语音识别")
            else:
                # 无 ASR 时，使用本地命令识别
                self._controller.set_command_callback(self._handle_command)
                self._controller.set_wake_callback(self._handle_wake)
                self._controller.start_listening()
                print("本地模式：使用音频特征识别")
            
            self._initialized = True
            print("语音功能初始化成功！")
            return True
            
        except Exception as e:
            print(f"语音功能初始化失败: {e}")
            self._enabled = False
            return False
            
    def _init_asr(self):
        """初始化 ASR"""
        try:
            api_key = self._asr_config.get('api_key', '')
            secret_key = self._asr_config.get('secret_key', '')
            
            if not api_key or not secret_key:
                print("ASR API 密钥未设置，禁用 ASR")
                self._asr_enabled = False
                return
                
            self._asr_client = ASRClient(api_key, secret_key)
            
            # 初始化唤醒词检测器
            wake_words = self._asr_config.get('wake_words', ['莫酱'])
            self._wake_detector = WakeWordDetector(wake_words)
            
            timeout = self._asr_config.get('wake_timeout', 30000)
            self._wake_detector.set_timeout(timeout)
            
            print(f"ASR 初始化完成，唤醒词: {wake_words}")
            
        except Exception as e:
            print(f"ASR 初始化失败: {e}")
            self._asr_enabled = False
            
    def update(self):
        """更新语音状态（需要在主循环中调用）"""
        if not self._enabled or not self._initialized:
            return
            
        try:
            # ASR 模式下，只更新 ASR 录音
            if self._asr_enabled:
                self._update_asr_recording()
            else:
                # 本地模式下，更新基础语音控制
                self._controller.update()
                
        except Exception as e:
            print(f"语音处理错误: {e}")
            
    def _update_asr_recording(self):
        """更新 ASR 录音状态"""
        import time
        
        # 检查是否需要开始录音
        if not self._is_recording:
            # 检测是否有声音（音量阈值）
            audio_level = self._controller.get_audio_level()
            
            # 如果处于活跃状态或检测到较大声音，开始录音
            if (self._wake_detector and self._wake_detector.is_active()) or audio_level > 2000:
                self._start_recording()
        else:
            # 检查录音是否超时或静音
            current_time = time.ticks_ms()
            record_duration = time.ticks_diff(current_time, self._record_start_time)
            
            # 超时或静音超过 500ms 停止录音
            if record_duration > self._max_record_time:
                self._stop_recording()
            elif self._controller.get_audio_level() < 500 and record_duration > 500:
                # 静音 500ms 后停止
                if not hasattr(self, '_silence_start'):
                    self._silence_start = current_time
                elif time.ticks_diff(current_time, self._silence_start) > 500:
                    self._stop_recording()
                    delattr(self, '_silence_start')
            else:
                # 继续录音
                self._silence_start = current_time
                self._record_audio()
                
    def _start_recording(self):
        """开始录音"""
        import time
        self._is_recording = True
        self._recorded_audio = bytearray()
        self._record_start_time = time.ticks_ms()
        print("开始录音...")
        
    def _stop_recording(self):
        """停止录音并识别"""
        self._is_recording = False
        print(f"录音完成，长度: {len(self._recorded_audio)} bytes")
        
        # 进行语音识别
        if len(self._recorded_audio) > 0 and self._asr_client:
            self._recognize_audio(bytes(self._recorded_audio))
            
    def _record_audio(self):
        """录制音频数据"""
        if self._mic:
            # 读取音频数据
            data = self._mic.read()
            if data:
                self._recorded_audio.extend(data)
                
    def _recognize_audio(self, audio_data):
        """识别音频"""
        if not self._asr_client:
            return
            
        print("正在识别...")
        text = self._asr_client.recognize(audio_data)
        
        if text:
            print(f"识别结果: {text}")
            
            # 检查唤醒词
            if self._wake_detector:
                is_wake = self._wake_detector.check(text)

                if is_wake:
                    # 唤醒词 detected
                    if self.on_wake:
                        self.on_wake()

                if self._wake_detector.is_active():
                    # 处于活跃状态，处理文本（包括唤醒词本身）
                    if self.on_text:
                        self.on_text(text)

                    # 更新活跃时间
                    self._wake_detector.update_active_time()
                    
    def is_enabled(self):
        """检查语音功能是否启用"""
        return self._enabled
        
    def is_initialized(self):
        """检查语音功能是否已初始化"""
        return self._initialized
        
    def get_audio_level(self):
        """获取当前音频电平"""
        if self._controller:
            return self._controller.get_audio_level()
        return 0
        
    def _handle_command(self, command):
        """处理语音命令"""
        if self.on_command:
            self.on_command(command)
            
    def _handle_wake(self):
        """处理唤醒事件"""
        if self.on_wake:
            self.on_wake()
            
    def get_command_name(self, command):
        """获取命令名称"""
        if self._controller:
            return self._controller._command_to_string(command)
        return "未知"
        
    def set_wake_words(self, words):
        """
        设置唤醒词
        
        参数:
            words: 唤醒词列表
        """
        if self._wake_detector:
            self._wake_detector.set_wake_words(words)
            
    def deactivate_wake(self):
        """手动关闭唤醒状态"""
        if self._wake_detector:
            self._wake_detector.deactivate()
            
    def is_wake_active(self):
        """检查是否处于唤醒活跃状态"""
        if self._wake_detector:
            return self._wake_detector.is_active()
        return False
        
    def deinit(self):
        """释放资源"""
        if self._mic:
            self._mic.deinit()
            self._mic = None
        self._controller = None
        self._initialized = False
