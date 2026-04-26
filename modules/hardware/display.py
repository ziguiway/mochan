from machine import Pin, SoftI2C
from drivers.ssd1306 import SSD1306_I2C
from drivers.robo_eyes import RoboEyes

class DisplayManager:
    """显示管理器 - 管理 OLED 屏幕和机器人眼睛"""
    
    def __init__(self, sda_pin, scl_pin, width=128, height=64):
        """
        初始化显示管理器
        
        参数:
            sda_pin: I2C SDA 引脚
            scl_pin: I2C SCL 引脚
            width: 屏幕宽度
            height: 屏幕高度
        """
        self._width = width
        self._height = height
        
        # 初始化 I2C 和 OLED
        i2c = SoftI2C(scl=Pin(scl_pin), sda=Pin(sda_pin))
        self._display = SSD1306_I2C(width, height, i2c)
        
        # 初始化机器人眼睛
        self._eyes = RoboEyes(self._display, width, height)
        
        # 清屏
        self.clear()
        
    def clear(self):
        """清屏"""
        self._display.fill(0)
        self._display.show()
        
    def begin(self):
        """启动眼睛动画"""
        self._eyes.begin()
        self._eyes.set_autoblinker(True, 3, 2)
        self._eyes.set_idle_mode(True, 2, 2)
        self._eyes.set_mood('default')
        
    def update(self):
        """更新眼睛动画"""
        self._eyes.update()
        
    def set_mood(self, mood):
        """
        设置眼睛情绪
        
        参数:
            mood: 情绪类型 ('default', 'happy', 'sad', 'angry', 'surprised')
        """
        self._eyes.set_mood(mood)
        
    def show_text(self, text, x=0, y=0):
        """
        显示文本
        
        参数:
            text: 文本内容
            x: X 坐标
            y: Y 坐标
        """
        self._display.text(text, x, y)
        self._display.show()
        
    def draw_audio_level(self, level, max_level=100):
        """
        绘制音频电平指示器
        
        参数:
            level: 当前电平 (0-max_level)
            max_level: 最大电平
        """
        # 保存当前显示内容
        # 在底部绘制音频条
        bar_width = int((level / max_level) * self._width)
        bar_y = self._height - 4
        
        # 清除底部区域
        self._display.fill_rect(0, bar_y, self._width, 4, 0)
        
        # 绘制音频条
        if bar_width > 0:
            self._display.fill_rect(0, bar_y, bar_width, 4, 1)
            
        self._display.show()
        
    def get_display(self):
        """获取原始显示对象"""
        return self._display
        
    def get_eyes(self):
        """获取眼睛对象"""
        return self._eyes
