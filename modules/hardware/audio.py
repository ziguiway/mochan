"""
音频管理器 - 管理 TTS 合成和音频播放

负责：
1. TTS 语音合成
2. 音频播放控制
3. 播放队列管理

ESP32 MicroPython 注意事项：
- 使用 _thread 模块，但受 GIL 限制
- 子线程异常会静默崩溃，必须用 try/except 包裹
- 内存有限，避免大文件长时间驻留
"""

import time
import _thread
from modules.voice.tts import TTSClient


class AudioManager:
    """音频管理器"""

    def __init__(self, tts_config=None, audio_config=None):
        """
        初始化音频管理器

        参数:
            tts_config: TTS 配置字典
            audio_config: 音频硬件配置字典
        """
        self._tts_config = tts_config or {}
        self._audio_config = audio_config or {}

        # TTS 客户端
        self._tts = None

        # 音频播放器
        self._player = None

        # 播放队列
        self._play_queue = []
        self._queue_lock = _thread.allocate_lock()

        # 播放状态
        self._is_playing = False
        self._stop_flag = False

        # 线程启动锁，防止竞争条件
        self._thread_lock = _thread.allocate_lock()

        # 初始化
        self._init_tts()
        self._init_player()

    def _init_tts(self):
        """初始化 TTS"""
        if not self._tts_config.get('enabled', True):
            print("TTS 已禁用")
            return

        try:
            self._tts = TTSClient(
                api_type=self._tts_config.get('api_type', 'edge'),
                api_key=self._tts_config.get('api_key'),
                region=self._tts_config.get('region', 'chinaeast2'),
                voice=self._tts_config.get('voice')
            )
            print("TTS 初始化完成")
        except Exception as e:
            print(f"TTS 初始化失败: {e}")
            self._tts = None

    def _init_player(self):
        """初始化音频播放器"""
        try:
            from drivers.max98357 import MAX98357

            self._player = MAX98357(
                bclk_pin=self._audio_config.get('bclk_pin', 7),
                lrc_pin=self._audio_config.get('lrc_pin', 15),
                din_pin=self._audio_config.get('din_pin', 16),
                sd_pin=self._audio_config.get('sd_pin', None),
                sample_rate=self._audio_config.get('sample_rate', 16000)
            )
            print("音频播放器初始化完成")
        except Exception as e:
            print(f"音频播放器初始化失败: {e}")
            self._player = None

    def speak(self, text, block=False):
        """
        语音播报

        参数:
            text: 要播报的文本
            block: 是否阻塞等待播放完成

        返回:
            成功返回 True，失败返回 False
        """
        if not text:
            return False

        if not self._tts:
            print("TTS 未初始化")
            return False

        # 添加到播放队列
        with self._queue_lock:
            self._play_queue.append(text)

        # 如果不是播放中，启动播放线程（加锁防止竞争）
        with self._thread_lock:
            if not self._is_playing:
                self._start_play_thread()

        if block:
            # 等待播放完成（带超时保护，防止永久阻塞）
            timeout = 60000  # 60秒超时
            elapsed = 0
            while self._is_playing and elapsed < timeout:
                time.sleep_ms(100)
                elapsed += 100
            if elapsed >= timeout:
                print("阻塞等待超时")
                self._is_playing = False

        return True

    def _start_play_thread(self):
        """启动播放线程"""
        # 重置停止标志，确保可以正常播放
        self._stop_flag = False
        try:
            _thread.start_new_thread(self._play_loop_wrapper, ())
        except Exception as e:
            print(f"启动播放线程失败: {e}")
            self._is_playing = False

    def _play_loop_wrapper(self):
        """播放循环包装器 - 捕获所有异常防止静默崩溃"""
        try:
            self._play_loop()
        except Exception as e:
            print(f"播放线程异常: {e}")
        finally:
            # 确保状态被重置，防止死锁
            self._is_playing = False

    def _play_loop(self):
        """播放循环"""
        self._is_playing = True

        while not self._stop_flag:
            # 获取队列中的文本
            text = None
            with self._queue_lock:
                if self._play_queue:
                    text = self._play_queue.pop(0)

            if not text:
                break

            # 合成语音
            print(f"正在合成: {text}")
            audio_file = None
            try:
                audio_file = self._tts.synthesize(text)
            except Exception as e:
                print(f"TTS 合成失败: {e}")
                continue

            if audio_file and self._player:
                # 播放音频 - 读取文件数据并播放
                print(f"正在播放: {text}")
                try:
                    with open(audio_file, 'rb') as f:
                        audio_data = f.read()
                    self._player.play(audio_data)
                except Exception as e:
                    print(f"播放失败: {e}")
            else:
                print("音频合成或播放失败")

            # 短暂延迟，让出 CPU
            time.sleep_ms(200)

        self._is_playing = False

    def stop(self):
        """停止播放"""
        self._stop_flag = True

        # 清空队列
        with self._queue_lock:
            self._play_queue.clear()

        print("播放已停止")

    def is_playing(self):
        """
        检查是否正在播放

        返回:
            正在播放返回 True
        """
        return self._is_playing

    def set_voice(self, voice):
        """
        设置音色

        参数:
            voice: 音色名称
        """
        if self._tts:
            self._tts.set_voice(voice)

    def set_personality_voice(self, personality):
        """
        根据性格设置音色

        参数:
            personality: 性格名称 ('cute', 'cool', 'gentle', 'tsundere', 'moe')
        """
        if self._tts:
            self._tts.set_personality_voice(personality)

    def get_supported_voices(self):
        """
        获取支持的音色列表

        返回:
            音色列表
        """
        if self._tts:
            return self._tts.get_supported_voices()
        return []

    def deinit(self):
        """释放资源"""
        self.stop()

        if self._player:
            self._player.deinit()
            self._player = None
