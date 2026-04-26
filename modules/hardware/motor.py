from machine import Pin

class MotorController:
    """电机控制器 - 管理机器人运动"""
    
    # 动作常量
    STOP = 0
    FORWARD = 1
    BACKWARD = 2
    LEFT = 3
    RIGHT = 4
    
    def __init__(self, lf_pin, lb_pin, rf_pin, rb_pin, stby_pin):
        """
        初始化电机控制器
        
        参数:
            lf_pin: 左前进引脚
            lb_pin: 左后退引脚
            rf_pin: 右前进引脚
            rb_pin: 右后退引脚
            stby_pin: 待机控制引脚
        """
        self._lf = Pin(lf_pin, Pin.OUT)
        self._lb = Pin(lb_pin, Pin.OUT)
        self._rf = Pin(rf_pin, Pin.OUT)
        self._rb = Pin(rb_pin, Pin.OUT)
        self._stby = Pin(stby_pin, Pin.OUT)
        
        # 初始状态
        self._stby.value(0)
        self._current_action = self.STOP
        
    def enable(self):
        """启用电机驱动"""
        self._stby.value(1)
        
    def disable(self):
        """禁用电机驱动"""
        self._stby.value(0)
        
    def move(self, action):
        """
        执行动作
        
        参数:
            action: 动作类型 (STOP, FORWARD, BACKWARD, LEFT, RIGHT)
        """
        self._current_action = action
        
        if action == self.STOP:
            self._lf.value(0)
            self._lb.value(0)
            self._rf.value(0)
            self._rb.value(0)
        elif action == self.FORWARD:
            self._lf.value(1)
            self._lb.value(0)
            self._rf.value(1)
            self._rb.value(0)
        elif action == self.BACKWARD:
            self._lf.value(0)
            self._lb.value(1)
            self._rf.value(0)
            self._rb.value(1)
        elif action == self.LEFT:
            self._lf.value(0)
            self._lb.value(1)
            self._rf.value(1)
            self._rb.value(0)
        elif action == self.RIGHT:
            self._lf.value(1)
            self._lb.value(0)
            self._rf.value(0)
            self._rb.value(1)
            
    def move_for(self, action, duration_ms):
        """
        执行动作一段时间

        参数:
            action: 动作类型
            duration_ms: 持续时间（毫秒）
        """
        import time
        self.move(action)
        # 使用非阻塞方式：记录开始时间，在主循环中检查
        self._move_end_time = time.ticks_ms() + duration_ms
        self._scheduled_stop = True

    def update(self):
        """在主循环中调用，检查是否需要停止"""
        import time
        if getattr(self, '_scheduled_stop', False):
            if time.ticks_diff(time.ticks_ms(), self._move_end_time) >= 0:
                self.move(self.STOP)
                self._scheduled_stop = False
        
    def stop(self):
        """停止电机"""
        self.move(self.STOP)
        
    def get_current_action(self):
        """获取当前动作"""
        return self._current_action
        
    def is_moving(self):
        """检查是否在运动中"""
        return self._current_action != self.STOP
