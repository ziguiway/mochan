"""
配置文件示例

使用说明：
1. 复制此文件为 config.py
2. 修改 config.py 中的配置
3. config.py 已被添加到 .gitignore，不会被提交
"""

# ================= 硬件引脚配置 =================
PIN_CONFIG = {
    # 电机引脚
    'motor_lf': 0,      # 左前轮 - 前进
    'motor_lb': 1,      # 左后轮 - 后退
    'motor_rf': 2,      # 右前轮 - 前进
    'motor_rb': 3,      # 右后轮 - 后退
    'motor_stby': 10,   # 电机驱动待机控制
    
    # OLED 引脚
    'oled_sda': 8,      # I2C SDA
    'oled_scl': 9,      # I2C SCL
    
    # INMP441 I2S 引脚
    'i2s_sck': 4,       # I2S 串行时钟
    'i2s_ws': 5,        # I2S 字选择
    'i2s_sd': 6,        # I2S 串行数据
}

# ================= WiFi 配置 =================
WIFI_CONFIG = {
    'ssid': 'mochan',
    'password': '',
}

# ================= 功能开关 =================
FEATURE_CONFIG = {
    'voice_enabled': True,      # 语音功能
    'llm_enabled': True,        # LLM 对话功能
}

# ================= LLM API 配置 =================
# 支持的 API 类型: 'openai', 'qwen', 'deepseek', 'gemini', 'custom'
LLM_CONFIG = {
    'api_type': 'custom',       # API 类型
    'api_key': 'your-api-key-here',  # API 密钥（请替换为你的密钥）
    'api_url': 'https://aicoding.bwits.cn:90/v1',  # API 地址
    'model': 'kimi-k2-5',       # 模型名称
}

# 模型名称参考：
# kimi-k2.5 -> 'kimi-k2-5'
# glm-5     -> 'glm-5-0'
# glm-5.1   -> 'glm-5-1'

# ================= 随机模式配置 =================
MODE_CONFIG = {
    'default_mode': 'normal',   # 默认模式: 'off', 'soft', 'normal'
}


def get_robot_config():
    """
    获取完整的机器人配置字典
    
    返回:
        配置字典，可直接传递给 Robot 类
    """
    from mochan.core.robot import Robot
    
    mode_map = {
        'off': Robot.MODE_OFF,
        'soft': Robot.MODE_SOFT,
        'normal': Robot.MODE_NORMAL
    }
    
    return {
        # 引脚配置
        'motor_lf': PIN_CONFIG['motor_lf'],
        'motor_lb': PIN_CONFIG['motor_lb'],
        'motor_rf': PIN_CONFIG['motor_rf'],
        'motor_rb': PIN_CONFIG['motor_rb'],
        'motor_stby': PIN_CONFIG['motor_stby'],
        'oled_sda': PIN_CONFIG['oled_sda'],
        'oled_scl': PIN_CONFIG['oled_scl'],
        'i2s_sck': PIN_CONFIG['i2s_sck'],
        'i2s_ws': PIN_CONFIG['i2s_ws'],
        'i2s_sd': PIN_CONFIG['i2s_sd'],
        
        # WiFi 配置
        'wifi_ssid': WIFI_CONFIG['ssid'],
        'wifi_password': WIFI_CONFIG['password'],
        
        # 功能开关
        'voice_enabled': FEATURE_CONFIG['voice_enabled'],
        'llm_enabled': FEATURE_CONFIG['llm_enabled'],
        
        # LLM 配置
        'llm_api_type': LLM_CONFIG['api_type'],
        'llm_api_key': LLM_CONFIG['api_key'],
        'llm_api_url': LLM_CONFIG['api_url'],
        'llm_model': LLM_CONFIG['model'],
        
        # 模式配置
        'default_mode': mode_map.get(MODE_CONFIG['default_mode'], Robot.MODE_NORMAL),
    }
