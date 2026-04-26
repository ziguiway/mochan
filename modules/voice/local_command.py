import time
import math
import struct

class VoiceController:
    """语音控制器 - 基于音频特征的简单命令识别"""
    
    # 命令定义
    CMD_NONE = 0
    CMD_FORWARD = 1   # 前进
    CMD_BACKWARD = 2  # 后退
    CMD_LEFT = 3      # 左转
    CMD_RIGHT = 4     # 右转
    CMD_STOP = 5      # 停止
    CMD_WAKE = 6      # 唤醒
    CMD_SLEEP = 7     # 睡眠
    
    def __init__(self, mic, sample_rate=16000):
        """
        初始化语音控制器
        
        参数:
            mic: INMP441 麦克风实例
            sample_rate: 采样率
        """
        self.mic = mic
        self.sample_rate = sample_rate
        
        # 识别参数
        self.wake_word_threshold = 3000    # 唤醒词音量阈值
        self.command_threshold = 2500      # 命令音量阈值
        self.silence_timeout = 1500        # 静音超时（毫秒）
        self.min_command_duration = 200    # 最小命令时长（毫秒）
        self.max_command_duration = 2000   # 最大命令时长（毫秒）
        
        # 状态
        self.is_listening = False
        self.is_recording = False
        self.record_start_time = 0
        self.recorded_samples = []
        
        # 音频特征历史
        self.energy_history = []
        self.history_size = 10
        
        # 命令回调
        self.command_callback = None
        self.wake_callback = None
        
    def set_command_callback(self, callback):
        """设置命令识别回调函数"""
        self.command_callback = callback
        
    def set_wake_callback(self, callback):
        """设置唤醒回调函数"""
        self.wake_callback = callback
        
    def start_listening(self):
        """开始监听语音命令"""
        self.is_listening = True
        print("语音监听已启动，说 '嗨莫酱' 唤醒")
        
    def stop_listening(self):
        """停止监听"""
        self.is_listening = False
        self.is_recording = False
        print("语音监听已停止")
        
    def update(self):
        """更新语音状态（需要在主循环中调用）"""
        if not self.is_listening:
            return
            
        # 读取音频样本
        samples = self.mic.read_samples(512)
        if not samples:
            return
            
        # 计算音频特征
        features = self._extract_features(samples)
        
        # 更新能量历史
        self.energy_history.append(features['rms'])
        if len(self.energy_history) > self.history_size:
            self.energy_history.pop(0)
            
        # 检测声音活动
        is_speech = self._detect_speech(features)
        
        if not self.is_recording:
            # 未在录音中，检测唤醒词或命令开始
            if is_speech and features['rms'] > self.wake_word_threshold:
                self._start_recording()
        else:
            # 正在录音中
            current_time = time.ticks_ms()
            duration = time.ticks_diff(current_time, self.record_start_time)
            
            if is_speech:
                # 继续录音
                self.recorded_samples.extend(samples)
            else:
                # 检测到静音
                if duration > self.min_command_duration:
                    # 命令结束
                    self._process_command()
                elif duration > self.max_command_duration:
                    # 超时
                    self._cancel_recording()
                    
    def _extract_features(self, samples):
        """提取音频特征"""
        # 零交叉率
        zero_crossings = 0
        for i in range(1, len(samples)):
            if (samples[i-1] >= 0) != (samples[i] >= 0):
                zero_crossings += 1
        zcr = zero_crossings / len(samples)
        
        # 能量 (RMS)
        sum_squares = sum(s ** 2 for s in samples)
        rms = math.sqrt(sum_squares / len(samples))
        
        # 峰值
        peak = max(abs(s) for s in samples)
        
        # 低频能量比（简单近似）
        low_freq_energy = sum(s ** 2 for s in samples[::2])  # 降采样近似
        high_freq_energy = sum(s ** 2 for s in samples[1::2])
        
        if high_freq_energy > 0:
            low_high_ratio = low_freq_energy / high_freq_energy
        else:
            low_high_ratio = 1.0
            
        return {
            'zcr': zcr,
            'rms': rms,
            'peak': peak,
            'low_high_ratio': low_high_ratio,
            'duration': len(samples) / self.sample_rate * 1000  # 毫秒
        }
        
    def _detect_speech(self, features):
        """检测是否有语音活动"""
        # 基于能量和零交叉率检测语音
        if features['rms'] < self.command_threshold:
            return False
            
        # 语音的零交叉率通常在 0.05-0.3 之间
        if features['zcr'] < 0.02 or features['zcr'] > 0.5:
            return False
            
        return True
        
    def _start_recording(self):
        """开始录音"""
        self.is_recording = True
        self.record_start_time = time.ticks_ms()
        self.recorded_samples = []
        print("检测到声音，开始录音...")
        
    def _cancel_recording(self):
        """取消录音"""
        self.is_recording = False
        self.recorded_samples = []
        print("录音取消")
        
    def _process_command(self):
        """处理录制的命令"""
        if not self.recorded_samples:
            self._cancel_recording()
            return
            
        # 计算命令时长
        duration = len(self.recorded_samples) / self.sample_rate * 1000
        print(f"录音完成，时长: {duration:.0f}ms")
        
        # 识别命令
        command = self._recognize_command(self.recorded_samples)
        
        if command != self.CMD_NONE:
            print(f"识别到命令: {self._command_to_string(command)}")
            if self.command_callback:
                self.command_callback(command)
        else:
            print("未识别到有效命令")
            
        self.is_recording = False
        self.recorded_samples = []
        
    def _recognize_command(self, samples):
        """
        识别语音命令
        
        基于音频特征的简单识别：
        - 短促高音：停止
        - 中等时长，上升音调：前进
        - 中等时长，下降音调：后退
        - 长音，波动：左转/右转
        """
        duration = len(samples) / self.sample_rate * 1000
        
        # 分段分析
        segment_size = len(samples) // 4
        segments = []
        for i in range(4):
            start = i * segment_size
            end = start + segment_size
            segment = samples[start:end]
            features = self._extract_features(segment)
            segments.append(features)
            
        # 计算整体特征
        avg_rms = sum(s['rms'] for s in segments) / 4
        avg_zcr = sum(s['zcr'] for s in segments) / 4
        
        # 音调变化趋势
        pitch_trend = segments[3]['low_high_ratio'] - segments[0]['low_high_ratio']
        
        # 音量变化趋势
        volume_trend = segments[3]['rms'] - segments[0]['rms']
        
        # 识别逻辑
        if duration < 300:
            # 短促声音 - 停止
            if avg_rms > self.command_threshold * 1.5:
                return self.CMD_STOP
        elif duration < 800:
            # 中等时长
            if pitch_trend > 0.2:
                # 上升音调 - 前进
                return self.CMD_FORWARD
            elif pitch_trend < -0.2:
                # 下降音调 - 后退
                return self.CMD_BACKWARD
            else:
                # 平稳 - 停止
                return self.CMD_STOP
        else:
            # 较长声音
            if abs(pitch_trend) > 0.3:
                if volume_trend > 0:
                    return self.CMD_LEFT
                else:
                    return self.CMD_RIGHT
            else:
                # 可能是唤醒词
                if avg_rms > self.wake_word_threshold:
                    if self.wake_callback:
                        self.wake_callback()
                    return self.CMD_WAKE
                    
        return self.CMD_NONE
        
    def _command_to_string(self, command):
        """命令转字符串"""
        commands = {
            self.CMD_NONE: '无',
            self.CMD_FORWARD: '前进',
            self.CMD_BACKWARD: '后退',
            self.CMD_LEFT: '左转',
            self.CMD_RIGHT: '右转',
            self.CMD_STOP: '停止',
            self.CMD_WAKE: '唤醒',
            self.CMD_SLEEP: '睡眠'
        }
        return commands.get(command, '未知')
        
    def calibrate_noise_floor(self, duration_ms=1000):
        """校准噪声基底"""
        print("正在校准环境噪声，请保持安静...")
        
        samples_list = []
        start_time = time.ticks_ms()
        
        while time.ticks_diff(time.ticks_ms(), start_time) < duration_ms:
            samples = self.mic.read_samples(512)
            if samples:
                samples_list.extend(samples)
            time.sleep_ms(10)
            
        if samples_list:
            # 计算平均 RMS
            sum_squares = sum(s ** 2 for s in samples_list)
            avg_rms = math.sqrt(sum_squares / len(samples_list))
            
            # 设置阈值
            self.mic.noise_floor = int(avg_rms)
            self.mic.threshold = int(avg_rms * 3)
            self.command_threshold = int(avg_rms * 4)
            self.wake_word_threshold = int(avg_rms * 5)
            
            print(f"噪声校准完成: 基底={self.mic.noise_floor}, 命令阈值={self.command_threshold}, 唤醒阈值={self.wake_word_threshold}")
            
    def get_audio_level(self):
        """获取当前音频级别（用于显示）"""
        # 优先使用 RMS 级别（兼容性好）
        if hasattr(self.mic, 'get_rms_level'):
            return self.mic.get_rms_level()
        # 降级使用 get_db_level
        elif hasattr(self.mic, 'get_db_level'):
            samples = self.mic.read_samples(256)
            if samples:
                return self.mic.get_db_level(samples)
        return 0
