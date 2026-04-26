"""
百度语音识别客户端

免费额度：
- 短语音识别标准版：200万次/月
- 实时语音识别：10小时/月
- 语音唤醒：3个自定义唤醒词

文档: https://ai.baidu.com/ai-doc/SPEECH/
"""

import json
import time


class ASRClient:
    """百度语音识别客户端"""
    
    # API 地址
    TOKEN_URL = 'https://aip.baidubce.com/oauth/2.0/token'
    ASR_URL = 'https://vop.baidu.com/server_api'
    
    def __init__(self, api_key, secret_key):
        """
        初始化 ASR 客户端
        
        参数:
            api_key: API Key
            secret_key: Secret Key
        """
        self._api_key = api_key
        self._secret_key = secret_key
        self._access_token = None
        self._token_expire_time = 0
        
    def _get_access_token(self):
        """获取 Access Token"""
        # 检查 Token 是否过期
        if self._access_token and time.time() < self._token_expire_time:
            return self._access_token
            
        try:
            import urequests
            
            url = f"{self.TOKEN_URL}?grant_type=client_credentials&client_id={self._api_key}&client_secret={self._secret_key}"
            
            response = urequests.post(url)
            result = response.json()
            
            if 'access_token' in result:
                self._access_token = result['access_token']
                # Token 有效期通常为 30 天，这里设置为 25 天后刷新
                self._token_expire_time = time.time() + 25 * 24 * 3600
                print("Access Token 获取成功")
                return self._access_token
            else:
                print(f"获取 Token 失败: {result}")
                return None
                
        except Exception as e:
            print(f"获取 Token 异常: {e}")
            return None
            
    def recognize(self, audio_data, sample_rate=16000, format='pcm'):
        """
        语音识别
        
        参数:
            audio_data: 音频数据（bytes）
            sample_rate: 采样率，默认 16000
            format: 音频格式，'pcm' 或 'wav'
            
        返回:
            识别结果文本，失败返回 None
        """
        token = self._get_access_token()
        if not token:
            return None
            
        try:
            import urequests
            import ubinascii
            
            # 构建请求
            url = f"{self.ASR_URL}?cuid=mochan&token={token}"
            
            # 将音频数据转为 base64
            audio_base64 = ubinascii.b2a_base64(audio_data).decode('utf-8')
            
            # 构建请求体
            data = {
                'format': format,
                'rate': sample_rate,
                'channel': 1,
                'cuid': 'mochan',
                'token': token,
                'speech': audio_base64,
                'len': len(audio_data)
            }
            
            headers = {
                'Content-Type': 'application/json'
            }
            
            # 发送请求
            response = urequests.post(url, json=data, headers=headers)
            result = response.json()
            
            if result.get('err_no') == 0:
                text = result['result'][0]
                print(f"语音识别结果: {text}")
                return text
            else:
                print(f"识别失败: {result.get('err_msg')}")
                return None
                
        except Exception as e:
            print(f"识别异常: {e}")
            return None
            
    def recognize_from_file(self, file_path, sample_rate=16000):
        """
        从文件识别语音
        
        参数:
            file_path: 音频文件路径
            sample_rate: 采样率
            
        返回:
            识别结果文本
        """
        try:
            with open(file_path, 'rb') as f:
                audio_data = f.read()
            return self.recognize(audio_data, sample_rate)
        except Exception as e:
            print(f"读取文件失败: {e}")
            return None


class WakeWordDetector:
    """唤醒词检测器"""
    
    def __init__(self, wake_words=None):
        """
        初始化唤醒词检测器
        
        参数:
            wake_words: 唤醒词列表，如 ['莫酱', '小莫']
        """
        self._wake_words = wake_words or ['莫酱']
        self._is_active = False
        self._active_timeout = 30000  # 活跃状态超时时间（毫秒）
        self._last_active_time = 0
        
    def check(self, text):
        """
        检查文本是否包含唤醒词
        
        参数:
            text: 识别到的文本
            
        返回:
            包含唤醒词返回 True
        """
        if not text:
            return False
            
        text = text.lower()
        for word in self._wake_words:
            if word.lower() in text:
                self._activate()
                return True
                
        return False
        
    def _activate(self):
        """激活唤醒状态"""
        self._is_active = True
        self._last_active_time = time.ticks_ms()
        print(f"唤醒词 detected! 进入活跃状态")
        
    def is_active(self):
        """
        检查是否处于活跃状态
        
        返回:
            活跃返回 True
        """
        if not self._is_active:
            return False
            
        # 检查是否超时
        if time.ticks_diff(time.ticks_ms(), self._last_active_time) > self._active_timeout:
            self._is_active = False
            print("活跃状态超时，进入休眠")
            return False
            
        return True
        
    def deactivate(self):
        """手动关闭活跃状态"""
        self._is_active = False
        print("进入休眠状态")

    def update_active_time(self):
        """更新活跃时间（用于延长活跃状态）"""
        self._last_active_time = time.ticks_ms()
        
    def set_wake_words(self, words):
        """
        设置唤醒词
        
        参数:
            words: 唤醒词列表
        """
        self._wake_words = words
        print(f"唤醒词设置为: {words}")
        
    def set_timeout(self, timeout_ms):
        """
        设置活跃超时时间
        
        参数:
            timeout_ms: 超时时间（毫秒）
        """
        self._active_timeout = timeout_ms
        print(f"活跃超时设置为: {timeout_ms}ms")
