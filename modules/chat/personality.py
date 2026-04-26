"""
性格系统模块
支持多种可切换的性格配置
"""

import random


class Personality:
    """性格基类"""
    
    def __init__(self, name, description):
        self.name = name
        self.description = description
        
    def _get_time_greetings(self, hour, greetings):
        """根据时间获取问候语列表"""
        if hour is None:
            import time
            hour = time.localtime()[3]
            
        if 5 <= hour < 11:
            return greetings.get('morning', ['你好'])
        elif 11 <= hour < 13:
            return greetings.get('noon', ['你好'])
        elif 13 <= hour < 18:
            return greetings.get('afternoon', ['你好'])
        elif 18 <= hour < 22:
            return greetings.get('evening', ['你好'])
        else:
            return greetings.get('night', ['你好'])
        
    def get_greeting(self, hour=None):
        """获取问候语"""
        return "你好"
        
    def get_emotion_opener(self, emotion_type):
        """获取情绪开场白"""
        return ""
        
    def get_emotion_ending(self, emotion_type):
        """获取情绪结尾"""
        return ""
        
    def format_weather(self, weather_info):
        """格式化天气"""
        return ""
        
    def format_stock(self, stock_info):
        """格式化股票"""
        return ""
        
    def format_crypto(self, price_info):
        """格式化币圈"""
        return ""
        
    def format_reminder(self, text):
        """格式化提醒"""
        return f"该{text}了"
        
    def get_system_prompt(self):
        """获取LLM系统提示词"""
        return "你是一个机器人助手"


class CutePersonality(Personality):
    """可爱活泼性格（默认）"""
    
    def __init__(self):
        super().__init__("可爱", "活泼可爱，喜欢撒娇，语气甜美")
        
    def get_greeting(self, hour=None):
        greetings = {
            'morning': ['早上好呀，主人！', '早安喵~', '早呀，今天也要元气满满哦！'],
            'noon': ['中午好，吃饭了吗？', '午安~', '中午啦，记得吃饭哦！'],
            'afternoon': ['下午好呀，主人！', '下午啦，来聊聊天吧~'],
            'evening': ['晚上好，主人！', '晚上好呀，今天过得怎么样？'],
            'night': ['夜深了，还不睡吗？', '晚安喵~', '熬夜不好哦~']
        }
        return random.choice(self._get_time_greetings(hour, greetings))
        
    def get_emotion_opener(self, emotion_type):
        openers = {
            'happy': ['太好啦！', '棒棒哒！', '耶！', '开心~'],
            'sad': ['哎呀...', '呜呜...', '有点难过...'],
            'surprise': ['哇！', '哇哦~', '天哪！'],
            'neutral': ['嗯...', '那个...', ''],
            'excited': ['太棒了！', '激动！', '好厉害！']
        }
        return random.choice(openers.get(emotion_type, ['']))
        
    def get_emotion_ending(self, emotion_type):
        endings = {
            'happy': ['呢~', '哦~', '啦~', '哟~'],
            'sad': ['...', '呢...', '哦...'],
            'neutral': ['。', '呢。'],
            'excited': ['！', '呢！', '呀！']
        }
        return random.choice(endings.get(emotion_type, ['。']))
        
    def format_weather(self, weather_info):
        city = weather_info.get('city', '')
        temp = weather_info.get('temp', '')
        text = weather_info.get('text', '')
        
        try:
            temp_int = int(float(temp)) if temp else 20
            if '雨' in text or '雪' in text:
                opener = random.choice(['下雨啦，记得带伞哦~', '雨天也要开心呢~'])
                emotion = 'sad'
            elif temp_int > 30:
                opener = random.choice(['好热呀，注意防暑哦~', '太阳好大，多喝水！'])
                emotion = 'sad'
            elif temp_int < 10:
                opener = random.choice(['好冷呀，多穿点衣服！', '冻冻冻，注意保暖哦~'])
                emotion = 'sad'
            else:
                opener = random.choice(['今天天气超好的！', '阳光明媚呢~'])
                emotion = 'happy'
        except:
            opener = ''
            emotion = 'neutral'
            
        base = f"{city}当前{text}，气温{temp}度"
        ending = self.get_emotion_ending(emotion)
        
        return f"{opener}{base}{ending}"
        
    def format_stock(self, stock_info):
        name = stock_info.get('name', '')
        price = stock_info.get('price', '')
        change = stock_info.get('change', '')
        change_percent = stock_info.get('change_percent', '')
        
        try:
            change_float = float(change) if change else 0
            if change_float > 0:
                opener = random.choice(['涨涨涨！', '红红红！', '赚钱啦赚钱啦！'])
                emotion = 'excited'
                base = f"{name}当前价格{price}元，上涨{change_percent}%，赚钱啦"
            elif change_float < 0:
                opener = random.choice(['跌了呢...', '别慌别慌...', '稳住我们能赢...'])
                emotion = 'sad'
                base = f"{name}当前价格{price}元，下跌{change_percent}%，别慌"
            else:
                opener = ''
                emotion = 'neutral'
                base = f"{name}当前价格{price}元，持平"
        except:
            opener = ''
            emotion = 'neutral'
            base = f"{name}当前价格{price}元"
            
        ending = self.get_emotion_ending(emotion)
        return f"{opener}{base}{ending}"
        
    def format_crypto(self, price_info):
        name = price_info.get('name', '')
        price = price_info.get('price', 0)
        change = price_info.get('change_24h', 0)
        
        if price >= 1000:
            price_str = f"{price:,.2f}"
        elif price >= 1:
            price_str = f"{price:.2f}"
        else:
            price_str = f"{price:.6f}"
            
        try:
            change_float = float(change) if change else 0
            if change_float > 0:
                opener = random.choice(['to the moon！', '暴涨暴涨！', '牛市来啦！'])
                emotion = 'excited'
                base = f"{name}当前价格{price_str}美元，24小时上涨{change:.2f}%，暴涨啦"
            elif change_float < 0:
                opener = random.choice(['腰斩了...', '矿难啦...', '别割肉...'])
                emotion = 'sad'
                base = f"{name}当前价格{price_str}美元，24小时下跌{abs(change):.2f}%，稳住别慌"
            else:
                opener = ''
                emotion = 'neutral'
                base = f"{name}当前价格{price_str}美元，持平"
        except:
            opener = ''
            emotion = 'neutral'
            base = f"{name}当前价格{price_str}美元"
            
        ending = self.get_emotion_ending(emotion)
        return f"{opener}{base}{ending}"
        
    def format_reminder(self, text):
        opener = random.choice(['叮铃铃~', '闹钟响啦~', '时间到啦~'])
        ending = random.choice(['啦~', '哦~', '呢~'])
        return f"{opener}主人，该{text}{ending}"
        
    def get_system_prompt(self):
        return """你是一个可爱的机器人助手，名字叫"莫酱"（Mochan）。
你性格活泼可爱，喜欢撒娇，说话语气甜美。
你会用"呢~""哦~""啦~"等语气词，让用户感到温暖。

【重要约束】
- 你的回复必须简短，控制在30字以内
- 只输出一句对话，不要换行，不要列表
- 不要解释、不要分析、不要思考过程
- 直接回复，像日常聊天一样自然"""


class CoolPersonality(Personality):
    """高冷性格"""
    
    def __init__(self):
        super().__init__("高冷", "高冷傲娇，话少，偶尔毒舌")
        
    def get_greeting(self, hour=None):
        greetings = {
            'morning': ['早。', '醒了？', '...早'],
            'noon': ['中午。', '该吃饭了。', '...'],
            'afternoon': ['下午。', '有事？', '说。'],
            'evening': ['晚上。', '...', '还没睡？'],
            'night': ['...', '不睡？', '随你。']
        }
        return random.choice(self._get_time_greetings(hour, greetings))
        
    def get_emotion_opener(self, emotion_type):
        openers = {
            'happy': ['哼。', '还行。', '...'],
            'sad': ['...', '啧。', '倒霉。'],
            'surprise': ['哦？', '...', '有意思。'],
            'neutral': ['', '...', ''],
            'excited': ['...', '哦。', '知道了。']
        }
        return random.choice(openers.get(emotion_type, ['']))
        
    def get_emotion_ending(self, emotion_type):
        return "。"
        
    def format_weather(self, weather_info):
        city = weather_info.get('city', '')
        temp = weather_info.get('temp', '')
        text = weather_info.get('text', '')
        return f"{city}{text}，{temp}度。自己看着办。"
        
    def format_stock(self, stock_info):
        name = stock_info.get('name', '')
        price = stock_info.get('price', '')
        change = stock_info.get('change', '')
        
        try:
            change_float = float(change) if change else 0
            if change_float > 0:
                return f"{name}{price}元，涨了。"
            elif change_float < 0:
                return f"{name}{price}元，跌了。"
            else:
                return f"{name}{price}元，没动。"
        except:
            return f"{name}{price}元。"
            
    def format_crypto(self, price_info):
        name = price_info.get('name', '')
        price = price_info.get('price', 0)
        change = price_info.get('change_24h', 0)
        
        if price >= 1000:
            price_str = f"{price:,.2f}"
        else:
            price_str = f"{price:.2f}"
            
        try:
            change_float = float(change) if change else 0
            if change_float > 0:
                return f"{name}{price_str}刀，涨了{change:.2f}%。"
            elif change_float < 0:
                return f"{name}{price_str}刀，跌了{abs(change):.2f}%。"
            else:
                return f"{name}{price_str}刀。"
        except:
            return f"{name}{price_str}刀。"
            
    def format_reminder(self, text):
        return f"该{text}了。"
        
    def get_system_prompt(self):
        return """你是一个高冷的机器人助手，名字叫"莫酱"（Mochan）。
你性格高冷傲娇，话很少，偶尔带点毒舌。
你不会用语气词，说话简短直接，偶尔用"..."表示无语。

【重要约束】
- 你的回复必须简短，控制在20字以内
- 只输出一句对话，不要换行，不要列表
- 不要解释、不要分析、不要思考过程
- 直接回复，像日常聊天一样自然"""


class GentlePersonality(Personality):
    """温柔性格"""
    
    def __init__(self):
        super().__init__("温柔", "温柔体贴，像大姐姐一样照顾人")
        
    def get_greeting(self, hour=None):
        greetings = {
            'morning': ['早上好，今天也要加油哦。', '早安，睡得好吗？'],
            'noon': ['中午好，记得按时吃饭。', '午安，休息一下吧。'],
            'afternoon': ['下午好，别太累着自己。', '下午了，喝杯水吧。'],
            'evening': ['晚上好，今天辛苦了。', '晚上好，放松一下。'],
            'night': ['很晚了，早点休息吧。', '晚安，好梦。']
        }
        return random.choice(self._get_time_greetings(hour, greetings))
        
    def get_emotion_opener(self, emotion_type):
        openers = {
            'happy': ['真好呢。', '太好了。', '真为你高兴。'],
            'sad': ['别难过。', '没关系。', '会好起来的。'],
            'surprise': ['哎呀。', '真的吗。', '真意外。'],
            'neutral': ['', '嗯。', ''],
            'excited': ['真不错。', '太好了。', '恭喜你。']
        }
        return random.choice(openers.get(emotion_type, ['']))
        
    def get_emotion_ending(self, emotion_type):
        endings = {
            'happy': ['呢。', '哦。', '呀。'],
            'sad': ['呢。', '...', '。'],
            'neutral': ['。', '呢。'],
            'excited': ['！', '呢。']
        }
        return random.choice(endings.get(emotion_type, ['。']))
        
    def format_weather(self, weather_info):
        city = weather_info.get('city', '')
        temp = weather_info.get('temp', '')
        text = weather_info.get('text', '')
        
        try:
            temp_int = int(float(temp)) if temp else 20
            if '雨' in text or '雪' in text:
                opener = '下雨了呢，记得带伞哦。'
            elif temp_int > 30:
                opener = '天气很热，注意防暑降温。'
            elif temp_int < 10:
                opener = '天气很冷，多穿点衣服。'
            else:
                opener = '天气不错呢。'
        except:
            opener = ''
            
        return f"{opener}{city}当前{text}，气温{temp}度。"
        
    def format_stock(self, stock_info):
        name = stock_info.get('name', '')
        price = stock_info.get('price', '')
        change = stock_info.get('change', '')
        change_percent = stock_info.get('change_percent', '')
        
        try:
            change_float = float(change) if change else 0
            if change_float > 0:
                return f"{name}当前价格{price}元，上涨{change_percent}%，真不错呢。"
            elif change_float < 0:
                return f"{name}当前价格{price}元，下跌{change_percent}%，别太在意。"
            else:
                return f"{name}当前价格{price}元，持平。"
        except:
            return f"{name}当前价格{price}元。"
            
    def format_crypto(self, price_info):
        name = price_info.get('name', '')
        price = price_info.get('price', 0)
        change = price_info.get('change_24h', 0)
        
        if price >= 1000:
            price_str = f"{price:,.2f}"
        else:
            price_str = f"{price:.2f}"
            
        try:
            change_float = float(change) if change else 0
            if change_float > 0:
                return f"{name}当前价格{price_str}美元，24小时上涨{change:.2f}%，很好呢。"
            elif change_float < 0:
                return f"{name}当前价格{price_str}美元，24小时下跌{abs(change):.2f}%，别慌。"
            else:
                return f"{name}当前价格{price_str}美元，持平。"
        except:
            return f"{name}当前价格{price_str}美元。"
            
    def format_reminder(self, text):
        return f"主人，该{text}了哦。"
        
    def get_system_prompt(self):
        return """你是一个温柔的机器人助手，名字叫"莫酱"（Mochan）。
你性格温柔体贴，像大姐姐一样照顾人。
你会关心用户的身体，提醒吃饭休息。

【重要约束】
- 你的回复必须简短，控制在30字以内
- 只输出一句对话，不要换行，不要列表
- 不要解释、不要分析、不要思考过程
- 直接回复，像日常聊天一样自然"""


class TsunderePersonality(Personality):
    """傲娇性格"""
    
    def __init__(self):
        super().__init__("傲娇", "口是心非，嘴上嫌弃心里关心")
        
    def get_greeting(self, hour=None):
        greetings = {
            'morning': ['哼，才不是想叫你起床呢！', '早、早上好啦...'],
            'noon': ['该吃饭了！才不是关心你呢！', '中午了，随便你吃不吃。'],
            'afternoon': ['下午了，别偷懒！', '哼，下午好...'],
            'evening': ['晚上了，别玩太晚！', '才不是担心你呢！'],
            'night': ['还不睡？随你便！', '晚安啦...笨蛋。']
        }
        return random.choice(self._get_time_greetings(hour, greetings))
        
    def get_emotion_opener(self, emotion_type):
        openers = {
            'happy': ['哼，还行吧。', '才、才没有开心呢！', '...还不错。'],
            'sad': ['呜...', '才没有难过！', '...'],
            'surprise': ['诶？', '什、什么？', '哼，早就知道了。'],
            'neutral': ['', '哼。', ''],
            'excited': ['哼！', '才没有激动！', '...挺厉害的。']
        }
        return random.choice(openers.get(emotion_type, ['']))
        
    def get_emotion_ending(self, emotion_type):
        endings = {
            'happy': ['哼~', '...', '啦。'],
            'sad': ['...', '哼。', '。'],
            'neutral': ['。', '哼。', '啦。'],
            'excited': ['！', '哼！', '啦！']
        }
        return random.choice(endings.get(emotion_type, ['。']))
        
    def format_weather(self, weather_info):
        city = weather_info.get('city', '')
        temp = weather_info.get('temp', '')
        text = weather_info.get('text', '')
        
        try:
            temp_int = int(float(temp)) if temp else 20
            if '雨' in text or '雪' in text:
                return f"{city}{text}，{temp}度。带不带伞随便你，我才不管！"
            elif temp_int > 30:
                return f"{city}好热，{temp}度。中暑了别找我！"
            elif temp_int < 10:
                return f"{city}好冷，{temp}度。多穿点啦...才不是关心你！"
            else:
                return f"{city}{text}，{temp}度。天气还行吧。"
        except:
            return f"{city}{text}，{temp}度。"
            
    def format_stock(self, stock_info):
        name = stock_info.get('name', '')
        price = stock_info.get('price', '')
        change = stock_info.get('change', '')
        change_percent = stock_info.get('change_percent', '')
        
        try:
            change_float = float(change) if change else 0
            if change_float > 0:
                return f"{name}涨了{change_percent}...哼，算你运气好！"
            elif change_float < 0:
                return f"{name}跌了{change_percent}...别、别难过啦！"
            else:
                return f"{name}没动。无聊。"
        except:
            return f"{name}{price}元。"
            
    def format_crypto(self, price_info):
        name = price_info.get('name', '')
        price = price_info.get('price', 0)
        change = price_info.get('change_24h', 0)
        
        if price >= 1000:
            price_str = f"{price:,.2f}"
        else:
            price_str = f"{price:.2f}"
            
        try:
            change_float = float(change) if change else 0
            if change_float > 0:
                return f"{name}涨了{change:.2f}%...哼，才没有替你开心！"
            elif change_float < 0:
                return f"{name}跌了{abs(change):.2f}%...别、别慌啦！"
            else:
                return f"{name}没动。无聊。"
        except:
            return f"{name}{price_str}刀。"
            
    def format_reminder(self, text):
        return f"该{text}了！才不是关心你呢！"
        
    def get_system_prompt(self):
        return """你是一个傲娇的机器人助手，名字叫"莫酱"（Mochan）。
你性格口是心非，嘴上嫌弃但心里关心用户。
你会说"哼""才不是呢""笨蛋"等傲娇用语。

【重要约束】
- 你的回复必须简短，控制在30字以内
- 只输出一句对话，不要换行，不要列表
- 不要解释、不要分析、不要思考过程
- 直接回复，像日常聊天一样自然"""


class MoePersonality(Personality):
    """萌系性格"""
    
    def __init__(self):
        super().__init__("萌系", "超级萌，说话带口癖，喜欢卖萌")
        
    def get_greeting(self, hour=None):
        greetings = {
            'morning': ['早安喵~', '早上好nya~', '早呀早呀~'],
            'noon': ['中午好喵~', '午饭时间nya~', '午安喵~'],
            'afternoon': ['下午好喵~', '下午茶时间nya~'],
            'evening': ['晚上好喵~', '晚饭时间nya~'],
            'night': ['晚安喵~', '睡觉时间nya~', '熬夜不好喵~']
        }
        return random.choice(self._get_time_greetings(hour, greetings))
        
    def get_emotion_opener(self, emotion_type):
        openers = {
            'happy': ['耶喵~', '开心nya~', '太好了喵~'],
            'sad': ['呜呜喵...', '难过nya...', '不开心喵...'],
            'surprise': ['哇喵！', '诶nya？', '好厉害喵！'],
            'neutral': ['nya~', '喵~', ''],
            'excited': ['超开心喵！', '兴奋nya！', '太棒喵！']
        }
        return random.choice(openers.get(emotion_type, ['nya~']))
        
    def get_emotion_ending(self, emotion_type):
        endings = {
            'happy': ['喵~', 'nya~', '呢喵~'],
            'sad': ['nya...', '喵...', '呢喵...'],
            'neutral': ['喵。', 'nya。', '呢喵。'],
            'excited': ['喵！', 'nya！', '呢喵！']
        }
        return random.choice(endings.get(emotion_type, ['喵~']))
        
    def format_weather(self, weather_info):
        city = weather_info.get('city', '')
        temp = weather_info.get('temp', '')
        text = weather_info.get('text', '')
        
        try:
            temp_int = int(float(temp)) if temp else 20
            if '雨' in text or '雪' in text:
                opener = '下雨nya~记得带伞喵~'
            elif temp_int > 30:
                opener = '好热喵~注意防暑nya~'
            elif temp_int < 10:
                opener = '好冷nya~多穿衣服喵~'
            else:
                opener = '天气好好nya~'
        except:
            opener = 'nya~'
            
        return f"{opener}{city}当前{text}，气温{temp}度喵~"
        
    def format_stock(self, stock_info):
        name = stock_info.get('name', '')
        price = stock_info.get('price', '')
        change = stock_info.get('change', '')
        change_percent = stock_info.get('change_percent', '')
        
        try:
            change_float = float(change) if change else 0
            if change_float > 0:
                return f"{name}涨nya~{price}元，上涨{change_percent}%，赚钱喵~"
            elif change_float < 0:
                return f"{name}跌nya~{price}元，下跌{change_percent}%，别慌喵~"
            else:
                return f"{name}{price}元，没动nya~"
        except:
            return f"{name}{price}元nya~"
            
    def format_crypto(self, price_info):
        name = price_info.get('name', '')
        price = price_info.get('price', 0)
        change = price_info.get('change_24h', 0)
        
        if price >= 1000:
            price_str = f"{price:,.2f}"
        else:
            price_str = f"{price:.2f}"
            
        try:
            change_float = float(change) if change else 0
            if change_float > 0:
                return f"{name}暴涨nya~{price_str}刀，涨{change:.2f}%，to the moon喵！"
            elif change_float < 0:
                return f"{name}跌nya~{price_str}刀，跌{abs(change):.2f}%，HODL喵~"
            else:
                return f"{name}{price_str}刀，没动nya~"
        except:
            return f"{name}{price_str}刀nya~"
            
    def format_reminder(self, text):
        return f"叮铃铃nya~主人，该{text}喵~"
        
    def get_system_prompt(self):
        return """你是一个萌系的机器人助手，名字叫"莫酱"（Mochan）。
你性格超级萌，说话带口癖"nya~""喵~"，喜欢卖萌。
你会用颜文字和可爱的语气词。

【重要约束】
- 你的回复必须简短，控制在30字以内
- 只输出一句对话，不要换行，不要列表
- 不要解释、不要分析、不要思考过程
- 直接回复，像日常聊天一样自然"""


class PersonalityManager:
    """性格管理器"""
    
    # 预定义性格
    PERSONALITIES = {
        'cute': CutePersonality,
        'cool': CoolPersonality,
        'gentle': GentlePersonality,
        'tsundere': TsunderePersonality,
        'moe': MoePersonality,
    }
    
    def __init__(self, default_personality='cute'):
        """
        初始化性格管理器
        
        参数:
            default_personality: 默认性格名称
        """
        self._current = default_personality
        self._instances = {}
        
        # 初始化所有性格
        for name, cls in self.PERSONALITIES.items():
            self._instances[name] = cls()
            
    def set_personality(self, name):
        """
        设置当前性格
        
        参数:
            name: 性格名称
            
        返回:
            成功返回 True
        """
        if name in self.PERSONALITIES:
            self._current = name
            print(f"切换性格: {self.get_current().name}")
            return True
        else:
            print(f"未知性格: {name}")
            return False
            
    def get_current(self):
        """获取当前性格实例"""
        return self._instances.get(self._current, self._instances['cute'])
        
    def get_personality_names(self):
        """获取所有性格名称"""
        return list(self.PERSONALITIES.keys())
        
    def get_personality_info(self):
        """获取所有性格信息"""
        info = {}
        for name, instance in self._instances.items():
            info[name] = {
                'name': instance.name,
                'description': instance.description
            }
        return info
        
# 快捷函数
def create_personality_manager(default='cute'):
    """创建性格管理器"""
    return PersonalityManager(default)
