from machine import I2S, Pin
import time
import struct
import math

class INMP441:
    """INMP441 I2S 数字麦克风驱动"""
    
    def __init__(self, sck_pin, ws_pin, sd_pin, sample_rate=16000, bits=16):
        """
        初始化 INMP441 麦克风
        
        参数:
            sck_pin: I2S 串行时钟引脚 (SCK / BCLK)
            ws_pin: I2S 字选择引脚 (WS / LRCK)
            sd_pin: I2S 串行数据引脚 (SD / DOUT)
            sample_rate: 采样率，默认 16000 Hz
            bits: 采样位数，默认 16 位
        """
        self.sample_rate = sample_rate
        self.bits = bits
        
        # 初始化 I2S
        self.audio_in = I2S(
            0,  # I2S 端口 0
            sck=Pin(sck_pin),
            ws=Pin(ws_pin),
            sd=Pin(sd_pin),
            mode=I2S.RX,
            bits=bits,
            format=I2S.MONO,
            rate=sample_rate,
            ibuf=8192  # 输入缓冲区大小
        )
        
        # 音频参数
        self.buffer_size = 1024
        self.audio_buffer = bytearray(self.buffer_size)
        
        # 音量检测参数
        self.noise_floor = 500  # 噪声基底
        self.threshold = 2000   # 触发阈值
        self.last_sound_time = 0
        
    def read_samples(self, num_samples=None):
        """
        读取音频样本
        
        参数:
            num_samples: 要读取的样本数，None 则使用默认缓冲区大小
            
        返回:
            音频样本列表
        """
        if num_samples is None:
            num_samples = self.buffer_size // 2  # 16位 = 2字节
            
        buf = bytearray(num_samples * 2)
        self.audio_in.readinto(buf)
        
        # 将字节数据转换为整数列表
        samples = []
        for i in range(0, len(buf), 2):
            sample = struct.unpack('<h', buf[i:i+2])[0]
            samples.append(sample)
            
        return samples
    
    def get_rms_level(self, samples=None):
        """
        计算音频的 RMS (均方根) 音量级别
        
        参数:
            samples: 音频样本列表，None 则自动读取
            
        返回:
            RMS 音量级别 (0-32767)
        """
        if samples is None:
            samples = self.read_samples()
            
        if not samples:
            return 0
            
        # 计算 RMS
        sum_squares = sum(sample ** 2 for sample in samples)
        rms = math.sqrt(sum_squares / len(samples))
        
        return int(rms)
    
    def get_db_level(self, samples=None):
        """
        获取分贝级别
        
        参数:
            samples: 音频样本列表，None 则自动读取
            
        返回:
            分贝值 (约 0-100)
        """
        rms = self.get_rms_level(samples)
        if rms <= 0:
            return 0
        # 转换为分贝 (参考值 32768)
        db = 20 * math.log10(rms / 32768) + 96
        return max(0, int(db))
    
    def detect_sound(self, threshold=None):
        """
        检测是否有声音
        
        参数:
            threshold: 触发阈值，None 使用默认值
            
        返回:
            (是否检测到声音, RMS级别)
        """
        if threshold is None:
            threshold = self.threshold
            
        rms = self.get_rms_level()
        detected = rms > threshold
        
        if detected:
            self.last_sound_time = time.ticks_ms()
            
        return detected, rms
    
    def wait_for_sound(self, timeout_ms=5000, threshold=None):
        """
        等待声音触发
        
        参数:
            timeout_ms: 超时时间（毫秒）
            threshold: 触发阈值
            
        返回:
            是否在超时前检测到声音
        """
        start_time = time.ticks_ms()
        
        while time.ticks_diff(time.ticks_ms(), start_time) < timeout_ms:
            detected, rms = self.detect_sound(threshold)
            if detected:
                return True
            time.sleep_ms(10)
            
        return False
    
    def record_audio(self, duration_ms, filename=None):
        """
        录制音频
        
        参数:
            duration_ms: 录制时长（毫秒）
            filename: 保存文件名，None 不保存
            
        返回:
            音频样本列表
        """
        num_samples = int(self.sample_rate * duration_ms / 1000)
        samples = []
        
        samples_per_read = self.buffer_size // 2
        reads_needed = num_samples // samples_per_read
        
        for _ in range(reads_needed):
            buf = self.read_samples(samples_per_read)
            samples.extend(buf)
            
        # 保存到文件
        if filename:
            self._save_wav(samples, filename)
            
        return samples
    
    def _save_wav(self, samples, filename):
        """保存音频为 WAV 文件"""
        import os
        
        # WAV 文件头
        num_channels = 1
        byte_rate = self.sample_rate * num_channels * self.bits // 8
        block_align = num_channels * self.bits // 8
        data_size = len(samples) * 2
        
        wav_header = bytearray()
        # RIFF chunk
        wav_header.extend(b'RIFF')
        wav_header.extend(struct.pack('<I', 36 + data_size))
        wav_header.extend(b'WAVE')
        # fmt chunk
        wav_header.extend(b'fmt ')
        wav_header.extend(struct.pack('<I', 16))  # Subchunk1Size
        wav_header.extend(struct.pack('<H', 1))   # AudioFormat (PCM)
        wav_header.extend(struct.pack('<H', num_channels))
        wav_header.extend(struct.pack('<I', self.sample_rate))
        wav_header.extend(struct.pack('<I', byte_rate))
        wav_header.extend(struct.pack('<H', block_align))
        wav_header.extend(struct.pack('<H', self.bits))
        # data chunk
        wav_header.extend(b'data')
        wav_header.extend(struct.pack('<I', data_size))
        
        # 写入文件
        with open(filename, 'wb') as f:
            f.write(wav_header)
            for sample in samples:
                f.write(struct.pack('<h', sample))
    
    def deinit(self):
        """释放 I2S 资源"""
        self.audio_in.deinit()
