"""
MAX98357 I2S 音频功放驱动

MAX98357 是一款无需 I2C 配置的即插即用型 D 类音频功放。
只需要 I2S 信号即可工作，通过 SD 引脚控制关断/开启。

接线说明：
- BCLK: I2S 位时钟
- LRC (WS): I2S 字选择（左右声道时钟）
- DIN: I2S 数据输入
- SD: 关断控制（高电平=正常工作，低电平=关断）
- GAIN: 增益控制（可接电阻或直接接地/接高）
"""

from machine import Pin, I2S


class MAX98357:
    """MAX98357 I2S 音频功放驱动"""

    def __init__(self, bclk_pin, lrc_pin, din_pin, sd_pin=None, sample_rate=16000):
        """
        初始化 MAX98357

        参数:
            bclk_pin: I2S 位时钟引脚
            lrc_pin: I2S 字选择（左右声道时钟）引脚
            din_pin: I2S 数据输入引脚
            sd_pin: 关断控制引脚（可选，None 表示不控制）
            sample_rate: 采样率（默认 16000）
        """
        self._bclk = bclk_pin
        self._lrc = lrc_pin
        self._din = din_pin
        self._sd_pin = sd_pin
        self._sample_rate = sample_rate

        # 初始化 SD 引脚（如果提供）
        self._sd = None
        if sd_pin is not None:
            self._sd = Pin(sd_pin, Pin.OUT)
            self._sd.value(1)  # 默认开启

        # 初始化 I2S
        self._i2s = None
        self._init_i2s()

    def _init_i2s(self):
        """初始化 I2S 接口"""
        try:
            self._i2s = I2S(
                1,  # I2S ID (ESP32 支持 I2S 0 和 I2S 1)
                bck=Pin(self._bclk),
                ws=Pin(self._lrc),
                sdout=Pin(self._din),
                mode=I2S.TX,  # 发送模式
                bits=16,      # 16 位采样
                format=I2S.MONO,  # 单声道
                rate=self._sample_rate,
                ibuf=2048     # 内部缓冲区大小
            )
        except Exception as e:
            print(f"I2S 初始化失败: {e}")
            self._i2s = None

    def play(self, audio_data):
        """
        播放音频数据

        参数:
            audio_data: 音频数据（bytes 或 bytearray）

        返回:
            实际写入的字节数
        """
        if self._i2s is None:
            return 0

        try:
            return self._i2s.write(audio_data)
        except Exception as e:
            print(f"播放失败: {e}")
            return 0

    def stop(self):
        """停止播放"""
        if self._i2s:
            self._i2s.deinit()
            self._i2s = None

    def shutdown(self):
        """关断功放（进入低功耗模式）"""
        if self._sd:
            self._sd.value(0)

    def wake(self):
        """唤醒功放"""
        if self._sd:
            self._sd.value(1)

    def set_volume(self, volume):
        """
        设置音量（通过软件增益）

        参数:
            volume: 音量 0.0 ~ 1.0
        """
        # MAX98357 没有数字音量控制，需要通过硬件 GAIN 引脚或软件缩放
        # 这里仅作占位，实际音量控制需要在音频数据处理时实现
        pass

    def deinit(self):
        """释放资源"""
        # 先关闭 SD 引脚（关断功放），再释放 I2S
        if self._sd:
            self._sd.value(0)
        self.stop()
