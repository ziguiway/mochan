"""
定时提醒服务模块
支持自然语言设置提醒
"""

import time
import json


class ReminderService:
    """定时提醒服务"""
    
    def __init__(self):
        """初始化提醒服务"""
        self._reminders = []  # 提醒列表
        self._max_reminders = 20  # 最大提醒数量
        self._last_check = 0  # 上次检查时间
        self._check_interval = 1000  # 检查间隔（毫秒）
        
        # 回调函数
        self.on_reminder = None  # 提醒触发回调
        
    def add_reminder(self, text, trigger_time, repeat=None):
        """
        添加提醒
        
        参数:
            text: 提醒内容
            trigger_time: 触发时间戳（毫秒）
            repeat: 重复类型，None=不重复, 'daily'=每天, 'weekly'=每周
            
        返回:
            提醒ID，失败返回 None
        """
        if len(self._reminders) >= self._max_reminders:
            print("提醒列表已满")
            return None
            
        reminder_id = len(self._reminders) + 1
        
        reminder = {
            'id': reminder_id,
            'text': text,
            'trigger_time': trigger_time,
            'repeat': repeat,
            'enabled': True,
            'created_at': time.ticks_ms()
        }
        
        self._reminders.append(reminder)
        print(f"添加提醒 #{reminder_id}: {text} 在 {self._format_time(trigger_time)}")
        
        return reminder_id
        
    def remove_reminder(self, reminder_id):
        """
        删除提醒
        
        参数:
            reminder_id: 提醒ID
            
        返回:
            成功返回 True
        """
        for i, reminder in enumerate(self._reminders):
            if reminder['id'] == reminder_id:
                self._reminders.pop(i)
                print(f"删除提醒 #{reminder_id}")
                return True
        return False
        
    def clear_all(self):
        """清除所有提醒"""
        self._reminders.clear()
        print("清除所有提醒")
        
    def get_reminders(self):
        """获取所有提醒"""
        return [r for r in self._reminders if r['enabled']]
        
    def parse_natural_language(self, text):
        """
        解析自然语言设置提醒
        
        参数:
            text: 自然语言文本，如"10分钟后叫我喝水"
            
        返回:
            (reminder_text, trigger_time, repeat) 或 None
        """
        text = text.strip()
        
        # 解析 "X分钟后/小时后" 
        import ure
        
        # 匹配 "X分钟后"
        match = ure.search(r'(\d+)\s*分钟后', text)
        if match:
            minutes = int(match.group(1))
            trigger_time = time.ticks_ms() + minutes * 60 * 1000
            
            # 提取提醒内容
            reminder_text = text.replace(match.group(0), '').strip()
            # 去掉 "提醒我"、"叫我" 等前缀
            reminder_text = self._clean_reminder_text(reminder_text)
            
            return (reminder_text, trigger_time, None)
            
        # 匹配 "X小时后"
        match = ure.search(r'(\d+)\s*小时后', text)
        if match:
            hours = int(match.group(1))
            trigger_time = time.ticks_ms() + hours * 3600 * 1000
            
            reminder_text = text.replace(match.group(0), '').strip()
            reminder_text = self._clean_reminder_text(reminder_text)
            
            return (reminder_text, trigger_time, None)
            
        # 匹配 "X秒后"
        match = ure.search(r'(\d+)\s*秒后', text)
        if match:
            seconds = int(match.group(1))
            trigger_time = time.ticks_ms() + seconds * 1000
            
            reminder_text = text.replace(match.group(0), '').strip()
            reminder_text = self._clean_reminder_text(reminder_text)
            
            return (reminder_text, trigger_time, None)
            
        # 匹配 "明天X点"
        match = ure.search(r'明天(\d+)\s*点', text)
        if match:
            hour = int(match.group(1))
            # 计算明天的时间
            # 注意：这里简化处理，实际需要更复杂的日期计算
            trigger_time = time.ticks_ms() + 24 * 3600 * 1000  # 明天现在
            # 调整到指定小时
            # 简化处理，实际需要 RTC 支持
            
            reminder_text = text.replace(match.group(0), '').strip()
            reminder_text = self._clean_reminder_text(reminder_text)
            
            return (reminder_text, trigger_time, 'daily')
            
        # 匹配 "每天X点"
        match = ure.search(r'每天(\d+)\s*点', text)
        if match:
            hour = int(match.group(1))
            trigger_time = time.ticks_ms() + 24 * 3600 * 1000
            
            reminder_text = text.replace(match.group(0), '').strip()
            reminder_text = self._clean_reminder_text(reminder_text)
            
            return (reminder_text, trigger_time, 'daily')
            
        return None
        
    def _clean_reminder_text(self, text):
        """清理提醒文本"""
        # 去掉常见前缀
        prefixes = ['提醒我', '叫我', '让我', '记得', '别忘了']
        for prefix in prefixes:
            if text.startswith(prefix):
                text = text[len(prefix):].strip()
                break
                
        # 去掉 "去"、"要" 等字
        if text.startswith('去'):
            text = text[1:].strip()
        if text.startswith('要'):
            text = text[1:].strip()
            
        return text if text else "该做某事了"
        
    def update(self):
        """
        更新提醒状态（需要在主循环中调用）
        """
        current_time = time.ticks_ms()
        
        # 控制检查频率
        if time.ticks_diff(current_time, self._last_check) < self._check_interval:
            return
            
        self._last_check = current_time
        
        # 检查所有提醒
        for reminder in self._reminders:
            if not reminder['enabled']:
                continue
                
            if current_time >= reminder['trigger_time']:
                # 触发提醒
                self._trigger_reminder(reminder)
                
    def _trigger_reminder(self, reminder):
        """触发提醒"""
        print(f"提醒触发: {reminder['text']}")
        
        # 调用回调
        if self.on_reminder:
            self.on_reminder(reminder['text'])
            
        # 处理重复
        if reminder['repeat'] == 'daily':
            # 每天重复，设置为明天同一时间
            reminder['trigger_time'] += 24 * 3600 * 1000
            print(f"设置明天重复提醒")
        elif reminder['repeat'] == 'weekly':
            # 每周重复
            reminder['trigger_time'] += 7 * 24 * 3600 * 1000
            print(f"设置下周重复提醒")
        else:
            # 不重复，禁用
            reminder['enabled'] = False
            
    def _format_time(self, timestamp_ms):
        """格式化时间"""
        # 简化显示，实际需要 RTC 支持
        seconds = (timestamp_ms - time.ticks_ms()) // 1000
        if seconds < 0:
            return "已过期"
        elif seconds < 60:
            return f"{seconds}秒后"
        elif seconds < 3600:
            return f"{seconds // 60}分钟后"
        else:
            return f"{seconds // 3600}小时后"
            
    def format_reminder_list(self):
        """格式化提醒列表"""
        if not self._reminders:
            return "当前没有提醒"
            
        result = []
        for reminder in self._reminders:
            if reminder['enabled']:
                time_str = self._format_time(reminder['trigger_time'])
                repeat_str = ""
                if reminder['repeat'] == 'daily':
                    repeat_str = "(每天)"
                elif reminder['repeat'] == 'weekly':
                    repeat_str = "(每周)"
                result.append(f"#{reminder['id']} {reminder['text']} - {time_str}{repeat_str}")
                
        return "\n".join(result) if result else "当前没有待执行的提醒"


# 辅助函数
def create_reminder_from_text(text):
    """
    从自然语言创建提醒的快捷函数
    
    参数:
        text: 如"10分钟后叫我喝水"
        
    返回:
        解析结果或 None
    """
    service = ReminderService()
    return service.parse_natural_language(text)
