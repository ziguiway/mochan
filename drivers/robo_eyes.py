import time
import random

class RoboEyes:
    def __init__(self, display, width, height):
        self.display = display
        self.width = width
        self.height = height
        
        # 眼睛参数
        self.eye_width = 24
        self.eye_height = 24
        self.eye_spacing = 16
        self.eye_y = 20
        
        # 眼睛位置
        self.left_eye_x = (width // 2) - self.eye_spacing - self.eye_width
        self.right_eye_x = (width // 2) + self.eye_spacing
        
        # 动画状态
        self.autoblinker = False
        self.autoblink_interval = 3
        self.autoblink_variation = 2
        self.last_blink = 0
        self.next_blink = 3000
        
        self.idle_mode = False
        self.idle_interval = 2
        self.idle_variation = 2
        self.last_idle = 0
        self.next_idle = 2000
        
        self.mood = 'default'
        self.is_blinking = False
        self.blink_start = 0
        self.blink_duration = 150
        
        self.eye_offset_x = 0
        self.eye_offset_y = 0
        self.target_offset_x = 0
        self.target_offset_y = 0
        
    def begin(self):
        """初始化眼睛"""
        self.draw_eyes()
        
    def set_autoblinker(self, enabled, interval=3, variation=2):
        """设置自动眨眼"""
        self.autoblinker = enabled
        self.autoblink_interval = interval * 1000
        self.autoblink_variation = variation * 1000
        self.next_blink = self.autoblink_interval + random.randint(0, self.autoblink_variation)
        
    def set_idle_mode(self, enabled, interval=2, variation=2):
        """设置空闲模式"""
        self.idle_mode = enabled
        self.idle_interval = interval * 1000
        self.idle_variation = variation * 1000
        self.next_idle = self.idle_interval + random.randint(0, self.idle_variation)
        
    def set_mood(self, mood):
        """设置情绪"""
        self.mood = mood
        
    def draw_eyes(self):
        """绘制眼睛"""
        self.display.fill(0)
        
        # 计算当前眼睛高度（眨眼效果）
        eye_h = self.eye_height
        if self.is_blinking:
            elapsed = time.ticks_diff(time.ticks_ms(), self.blink_start)
            if elapsed < self.blink_duration // 2:
                # 闭眼中
                eye_h = self.eye_height - int((elapsed / (self.blink_duration // 2)) * self.eye_height)
            elif elapsed < self.blink_duration:
                # 睁眼中
                eye_h = int(((elapsed - self.blink_duration // 2) / (self.blink_duration // 2)) * self.eye_height)
            else:
                self.is_blinking = False
                eye_h = self.eye_height
        
        # 绘制左眼
        self.draw_eye(self.left_eye_x + self.eye_offset_x, self.eye_y + self.eye_offset_y, 
                      self.eye_width, eye_h)
        
        # 绘制右眼
        self.draw_eye(self.right_eye_x + self.eye_offset_x, self.eye_y + self.eye_offset_y, 
                      self.eye_width, eye_h)
        
        self.display.show()
        
    def draw_eye(self, x, y, w, h):
        """绘制单个眼睛"""
        # 根据情绪调整眼睛形状
        if self.mood == 'happy':
            # 开心的眼睛（倒U形）
            self.draw_round_rect(x, y, w, h, 8, 1)
            # 绘制瞳孔
            pupil_y = y + h // 2 + 2
            self.display.fill_rect(x + w//2 - 3, pupil_y, 6, 6, 1)
        elif self.mood == 'sad':
            # 悲伤的眼睛（正U形）
            self.draw_round_rect(x, y, w, h, 8, 1)
            pupil_y = y + h // 2 - 2
            self.display.fill_rect(x + w//2 - 3, pupil_y, 6, 6, 1)
        elif self.mood == 'angry':
            # 生气的眼睛（斜眼）
            self.draw_round_rect(x, y, w, h, 4, 1)
            self.display.fill_rect(x + w//2 - 2, y + h//2 - 2, 4, 4, 1)
        elif self.mood == 'surprised':
            # 惊讶的眼睛（大圆眼）
            r = min(w, h) // 2 - 2
            self.draw_circle(x + w//2, y + h//2, r, 1)
            self.draw_circle(x + w//2, y + h//2, r - 4, 1)
        else:
            # 默认眼睛（椭圆形）
            self.draw_round_rect(x, y, w, h, 6, 1)
            # 绘制瞳孔
            self.display.fill_rect(x + w//2 - 3, y + h//2 - 3, 6, 6, 1)
            
    def draw_round_rect(self, x, y, w, h, r, color):
        """绘制圆角矩形"""
        # 主体矩形
        self.display.fill_rect(x + r, y, w - 2*r, h, color)
        self.display.fill_rect(x, y + r, w, h - 2*r, color)
        # 四个角
        self.draw_circle_helper(x + r, y + r, r, 1, color)
        self.draw_circle_helper(x + w - r - 1, y + r, r, 2, color)
        self.draw_circle_helper(x + w - r - 1, y + h - r - 1, r, 4, color)
        self.draw_circle_helper(x + r, y + h - r - 1, r, 8, color)
        
    def draw_circle_helper(self, x0, y0, r, cornername, color):
        """绘制圆形辅助函数"""
        f = 1 - r
        ddF_x = 1
        ddF_y = -2 * r
        x = 0
        y = r
        
        while x < y:
            if f >= 0:
                y -= 1
                ddF_y += 2
                f += ddF_y
            x += 1
            ddF_x += 2
            f += ddF_x
            
            if cornername & 0x1:
                self.display.pixel(x0 + x, y0 - y, color)
                self.display.pixel(x0 + y, y0 - x, color)
            if cornername & 0x2:
                self.display.pixel(x0 + y, y0 - x, color)
                self.display.pixel(x0 - x, y0 - y, color)
            if cornername & 0x4:
                self.display.pixel(x0 - x, y0 + y, color)
                self.display.pixel(x0 - y, y0 + x, color)
            if cornername & 0x8:
                self.display.pixel(x0 - y, y0 + x, color)
                self.display.pixel(x0 + x, y0 + y, color)
                
    def draw_circle(self, x0, y0, r, color):
        """绘制圆形"""
        f = 1 - r
        ddF_x = 1
        ddF_y = -2 * r
        x = 0
        y = r
        
        self.display.pixel(x0, y0 + r, color)
        self.display.pixel(x0, y0 - r, color)
        self.display.pixel(x0 + r, y0, color)
        self.display.pixel(x0 - r, y0, color)
        
        while x < y:
            if f >= 0:
                y -= 1
                ddF_y += 2
                f += ddF_y
            x += 1
            ddF_x += 2
            f += ddF_x
            
            self.display.pixel(x0 + x, y0 + y, color)
            self.display.pixel(x0 - x, y0 + y, color)
            self.display.pixel(x0 + x, y0 - y, color)
            self.display.pixel(x0 - x, y0 - y, color)
            self.display.pixel(x0 + y, y0 + x, color)
            self.display.pixel(x0 - y, y0 + x, color)
            self.display.pixel(x0 + y, y0 - x, color)
            self.display.pixel(x0 - y, y0 - x, color)
            
    def blink(self):
        """眨眼"""
        if not self.is_blinking:
            self.is_blinking = True
            self.blink_start = time.ticks_ms()
            
    def update(self):
        """更新眼睛动画"""
        current_time = time.ticks_ms()
        
        # 自动眨眼
        if self.autoblinker:
            if time.ticks_diff(current_time, self.last_blink) > self.next_blink:
                self.blink()
                self.last_blink = current_time
                self.next_blink = self.autoblink_interval + random.randint(0, self.autoblink_variation)
                
        # 空闲模式 - 随机移动眼睛
        if self.idle_mode and not self.is_blinking:
            if time.ticks_diff(current_time, self.last_idle) > self.next_idle:
                self.target_offset_x = random.randint(-5, 5)
                self.target_offset_y = random.randint(-3, 3)
                self.last_idle = current_time
                self.next_idle = self.idle_interval + random.randint(0, self.idle_variation)
                
        # 平滑移动眼睛
        if self.eye_offset_x < self.target_offset_x:
            self.eye_offset_x += 1
        elif self.eye_offset_x > self.target_offset_x:
            self.eye_offset_x -= 1
            
        if self.eye_offset_y < self.target_offset_y:
            self.eye_offset_y += 1
        elif self.eye_offset_y > self.target_offset_y:
            self.eye_offset_y -= 1
            
        # 绘制
        self.draw_eyes()
