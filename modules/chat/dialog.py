import time
from modules.chat.llm import LLMClient
from modules.info.weather import WeatherService
from modules.info.reminder import ReminderService
from modules.info.stock import StockService, FundService
from modules.info.crypto import CryptoService
from modules.smarthome.controller import SmartHomeController

class DialogManager:
    """对话管理器 - 管理语音对话流程"""
    
    # 对话状态
    STATE_IDLE = 0          # 空闲
    STATE_LISTENING = 1     # 监听中
    STATE_THINKING = 2      # 思考中
    STATE_SPEAKING = 3      # 播报中
    
    def __init__(self, llm_client, voice_handler=None, display_manager=None, audio_manager=None, config=None):
        """
        初始化对话管理器
        
        参数:
            llm_client: LLM 客户端实例
            voice_handler: 语音处理器实例
            display_manager: 显示管理器实例
            audio_manager: 音频管理器实例（用于 TTS 播报）
            config: 配置字典
        """
        self._llm = llm_client
        self._voice = voice_handler
        self._display = display_manager
        self._audio = audio_manager
        self._config = config or {}
        
        # 状态
        self._state = self.STATE_IDLE
        self._last_state_change = time.ticks_ms()
        
        # 对话内容
        self._current_question = ""
        self._current_answer = ""
        
        # 初始化服务
        self._init_services()
        
        # 回调
        self.on_action = None
        self.on_speak_start = None
        self.on_speak_end = None
        
    def _init_services(self):
        """初始化各种服务"""
        # 天气服务
        weather_api_key = self._config.get('weather_api_key', '')
        default_city = self._config.get('default_city', '北京')
        self._weather = WeatherService(weather_api_key, default_city)
        
        # 定时提醒服务
        self._reminder = ReminderService()
        self._reminder.on_reminder = self._on_reminder_trigger
        
        # 股票服务
        self._stock = StockService()
        self._fund = FundService()
        
        # 加密货币服务
        self._crypto = CryptoService()
        
        # 智能家居服务
        smarthome_backend = self._config.get('smarthome_backend', 'miio')
        self._smarthome = SmartHomeController(backend=smarthome_backend, config=self._config)
        
    def update(self):
        """更新对话状态（在主循环中调用）"""
        # 更新提醒服务
        self._reminder.update()
        
        if self._state == self.STATE_IDLE:
            self._update_idle()
        elif self._state == self.STATE_LISTENING:
            self._update_listening()
        elif self._state == self.STATE_THINKING:
            self._update_thinking()
        elif self._state == self.STATE_SPEAKING:
            self._update_speaking()
            
    def _update_idle(self):
        """空闲状态 - 等待唤醒"""
        pass
            
    def _update_listening(self):
        """监听状态 - 收集用户语音"""
        pass
        
    def _update_thinking(self):
        """思考状态 - 处理用户输入"""
        if self._current_question:
            # 先检查是否是特定服务请求
            answer = self._check_service_commands(self._current_question)
            
            if not answer:
                # 不是服务命令，调用 LLM
                answer, action = self._llm.chat(self._current_question)
                
                # 执行动作
                if action and self.on_action:
                    self.on_action(action)
            
            self._current_answer = answer
            
            # 切换到播报状态
            self._set_state(self.STATE_SPEAKING)
            
    def _update_speaking(self):
        """播报状态 - 输出回复"""
        if self._current_answer:
            # 显示回复
            if self._display:
                self._display.set_mood('happy')

            # 播报回复（TTS）
            if self._audio:
                print(f"莫酱: {self._current_answer}")
                self._audio.speak(self._current_answer, block=True)
            else:
                print(f"莫酱: {self._current_answer}")

            # 播报完成后返回空闲
            self._set_state(self.STATE_IDLE)
            self._current_question = ""
            self._current_answer = ""
                
    def ask(self, question):
        """
        直接提问（文本输入）

        参数:
            question: 用户问题

        返回:
            (回答, 动作)
        """
        self._current_question = question

        # 先检查是否是特定服务请求
        answer = self._check_service_commands(question)
        action = None

        if not answer:
            # 不是服务命令，调用 LLM
            answer, action = self._llm.chat(question)

        self._current_answer = answer

        # 执行动作
        if action and self.on_action:
            self.on_action(action)

        # 切换到播报状态，由 _update_speaking 处理播报
        self._set_state(self.STATE_SPEAKING)

        return answer, action
        
    def _check_service_commands(self, text):
        """
        检查是否是服务命令
        
        参数:
            text: 用户输入文本
            
        返回:
            如果是服务命令返回回复文本，否则返回 None
        """
        text = text.strip().lower()
        
        # 天气查询
        if self._check_weather_command(text):
            return self._handle_weather(text)
            
        # 定时提醒
        if self._check_reminder_command(text):
            return self._handle_reminder(text)
            
        # 股票查询
        if self._check_stock_command(text):
            return self._handle_stock(text)
            
        # 加密货币查询
        if self._check_crypto_command(text):
            return self._handle_crypto(text)
            
        # 智能家居控制
        if self._check_smarthome_command(text):
            return self._handle_smarthome(text)
            
        return None
        
    def _check_weather_command(self, text):
        """检查是否是天气命令"""
        keywords = ['天气', '温度', '下雨', '下雪', '刮风', '几度']
        return any(kw in text for kw in keywords)
        
    def _check_reminder_command(self, text):
        """检查是否是提醒命令"""
        keywords = ['提醒', '叫我', '记得', '别忘了', '闹钟']
        return any(kw in text for kw in keywords)
        
    def _check_stock_command(self, text):
        """检查是否是股票命令"""
        keywords = ['股票', '股价', '基金', '茅台', '比亚迪', '涨', '跌']
        # 排除币圈相关
        crypto_keywords = ['比特币', '以太坊', '币', 'btc', 'eth']
        has_stock = any(kw in text for kw in keywords)
        has_crypto = any(kw in text for kw in crypto_keywords)
        return has_stock and not has_crypto
        
    def _check_crypto_command(self, text):
        """检查是否是加密货币命令"""
        keywords = ['比特币', '以太坊', '币圈', 'btc', 'eth', '加密货币', '数字货币']
        return any(kw in text for kw in keywords)
        
    def _handle_weather(self, text):
        """处理天气查询"""
        print("处理天气查询...")
        
        # 提取城市名（简化处理）
        city = None
        import ure
        
        # 匹配 "XX天气"
        match = ure.search(r'(\S+?)的?天气', text)
        if match:
            city = match.group(1)
            # 过滤掉一些词
            if city in ['今天', '明天', '后天', '现在', '当前']:
                city = None
                
        # 获取天气
        weather_info = self._weather.get_weather(city)
        
        if weather_info:
            return self._weather.format_weather(weather_info)
        else:
            return "获取天气信息失败，请检查网络或 API 配置"
            
    def _handle_reminder(self, text):
        """处理定时提醒"""
        print("处理定时提醒...")
        
        # 解析自然语言
        result = self._reminder.parse_natural_language(text)
        
        if result:
            reminder_text, trigger_time, repeat = result
            reminder_id = self._reminder.add_reminder(reminder_text, trigger_time, repeat)
            
            if reminder_id:
                time_str = self._reminder._format_time(trigger_time)
                return f"好的，我会在{time_str}提醒你{reminder_text}"
            else:
                return "添加提醒失败，提醒列表已满"
        else:
            # 查询提醒列表
            if '查看' in text or '列表' in text or '有哪些' in text:
                return self._reminder.format_reminder_list()
            elif '清除' in text or '删除' in text:
                self._reminder.clear_all()
                return "已清除所有提醒"
            else:
                return "我没听懂你想设置什么提醒，可以说\"10分钟后叫我喝水\""
                
    def _handle_stock(self, text):
        """处理股票查询"""
        print("处理股票查询...")
        
        # 提取股票名称
        stock_name = None
        
        # 常见股票映射
        stock_keywords = {
            '茅台': '茅台', '贵州茅台': '茅台',
            '比亚迪': '比亚迪',
            '腾讯': '腾讯',
            '阿里': '阿里巴巴', '阿里巴巴': '阿里巴巴',
            '美团': '美团',
            '小米': '小米',
            '宁德': '宁德时代',
            '隆基': '隆基绿能',
            '招商': '招商银行',
            '平安': '中国平安',
            '五粮': '五粮液',
        }
        
        for keyword, name in stock_keywords.items():
            if keyword in text:
                stock_name = name
                break
                
        if not stock_name:
            # 尝试匹配 "XX股票/股价"
            import ure
            match = ure.search(r'(\S+?)(?:股票|股价|怎么样|如何)', text)
            if match:
                stock_name = match.group(1)
                
        if stock_name:
            stock_info = self._stock.get_stock_info(stock_name)
            if stock_info:
                return self._stock.format_stock(stock_info)
            else:
                return f"获取{stock_name}股票信息失败"
        else:
            return "请告诉我你想查询哪只股票，比如\"茅台股票怎么样\""
            
    def _handle_crypto(self, text):
        """处理加密货币查询"""
        print("处理加密货币查询...")
        
        # 提取币种名称
        coin_name = None
        
        # 常见币种映射
        crypto_keywords = {
            '比特币': '比特币', 'btc': '比特币', 'BTC': '比特币',
            '以太坊': '以太坊', 'eth': '以太坊', 'ETH': '以太坊',
            '币安币': '币安币', 'bnb': '币安币', 'BNB': '币安币',
            '瑞波': '瑞波币', 'xrp': '瑞波币', 'XRP': '瑞波币',
            '艾达': '艾达币', 'ada': '艾达币', 'ADA': '艾达币',
            '索拉纳': '索拉纳', 'sol': '索拉纳', 'SOL': '索拉纳',
            '狗狗币': '狗狗币', 'doge': '狗狗币', 'DOGE': '狗狗币',
        }
        
        for keyword, name in crypto_keywords.items():
            if keyword in text:
                coin_name = name
                break
                
        if not coin_name:
            # 尝试匹配 "XX币"
            import ure
            match = ure.search(r'(\S+?)币', text)
            if match:
                coin_name = match.group(1) + '币'
                
        if coin_name:
            price_info = self._crypto.get_price(coin_name)
            if price_info:
                return self._crypto.format_price(price_info)
            else:
                return f"获取{coin_name}价格失败"
        else:
            # 查询市场概况
            if '市场' in text or '行情' in text or '大盘' in text:
                global_data = self._crypto.get_global_data()
                if global_data:
                    return self._crypto.format_global(global_data)
                else:
                    return "获取市场数据失败"
            else:
                return "请告诉我你想查询哪种加密货币，比如\"比特币多少钱\""
                
    def _check_smarthome_command(self, text):
        """检查是否是智能家居命令"""
        keywords = ['开', '关', '打开', '关闭', '灯', '空调', '窗帘', '插座', '电视']
        return any(kw in text for kw in keywords)
        
    def _handle_smarthome(self, text):
        """处理智能家居控制"""
        print("处理智能家居控制...")
        
        if not self._smarthome.is_enabled():
            return "智能家居功能未配置，请在配置中设置 Home Assistant 地址和 Token"
            
        result = self._smarthome.execute_command(text)
        if result:
            return result
        else:
            return "我没听懂你想控制什么设备，可以说\"开灯\"、\"关空调\"等"
        
    def _on_reminder_trigger(self, text):
        """提醒触发回调"""
        print(f"提醒触发: {text}")
        
        # 播报提醒
        reminder_text = f"主人，该{text}了！"
        
        if self._audio:
            self._audio.speak(reminder_text)
        else:
            print(reminder_text)
            
        # 显示提醒
        if self._display:
            self._display.set_mood('surprised')
            
    def start_conversation(self):
        """开始对话模式"""
        self._set_state(self.STATE_LISTENING)
        print("进入对话模式，请说话...")
        
    def end_conversation(self):
        """结束对话模式"""
        self._set_state(self.STATE_IDLE)
        print("退出对话模式")
        
    def get_state(self):
        """获取当前状态"""
        return self._state
        
    def get_state_text(self):
        """获取状态文本"""
        states = {
            self.STATE_IDLE: '空闲',
            self.STATE_LISTENING: '监听中',
            self.STATE_THINKING: '思考中',
            self.STATE_SPEAKING: '播报中'
        }
        return states.get(self._state, '未知')
        
    def _set_state(self, state):
        """设置状态"""
        if self._state != state:
            self._state = state
            self._last_state_change = time.ticks_ms()
            print(f"对话状态: {self.get_state_text()}")
            
    def clear_conversation(self):
        """清除对话历史"""
        self._llm.clear_history()
        self._current_question = ""
        self._current_answer = ""
        print("对话历史已清除")
        
    # 服务配置方法
    def set_weather_api_key(self, api_key):
        """设置天气 API Key"""
        self._weather.set_api_key(api_key)
        
    def set_default_city(self, city):
        """设置默认城市"""
        self._weather.set_default_city(city)
