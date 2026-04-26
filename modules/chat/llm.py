import socket
import json
import time

try:
    from modules.voice.emotion import EmotionVoice
except:
    EmotionVoice = None

class LLMClient:
    """大语言模型客户端 - 支持多种 LLM API"""
    
    # 支持的 API 类型
    API_OPENAI = 'openai'
    API_QWEN = 'qwen'           # 通义千问
    API_DEEPSEEK = 'deepseek'
    API_GEMINI = 'gemini'
    API_CUSTOM = 'custom'       # 自定义 OpenAI 兼容 API
    
    def __init__(self, api_type='qwen', api_key=None, api_url=None, model=None):
        """
        初始化 LLM 客户端
        
        参数:
            api_type: API 类型 ('openai', 'qwen', 'deepseek', 'gemini', 'custom')
            api_key: API 密钥
            api_url: 自定义 API 地址
            model: 模型名称
        """
        self._api_type = api_type
        self._api_key = api_key
        self._api_url = api_url
        self._model = model
        
        # 默认 API 地址
        self._default_urls = {
            self.API_OPENAI: 'https://api.openai.com/v1/chat/completions',
            self.API_QWEN: 'https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation',
            self.API_DEEPSEEK: 'https://api.deepseek.com/chat/completions',
            self.API_GEMINI: 'https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent',
            self.API_CUSTOM: api_url  # 自定义地址
        }
        
        # 对话历史
        self._conversation_history = []
        self._max_history = 10
        
        # 系统提示词（会从性格系统动态获取）
        self._system_prompt = self._get_personality_prompt()
        
        # 网络超时
        self._timeout = 10
        
    def _get_personality_prompt(self):
        """从性格系统获取提示词"""
        if EmotionVoice:
            try:
                return EmotionVoice.get_system_prompt()
            except:
                pass
                
        # 默认提示词
        return """你是一个可爱的机器人助手，名字叫"莫酱"（Mochan）。
你性格活泼、友好，喜欢和人聊天。
你的回答应该简短有趣，适合语音播报。

你可以控制机器人做以下动作：前进、后退、左转、右转、停止。
当用户要求你移动时，请在回答中包含动作指令，格式为：[动作:前进]、[动作:后退]、[动作:左转]、[动作:右转]、[动作:停止]。

你还可以控制智能家居设备，如开灯、关灯、打开空调、关闭窗帘等。
当用户要求控制智能家居时，请在回答中包含设备控制指令，格式为：[设备:灯,动作:开]、[设备:空调,动作:关]、[设备:窗帘,动作:开]。"""
        
    def set_system_prompt(self, prompt):
        """设置系统提示词"""
        self._system_prompt = prompt
        
    def update_personality(self):
        """更新性格提示词"""
        self._system_prompt = self._get_personality_prompt()
        
    def clear_history(self):
        """清除对话历史"""
        self._conversation_history = []
        
    def chat(self, message):
        """
        发送消息并获取回复
        
        参数:
            message: 用户消息
            
        返回:
            (回复内容, 动作指令)
        """
        if not self._api_key:
            return "API 密钥未设置，请在配置中设置 API 密钥", None
            
        # 添加用户消息到历史
        self._add_message('user', message)
        
        try:
            # 构建请求
            request_data = self._build_request(message)
            
            # 发送请求
            response = self._send_request(request_data)
            
            # 解析响应
            reply, action = self._parse_response(response)
            
            # 添加助手回复到历史
            if reply:
                self._add_message('assistant', reply)
                
            return reply, action
            
        except Exception as e:
            print(f"LLM 请求错误: {e}")
            return f"抱歉，我遇到了问题: {str(e)}", None
            
    def _build_request(self, message):
        """构建 API 请求"""
        if self._api_type == self.API_OPENAI or self._api_type == self.API_DEEPSEEK or self._api_type == self.API_CUSTOM:
            messages = [{"role": "system", "content": self._system_prompt}]
            messages.extend(self._conversation_history)
            
            # 确定模型名称
            if self._model:
                model_name = self._model
            elif self._api_type == self.API_OPENAI:
                model_name = "gpt-3.5-turbo"
            elif self._api_type == self.API_DEEPSEEK:
                model_name = "deepseek-chat"
            else:
                model_name = "default"
            
            return {
                "model": model_name,
                "messages": messages,
                "max_tokens": 80,
                "temperature": 0.7,
                "stream": False
            }
            
        elif self._api_type == self.API_QWEN:
            # 通义千问格式
            messages = [{"role": "system", "content": self._system_prompt}]
            for msg in self._conversation_history:
                messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
                
            return {
                "model": "qwen-turbo",
                "input": {
                    "messages": messages
                },
                "parameters": {
                    "max_tokens": 80,
                    "temperature": 0.7,
                    "result_format": "message"
                }
            }
            
        elif self._api_type == self.API_GEMINI:
            # Gemini 格式
            contents = [{"role": "user", "parts": [{"text": self._system_prompt + "\n\n用户: " + message}]}]
            return {
                "contents": contents,
                "generationConfig": {
                    "maxOutputTokens": 80,
                    "temperature": 0.7
                }
            }
            
        return {}
        
    def _send_request(self, data):
        """发送 HTTP 请求"""
        url = self._api_url or self._default_urls.get(self._api_type)
        if not url:
            raise ValueError(f"未知的 API 类型: {self._api_type}")
            
        # 解析 URL
        if url.startswith('https://'):
            port = 443
            host = url[8:].split('/')[0]
            path = '/' + '/'.join(url[8:].split('/')[1:])
        else:
            port = 80
            host = url[7:].split('/')[0]
            path = '/' + '/'.join(url[7:].split('/')[1:])
            
        # 构建请求体
        body = json.dumps(data).encode('utf-8')
        
        # 构建 HTTP 请求
        headers = [
            f"POST {path} HTTP/1.1",
            f"Host: {host}",
            "Content-Type: application/json",
            f"Content-Length: {len(body)}"
        ]
        
        # 添加认证头
        if self._api_type in [self.API_OPENAI, self.API_DEEPSEEK, self.API_CUSTOM]:
            headers.append(f"Authorization: Bearer {self._api_key}")
        elif self._api_type == self.API_QWEN:
            headers.append(f"Authorization: Bearer {self._api_key}")
        elif self._api_type == self.API_GEMINI:
            path += f"?key={self._api_key}"
            
        request = '\r\n'.join(headers) + '\r\n\r\n'
        request = request.encode('utf-8') + body
        
        # 建立连接
        addr = socket.getaddrinfo(host, port)[0][-1]
        sock = socket.socket()
        sock.settimeout(self._timeout)
        
        try:
            sock.connect(addr)
            
            # 如果使用 HTTPS，需要 SSL
            if port == 443:
                try:
                    import ssl
                    sock = ssl.wrap_socket(sock)
                except ImportError:
                    return {"error": "SSL 模块不可用，无法使用 HTTPS"}
                    
            # 发送请求
            sock.send(request)

            # 接收响应（限制最大接收大小，防止内存溢出）
            MAX_RESPONSE_SIZE = 32768  # 32KB 上限
            response = b''
            while True:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                response += chunk
                if len(response) > MAX_RESPONSE_SIZE:
                    print("响应过大，截断接收")
                    break

            # 解析响应
            response_text = response.decode('utf-8')

            # 分离头部和主体
            if '\r\n\r\n' in response_text:
                _, body = response_text.split('\r\n\r\n', 1)
                return json.loads(body)
            else:
                return json.loads(response_text)
                
        finally:
            sock.close()
            
    def _parse_response(self, response):
        """解析 API 响应"""
        if 'error' in response:
            error_msg = response['error'].get('message', '未知错误')
            return f"API 错误: {error_msg}", None
            
        reply = ""
        action = None
        
        if self._api_type in [self.API_OPENAI, self.API_DEEPSEEK, self.API_CUSTOM]:
            if 'choices' in response and len(response['choices']) > 0:
                reply = response['choices'][0]['message']['content']
                
        elif self._api_type == self.API_QWEN:
            if 'output' in response and 'choices' in response['output']:
                reply = response['output']['choices'][0]['message']['content']
            elif 'output' in response and 'text' in response['output']:
                reply = response['output']['text']
                
        elif self._api_type == self.API_GEMINI:
            if 'candidates' in response and len(response['candidates']) > 0:
                content = response['candidates'][0]['content']
                if 'parts' in content and len(content['parts']) > 0:
                    reply = content['parts'][0]['text']
                    
        # 提取动作指令
        if reply:
            action = self._extract_action(reply)
            # 移除动作标记
            reply = self._remove_action_markers(reply)
            
        return reply.strip(), action
        
    def _extract_action(self, text):
        """从回复中提取动作指令"""
        import ure
        
        # 查找 [动作:xxx] 格式（机器人移动）
        match = ure.search(r'\[动作:(\w+)\]', text)
        if match:
            action = match.group(1)
            action_map = {
                '前进': 'forward',
                '后退': 'backward',
                '左转': 'left',
                '右转': 'right',
                '停止': 'stop'
            }
            return action_map.get(action, action)
            
        # 查找 [设备:xxx,动作:xxx] 格式（智能家居）
        match = ure.search(r'\[设备:(\w+),动作:(\w+)\]', text)
        if match:
            device = match.group(1)
            action = match.group(2)
            return f"smarthome_{device}_{action}"
            
        # 查找英文动作指令
        action_keywords = {
            'forward': ['前进', '向前', '往前走'],
            'backward': ['后退', '向后', '往后退'],
            'left': ['左转', '向左'],
            'right': ['右转', '向右'],
            'stop': ['停止', '停下', '别动']
        }
        
        for action, keywords in action_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    return action
                    
        return None
        
    def _remove_action_markers(self, text):
        """移除动作标记"""
        import ure
        text = ure.sub(r'\[动作:\w+\]', '', text)
        text = ure.sub(r'\[设备:\w+,动作:\w+\]', '', text)
        return text
        
    def _add_message(self, role, content):
        """添加消息到历史"""
        self._conversation_history.append({
            "role": role,
            "content": content,
            "timestamp": time.time()
        })
        
        # 限制历史长度
        if len(self._conversation_history) > self._max_history:
            self._conversation_history = self._conversation_history[-self._max_history:]
            
    def test_connection(self):
        """测试 API 连接"""
        try:
            reply, _ = self.chat("你好")
            return True, reply
        except Exception as e:
            return False, str(e)
