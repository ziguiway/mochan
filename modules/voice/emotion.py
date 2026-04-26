"""
情绪化语音格式化模块
支持性格切换，让机器人说话更生动
"""

from modules.chat.personality import PersonalityManager


class EmotionVoice:
    """情绪化语音生成器"""
    
    _manager = None
    
    @classmethod
    def _get_manager(cls):
        """获取性格管理器"""
        if cls._manager is None:
            cls._manager = PersonalityManager()
        return cls._manager
        
    @classmethod
    def set_personality(cls, name):
        """切换性格"""
        return cls._get_manager().set_personality(name)
        
    @classmethod
    def get_current_personality(cls):
        """获取当前性格"""
        return cls._get_manager().get_current()
        
    @classmethod
    def format_weather(cls, weather_info):
        """
        格式化天气信息
        
        参数:
            weather_info: 天气信息字典
            
        返回:
            格式化后的字符串
        """
        if not weather_info:
            return "获取天气信息失败"
            
        personality = cls.get_current_personality()
        return personality.format_weather(weather_info)
        
    @classmethod
    def format_stock(cls, stock_info):
        """
        格式化股票信息
        
        参数:
            stock_info: 股票信息字典
            
        返回:
            格式化后的字符串
        """
        if not stock_info:
            return "获取股票信息失败"
            
        personality = cls.get_current_personality()
        return personality.format_stock(stock_info)
        
    @classmethod
    def format_crypto(cls, price_info):
        """
        格式化加密货币信息
        
        参数:
            price_info: 价格信息字典
            
        返回:
            格式化后的字符串
        """
        if not price_info:
            return "获取币价失败"
            
        personality = cls.get_current_personality()
        return personality.format_crypto(price_info)
        
    @classmethod
    def format_reminder(cls, text):
        """
        格式化提醒
        
        参数:
            text: 提醒内容
            
        返回:
            格式化后的字符串
        """
        personality = cls.get_current_personality()
        return personality.format_reminder(text)
        
    @classmethod
    def format_greeting(cls, hour=None):
        """
        根据时间生成问候语
        
        参数:
            hour: 小时 (0-23)，默认当前时间
            
        返回:
            问候语
        """
        personality = cls.get_current_personality()
        return personality.get_greeting(hour)
        
    @classmethod
    def get_system_prompt(cls):
        """获取当前性格的LLM系统提示词"""
        personality = cls.get_current_personality()
        return personality.get_system_prompt()
        
    @classmethod
    def get_personality_info(cls):
        """获取所有性格信息"""
        return cls._get_manager().get_personality_info()
        
    @classmethod
    def get_personality_names(cls):
        """获取所有性格名称"""
        return cls._get_manager().get_personality_names()


# 快捷函数
def set_personality(name):
    """快捷切换性格"""
    return EmotionVoice.set_personality(name)


def get_personality_list():
    """获取性格列表"""
    return EmotionVoice.get_personality_names()
