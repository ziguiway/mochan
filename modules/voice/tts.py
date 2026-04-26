"""
TTS 语音合成客户端

支持多种 TTS API：
1. Edge-TTS - 免费开源，无需 API 密钥
   项目: https://github.com/rany2/edge-tts
   原理: 模拟 Edge 浏览器的朗读功能
2. 曼波 API - 可爱风格的语音合成
   API: https://api.milorapart.top/apis/mbAIsc?text=文本
"""

import socket
import json
import time


class TTSClient:
    """TTS 语音合成客户端"""
    
    # API 类型
    API_EDGE = 'edge'     # Edge-TTS（免费，无需密钥）
    API_MANBO = 'manbo'   # 曼波 API
    
    # 性格音色映射
    # cute 使用曼波 API（可爱语音），其他使用 Edge-TTS 不同音色
    PERSONALITY_VOICES = {
        'cute': 'manbo',                     # 可爱 - 曼波 API（可爱语音）
        'cool': 'zh-CN-YunxiNeural',         # 高冷 - 云希（男声，年轻）
        'gentle': 'zh-CN-XiaomengNeural',    # 温柔 - 晓梦（女声，温柔）
        'tsundere': 'zh-CN-XiaoshuangNeural', # 傲娇 - 晓双（女声，活泼）
        'moe': 'zh-CN-XiaoyouNeural',        # 萌系 - 晓悠（女声，可爱）
    }
    
    def __init__(self, api_type='edge', api_key=None, region='chinaeast2', voice='zh-CN-XiaoxiaoNeural'):
        """
        初始化 TTS 客户端
        
        参数:
            api_type: API 类型 ('edge', 'manbo')
            api_key: API 密钥（Edge-TTS 不需要）
            region: 区域（Edge-TTS 不需要）
            voice: 音色名称（Edge-TTS 需要）
        """
        self._api_type = api_type
        self._api_key = api_key
        self._region = region
        self._voice = voice
        self._personality = 'cute'  # 当前性格
        
        # 曼波 API 地址
        self._manbo_url = 'https://api.milorapart.top/apis/mbAIsc'
        
        # Edge-TTS 配置
        self._edge_url = 'speech.platform.bing.com'
        self._edge_path = '/consumer/speech/synthesize/readaloud/v1'
        
        # 网络超时
        self._timeout = 15
        
        print(f"TTS 客户端初始化: {api_type}")
        
    def set_personality_voice(self, personality):
        """
        根据性格设置音色
        
        参数:
            personality: 性格名称 ('cute', 'cool', 'gentle', 'tsundere', 'moe')
        """
        if personality in self.PERSONALITY_VOICES:
            self._personality = personality
            voice = self.PERSONALITY_VOICES[personality]
            
            # cute 性格使用曼波 API
            if voice == 'manbo':
                self._api_type = self.API_MANBO
                print(f"切换{personality}性格音色: 曼波 API（可爱语音）")
            else:
                # 其他性格使用 Edge-TTS
                self._api_type = self.API_EDGE
                self.set_voice(voice)
                print(f"切换{personality}性格音色: {voice}")
            return True
        else:
            print(f"未知性格: {personality}")
            return False
        
    def synthesize(self, text, save_path='tts_output.wav'):
        """
        合成语音
        
        参数:
            text: 要合成的文本
            save_path: 保存路径
            
        返回:
            成功返回文件路径，失败返回 None
        """
        if not text:
            return None
            
        try:
            if self._api_type == self.API_EDGE:
                return self._synthesize_edge(text, save_path)
            elif self._api_type == self.API_MANBO:
                return self._synthesize_manbo(text, save_path)
            else:
                print(f"不支持的 TTS 类型: {self._api_type}")
                return None
                
        except Exception as e:
            print(f"TTS 合成失败: {e}")
            return None
            
    def _synthesize_edge(self, text, save_path):
        """
        使用 Edge-TTS 合成语音（免费，无需 API 密钥）
        
        原理: 模拟 Edge 浏览器的在线朗读服务
        连接: wss://speech.platform.bing.com/consumer/speech/synthesize/readaloud/v1/
        """
        # Edge-TTS 使用 WebSocket，但我们可以用 HTTP 方式
        # 这里使用简化版 HTTP 请求
        
        try:
            import urequests
            
            # Edge-TTS 的 HTTP 端点
            url = f"https://{self._edge_url}{self._edge_path}"
            
            # 构建 SSML
            ssml = f"""<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='zh-CN'>
    <voice name='{self._voice}'>
        {text}
    </voice>
</speak>"""
            
            # 构建请求头
            headers = {
                'Content-Type': 'application/ssml+xml',
                'X-Microsoft-OutputFormat': 'audio-16khz-128kbitrate-mono-mp3',
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            # 发送请求
            response = urequests.post(url, data=ssml.encode('utf-8'), headers=headers)
            
            if response.status_code == 200:
                # 保存音频文件
                with open(save_path, 'wb') as f:
                    f.write(response.content)
                print(f"Edge-TTS 音频已保存: {save_path} ({len(response.content)} bytes)")
                return save_path
            else:
                print(f"Edge-TTS 请求失败: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"Edge-TTS 合成失败: {e}")
            # 如果失败，尝试备用方法
            return self._synthesize_edge_backup(text, save_path)
            
    def _synthesize_edge_backup(self, text, save_path):
        """
        Edge-TTS 备用方法
        使用直接的 HTTP 请求获取音频
        """
        try:
            # 构建请求 URL
            # 使用 Edge 的在线 TTS 服务
            url = f"https://{self._edge_url}{self._edge_path}"
            
            # 构建 SSML
            ssml = f"""<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='zh-CN'>
    <voice name='{self._voice}'>
        <prosody pitch='+0Hz' rate='+0%' volume='+0%'>
            {text}
        </prosody>
    </voice>
</speak>"""
            
            # 使用 socket 发送请求
            body = ssml.encode('utf-8')
            
            headers = [
                f"POST {self._edge_path} HTTP/1.1",
                f"Host: {self._edge_url}",
                "Content-Type: application/ssml+xml",
                "X-Microsoft-OutputFormat: audio-16khz-128kbitrate-mono-mp3",
                "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                f"Content-Length: {len(body)}"
            ]
            
            request = '\r\n'.join(headers) + '\r\n\r\n'
            request = request.encode('utf-8') + body
            
            # 建立连接
            addr = socket.getaddrinfo(self._edge_url, 443)[0][-1]
            sock = socket.socket()
            sock.settimeout(self._timeout)
            
            sock.connect(addr)
            
            # HTTPS 需要 SSL
            try:
                import ssl
                sock = ssl.wrap_socket(sock)
            except ImportError:
                print("SSL 模块不可用")
                return None
            
            # 发送请求
            sock.send(request)
            
            # 接收响应
            response = b''
            while True:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                response += chunk
                
            sock.close()
            
            # 解析响应
            if b'\r\n\r\n' in response:
                header, body = response.split(b'\r\n\r\n', 1)
                
                if b'200 OK' in header:
                    with open(save_path, 'wb') as f:
                        f.write(body)
                    print(f"Edge-TTS 备用方法成功: {save_path}")
                    return save_path
                else:
                    print(f"Edge-TTS 备用方法失败: {header}")
                    return None
            else:
                return None
                
        except Exception as e:
            print(f"Edge-TTS 备用方法失败: {e}")
            return None
            
    def _synthesize_manbo(self, text, save_path):
        """
        使用曼波 API 合成语音
        
        API: https://api.milorapart.top/apis/mbAIsc?text=文本
        响应: {"code": 200, "msg": "生成完成!", "url": "音频URL"}
        """
        try:
            import urequests
            
            # 构建请求 URL
            url = f"{self._manbo_url}?text={text}"
            
            # 构建请求头
            headers = {
                'Accept': '*/*',
                'Accept-Language': 'zh-CN,zh;q=0.9',
                'Origin': 'https://tool.dayun.cool',
                'Referer': 'https://tool.dayun.cool/',
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            # 发送请求
            response = urequests.get(url, headers=headers)
            
            if response.status_code == 200:
                result = response.json()
                
                if result.get('code') == 200:
                    audio_url = result.get('url')
                    print(f"曼波语音合成成功: {audio_url}")
                    
                    # 下载音频文件
                    return self._download_file(audio_url, save_path)
                else:
                    print(f"曼波 API 错误: {result.get('msg')}")
                    return None
            else:
                print(f"请求失败: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"曼波 API 请求失败: {e}")
            return None
            
    def _download_file(self, url, save_path):
        """下载文件"""
        try:
            import urequests
            response = urequests.get(url)
            if response.status_code == 200:
                with open(save_path, 'wb') as f:
                    f.write(response.content)
                print(f"音频已下载: {save_path}")
                return save_path
            else:
                print(f"下载失败: {response.status_code}")
                return None
        except Exception as e:
            print(f"下载文件失败: {e}")
            return None
            
    def set_voice(self, voice):
        """
        设置音色（仅 Edge-TTS 有效）
        
        参数:
            voice: 音色名称，如 'zh-CN-XiaoxiaoNeural'
        """
        self._voice = voice
        print(f"音色设置为: {voice}")
        
    def get_supported_voices(self):
        """
        获取支持的音色列表（仅 Edge-TTS 有效）
        
        返回:
            音色列表
        """
        # Edge-TTS 支持的中文音色
        voices = [
            'zh-CN-XiaoxiaoNeural',    # 晓晓 - 女声（年轻）
            'zh-CN-XiaoyiNeural',      # 晓伊 - 女声（儿童）
            'zh-CN-YunyangNeural',     # 云扬 - 男声（新闻）
            'zh-CN-YunxiNeural',       # 云希 - 男声（年轻）
            'zh-CN-YunjianNeural',     # 云健 - 男声（旁白）
            'zh-CN-XiaochenNeural',    # 晓晨 - 女声（年轻）
            'zh-CN-XiaohanNeural',     # 晓涵 - 女声（温暖）
            'zh-CN-XiaomengNeural',    # 晓梦 - 女声（温柔）
            'zh-CN-XiaomoNeural',      # 晓墨 - 男声（正式）
            'zh-CN-XiaoqiuNeural',     # 晓秋 - 男声（成熟）
            'zh-CN-XiaoruiNeural',     # 晓睿 - 女声（成熟）
            'zh-CN-XiaoshuangNeural',  # 晓双 - 女声（活泼）
            'zh-CN-XiaoxuanNeural',    # 晓萱 - 女声（甜美）
            'zh-CN-XiaoyanNeural',     # 晓颜 - 女声（标准）
            'zh-CN-XiaoyouNeural',     # 晓悠 - 女声（可爱）
            'zh-CN-YunfengNeural',     # 云枫 - 男声（深情）
            'zh-CN-YunhaoNeural',      # 云浩 - 男声（稳重）
            'zh-CN-YunyeNeural',       # 云野 - 男声（磁性）
            'zh-CN-YunzeNeural',       # 云泽 - 男声（成熟）
        ]
        
        return voices
        
    def test_connection(self):
        """
        测试 API 连接
        
        返回:
            (成功返回 True, 响应信息)
        """
        try:
            result = self.synthesize("你好")
            if result:
                return True, "连接成功"
            else:
                return False, "连接失败"
        except Exception as e:
            return False, str(e)
