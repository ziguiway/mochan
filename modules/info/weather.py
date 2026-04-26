"""
天气服务模块
支持多种免费天气 API（无需 API Key）
"""

import json
import time


class WeatherService:
    """天气查询服务"""
    
    # 免费 API 配置（无需 Key）
    WTTR_URL = 'https://wttr.in/'           # wttr.in（免费，无需 Key）
    
    # 备用 API（需要 Key，但免费额度高）
    HEWEATHER_URL = 'https://devapi.qweather.com/v7/weather/now'
    GEO_URL = 'https://geoapi.qweather.com/v2/city/lookup'
    
    def __init__(self, api_key='', default_city='北京'):
        """
        初始化天气服务
        
        参数:
            api_key: 和风天气 API Key（可选，不使用也能工作）
            default_city: 默认城市
        """
        self._api_key = api_key
        self._default_city = default_city
        self._city_cache = {}  # 城市名称 -> 城市ID 缓存
        self._weather_cache = {}  # 天气缓存
        self._cache_time = 600  # 缓存10分钟
        
    def set_api_key(self, api_key):
        """设置 API Key（可选）"""
        self._api_key = api_key
        
    def set_default_city(self, city):
        """设置默认城市"""
        self._default_city = city
        
    def get_weather(self, city=None):
        """
        获取当前天气（使用免费 API）
        
        参数:
            city: 城市名称，默认使用默认城市
            
        返回:
            天气信息字典，失败返回 None
        """
        city = city or self._default_city
        
        # 检查缓存
        cache_key = f"now_{city}"
        if cache_key in self._weather_cache:
            cache_data, cache_timestamp = self._weather_cache[cache_key]
            if time.time() - cache_timestamp < self._cache_time:
                print(f"使用缓存天气数据: {city}")
                return cache_data
        
        # 优先使用 wttr.in（免费，无需 Key）
        weather_info = self._get_weather_from_wttr(city)
        
        # 如果失败且配置了 Key，尝试和风天气
        if not weather_info and self._api_key:
            weather_info = self._get_weather_from_heweather(city)
            
        if weather_info:
            # 缓存数据
            self._weather_cache[cache_key] = (weather_info, time.time())
            
        return weather_info
        
    def _get_weather_from_wttr(self, city):
        """
        从 wttr.in 获取天气（免费，无需 API Key）
        
        参数:
            city: 城市名称（支持中文）
            
        返回:
            天气信息字典，失败返回 None
        """
        try:
            import urequests
            
            # wttr.in 支持中文城市名
            # 格式: ?format=j1 返回 JSON
            url = f"{self.WTTR_URL}{city}?format=j1&lang=zh"
            
            headers = {
                'User-Agent': 'Mozilla/5.0'
            }
            
            response = urequests.get(url, headers=headers, timeout=15)
            data = response.json()
            
            if 'current_condition' in data and len(data['current_condition']) > 0:
                current = data['current_condition'][0]
                
                # 获取温度（摄氏度）
                temp = current.get('temp_C', '')
                
                # 获取天气描述
                weather_desc = current.get('lang_zh', [{}])[0].get('value', '')
                if not weather_desc:
                    weather_desc = current.get('weatherDesc', [{}])[0].get('value', '')
                
                # 获取湿度
                humidity = current.get('humidity', '')
                
                # 获取风向
                wind_dir = current.get('winddir16Point', '')
                
                # 获取风速
                wind_speed = current.get('windspeedKmph', '')
                
                # 获取体感温度
                feels_like = current.get('FeelsLikeC', '')
                
                # 获取能见度
                visibility = current.get('visibility', '')
                
                weather_info = {
                    'city': city,
                    'temp': temp,
                    'feels_like': feels_like,
                    'text': weather_desc,
                    'wind_dir': wind_dir,
                    'wind_scale': self._kmph_to_scale(wind_speed),
                    'humidity': humidity,
                    'pressure': '',  # wttr.in 不直接提供气压
                    'vis': visibility,
                    'update_time': self._get_current_time()
                }
                
                print(f"获取天气成功 (wttr.in): {city} {temp}°C {weather_desc}")
                return weather_info
            else:
                print(f"wttr.in 返回数据异常: {data.keys() if hasattr(data, 'keys') else data}")
                return None
                
        except Exception as e:
            print(f"wttr.in 获取天气异常: {e}")
            return None
            
    def _get_weather_from_heweather(self, city):
        """
        从和风天气获取天气（需要 API Key）
        
        参数:
            city: 城市名称
            
        返回:
            天气信息字典，失败返回 None
        """
        if not self._api_key:
            return None
            
        try:
            import urequests
            
            # 获取城市ID
            city_id = self._get_city_id(city)
            if not city_id:
                return None
                
            url = f"{self.HEWEATHER_URL}?location={city_id}&key={self._api_key}"
            response = urequests.get(url, timeout=10)
            result = response.json()
            
            if result.get('code') == '200' and result.get('now'):
                now = result['now']
                weather_info = {
                    'city': city,
                    'temp': now.get('temp', ''),
                    'feels_like': now.get('feelsLike', ''),
                    'text': now.get('text', ''),
                    'wind_dir': now.get('windDir', ''),
                    'wind_scale': now.get('windScale', ''),
                    'humidity': now.get('humidity', ''),
                    'pressure': now.get('pressure', ''),
                    'vis': now.get('vis', ''),
                    'update_time': result.get('updateTime', '')
                }
                
                print(f"获取天气成功 (和风): {city} {weather_info['temp']}°C {weather_info['text']}")
                return weather_info
            else:
                print(f"和风天气获取失败: {result}")
                return None
                
        except Exception as e:
            print(f"和风天气获取异常: {e}")
            return None
            
    def _get_city_id(self, city_name):
        """
        获取城市 ID（和风天气专用）
        
        参数:
            city_name: 城市名称
            
        返回:
            城市 ID，失败返回 None
        """
        # 检查缓存
        if city_name in self._city_cache:
            return self._city_cache[city_name]
            
        if not self._api_key:
            return None
            
        try:
            import urequests
            
            url = f"{self.GEO_URL}?location={city_name}&key={self._api_key}"
            response = urequests.get(url, timeout=10)
            result = response.json()
            
            if result.get('code') == '200' and result.get('location'):
                city_id = result['location'][0]['id']
                self._city_cache[city_name] = city_id
                return city_id
            else:
                return None
                
        except Exception as e:
            print(f"获取城市ID异常: {e}")
            return None
            
    def _get_current_time(self):
        """获取当前时间字符串（兼容 MicroPython）"""
        try:
            t = time.localtime()
            return f"{t[0]}-{t[1]:02d}-{t[2]:02d} {t[3]:02d}:{t[4]:02d}:{t[5]:02d}"
        except:
            return ""

    def _kmph_to_scale(self, kmph):
        """
        将风速 km/h 转换为风力等级
        
        参数:
            kmph: 风速（km/h）
            
        返回:
            风力等级字符串
        """
        try:
            speed = float(kmph)
            if speed < 1:
                return '0'
            elif speed < 6:
                return '1'
            elif speed < 12:
                return '2'
            elif speed < 20:
                return '3'
            elif speed < 29:
                return '4'
            elif speed < 39:
                return '5'
            elif speed < 50:
                return '6'
            elif speed < 62:
                return '7'
            elif speed < 75:
                return '8'
            elif speed < 89:
                return '9'
            elif speed < 103:
                return '10'
            elif speed < 118:
                return '11'
            else:
                return '12'
        except:
            return ''
            
    def format_weather(self, weather_info, emotion=False):
        """
        格式化天气信息为自然语言
        
        参数:
            weather_info: 天气信息字典
            emotion: 是否添加情绪化语音
            
        返回:
            格式化后的字符串
        """
        if not weather_info:
            return "获取天气信息失败"
            
        if emotion:
            try:
                from modules.voice.emotion import EmotionVoice
                return EmotionVoice.format_weather(weather_info)
            except:
                pass
                
        city = weather_info['city']
        temp = weather_info['temp']
        text = weather_info['text']
        wind_dir = weather_info['wind_dir']
        wind_scale = weather_info['wind_scale']
        humidity = weather_info['humidity']
        
        # 根据温度给出建议
        suggestion = ""
        try:
            temp_int = int(float(temp)) if temp else 20
            if temp_int > 35:
                suggestion = "天气炎热，注意防暑降温哦~"
            elif temp_int > 28:
                suggestion = "天气较热，可以穿短袖。"
            elif temp_int > 20:
                suggestion = "温度适宜，适合出门活动。"
            elif temp_int > 10:
                suggestion = "天气较凉，记得加件外套。"
            else:
                suggestion = "天气寒冷，注意保暖！"
        except:
            suggestion = ""
        
        result = f"{city}当前{text}，气温{temp}度"
        if wind_dir and wind_scale:
            result += f"，{wind_dir}风{wind_scale}级"
        if humidity:
            result += f"，湿度{humidity}%"
        if suggestion:
            result += f"。{suggestion}"
            
        return result


# 天气代码对照表（和风天气）
WEATHER_CODES = {
    '100': '晴',
    '101': '多云',
    '102': '少云',
    '103': '晴间多云',
    '104': '阴',
    '150': '晴（夜）',
    '151': '多云（夜）',
    '152': '少云（夜）',
    '153': '晴间多云（夜）',
    '300': '阵雨',
    '301': '强阵雨',
    '302': '雷阵雨',
    '303': '强雷阵雨',
    '304': '雷阵雨伴有冰雹',
    '305': '小雨',
    '306': '中雨',
    '307': '大雨',
    '308': '极端降雨',
    '309': '毛毛雨',
    '310': '暴雨',
    '311': '大暴雨',
    '312': '特大暴雨',
    '313': '冻雨',
    '314': '小到中雨',
    '315': '中到大雨',
    '316': '大到暴雨',
    '317': '暴雨到大暴雨',
    '318': '大暴雨到特大暴雨',
    '399': '雨',
    '400': '小雪',
    '401': '中雪',
    '402': '大雪',
    '403': '暴雪',
    '404': '雨夹雪',
    '405': '雨雪天气',
    '406': '阵雨夹雪',
    '407': '阵雪',
    '408': '小到中雪',
    '409': '中到大雪',
    '410': '大到暴雪',
    '499': '雪',
    '500': '薄雾',
    '501': '雾',
    '502': '霾',
    '503': '扬沙',
    '504': '浮尘',
    '507': '沙尘暴',
    '508': '强沙尘暴',
    '509': '浓雾',
    '510': '强浓雾',
    '511': '中度霾',
    '512': '重度霾',
    '513': '严重霾',
    '514': '大雾',
    '515': '特强浓雾',
    '900': '热',
    '901': '冷',
    '999': '未知',
}
