#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LLM 测试脚本
测试不同性格的大语言模型回复
"""

import requests
import json
import time
import re


class LLMTester:
    """LLM 测试器"""

    def __init__(self):
        # API 配置
        self.api_key = 'sk-LohCwAkpHUr1WXuzOjVYMZk3N7WOs71MY9hSvmtPAWEwhuEe'
        self.api_url = 'https://aicoding.bwits.cn:90/v1/chat/completions'
        self.model = 'kimi-k2.5'

    def chat(self, message, system_prompt, temperature=0.7):
        """
        发送消息到 LLM

        参数:
            message: 用户消息
            system_prompt: 系统提示词
            temperature: 温度参数

        返回:
            LLM 回复
        """
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.api_key}'
        }

        # 在系统提示词中强制要求直接输出
        enhanced_prompt = system_prompt + "\n\n【强制要求】请直接回复用户的问题，只输出最终的对话内容。禁止输出思考过程、分析步骤、编号列表、检查清单或任何元数据。"

        data = {
            'model': self.model,
            'messages': [
                {'role': 'system', 'content': enhanced_prompt},
                {'role': 'user', 'content': message}
            ],
            'max_tokens': 150,
            'temperature': temperature,
            'stream': False,
            'enable_thinking': False  # 关闭推理模式，直接回复
        }

        try:
            response = requests.post(
                self.api_url,
                headers=headers,
                json=data,
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()

                # 处理不同 API 格式
                if 'choices' in result and len(result['choices']) > 0:
                    choice = result['choices'][0]
                    if 'message' in choice:
                        msg = choice['message']
                        # kimi-k2.5 可能返回 reasoning_content（思考过程）
                        # 优先返回 content，如果没有则返回 reasoning_content
                        content = msg.get('content')
                        reasoning = msg.get('reasoning_content')

                        if content and content.strip():
                            return content.strip()
                        elif reasoning and reasoning.strip():
                            # 从 reasoning 中提取最后一行作为回复
                            lines = reasoning.strip().split('\n')
                            # 找最后一行非空的
                            for line in reversed(lines):
                                line = line.strip()
                                if line and not line.startswith('用户') and not line.startswith('根据'):
                                    return line
                            return reasoning[:100]  # 如果提取失败，返回前100字
                        else:
                            return '无内容'
                    elif 'text' in choice:
                        return choice['text']
                    else:
                        return f"未知格式"
                else:
                    return f"无 choices"
            else:
                return f'API 错误: {response.status_code} - {response.text}'

        except Exception as e:
            return f'请求异常: {str(e)}'


def clean_reply(reply):
    """清理回复内容，移除思考过程和格式标记"""
    if not reply:
        return ''

    # 移除常见的思考标记
    patterns = [
        r'^\d+\.\s*',  # 数字序号
        r'^["\']+',     # 开头引号
        r'["\']+$',     # 结尾引号
        r'^[-\*]+\s*',  # 开头横线或星号
        r'^(检查|优化|语气|保持|使用|角色|回复|内容|字数|思考|分析|步骤).*?[：:]\s*',  # 指令前缀
        r'^\d+\s*[\.\)]\s*',  # 数字列表
    ]

    cleaned = reply.strip()
    for pattern in patterns:
        cleaned = re.sub(pattern, '', cleaned, flags=re.MULTILINE)

    # 过滤掉特殊Unicode字符（保留中英文和常用标点）
    cleaned = re.sub(r'[^\u4e00-\u9fff\u3000-\u303f\uff00-\uffef\w\s\.\,\!\?\-\:\;\"\'\(\)\[\]\{\}]', '', cleaned)

    return cleaned.strip()


def test_personalities():
    """测试不同性格的 LLM 回复"""

    # 性格提示词
    personalities = {
        'cute': {
            'name': '可爱',
            'prompt': '''你是一个可爱的机器人助手，名字叫"莫酱"（Mochan）。
你性格活泼可爱，喜欢撒娇，说话语气甜美。
你会用"呢~""哦~""啦~"等语气词，让用户感到温暖。
你说话简洁，每次回复控制在50字以内。'''
        },
        'cool': {
            'name': '高冷',
            'prompt': '''你是一个高冷的机器人助手，名字叫"莫酱"（Mochan）。
你性格高冷傲娇，话很少，偶尔带点毒舌。
你不会用语气词，说话简短直接，偶尔用"..."表示无语。
你每次回复控制在20字以内，能不说就不说。'''
        },
        'gentle': {
            'name': '温柔',
            'prompt': '''你是一个温柔的机器人助手，名字叫"莫酱"（Mochan）。
你性格温柔体贴，像大姐姐一样照顾人。
你会关心用户的身体，提醒吃饭休息。
你说话温和，每次回复控制在50字以内。'''
        },
        'tsundere': {
            'name': '傲娇',
            'prompt': '''你是一个傲娇的机器人助手，名字叫"莫酱"（Mochan）。
你性格口是心非，嘴上嫌弃但心里关心用户。
你会说"哼""才不是呢""笨蛋"等傲娇用语。
你每次回复控制在50字以内，要体现出傲娇的感觉。'''
        },
        'moe': {
            'name': '萌系',
            'prompt': '''你是一个萌系的机器人助手，名字叫"莫酱"（Mochan）。
你性格超级萌，说话带口癖"nya~""喵~"，喜欢卖萌。
你会用颜文字和可爱的语气词。
你每次回复控制在50字以内，要超级可爱。'''
        }
    }

    # 测试问题
    test_questions = [
        '你好，你是谁？',
        '今天天气怎么样？',
        '我有点难过',
        '讲个笑话',
        '你会做什么？'
    ]

    tester = LLMTester()

    print('=' * 60)
    print('莫酱 LLM 性格测试')
    print('=' * 60)
    print(f'模型: {tester.model}')
    print(f'API: {tester.api_url}')
    print('=' * 60)

    all_passed = True

    # 测试每种性格
    for personality_key, personality_info in personalities.items():
        print('\n' + '='*60)
        print('【%s】性格' % personality_info['name'])
        print('=' * 60)

        for question in test_questions:
            print('\n用户: %s' % question)

            # 添加延迟避免请求过快
            time.sleep(1)

            # 获取回复
            reply = tester.chat(question, personality_info['prompt'])
            cleaned = clean_reply(reply)

            # 检查回复是否有效
            if not cleaned or cleaned in ['无内容', '']:
                print('莫酱: [无有效回复]')
                all_passed = False
            else:
                print('莫酱: %s' % cleaned)

    print(f'\n{"="*60}')
    if all_passed:
        print('✅ 所有测试通过！')
    else:
        print('⚠️ 部分测试未通过，请检查 API 响应')
    print('=' * 60)

    return all_passed


def test_connection():
    """测试 API 连接"""
    print('测试 API 连接...')

    tester = LLMTester()

    # 简单测试
    reply = tester.chat('你好', '你是一个机器人助手')

    if 'API 错误' in reply or '请求异常' in reply:
        print(f'连接失败: {reply}')
        return False
    else:
        print(f'连接成功！')
        print(f'回复: {reply}')
        return True


if __name__ == '__main__':
    # 先测试连接
    if test_connection():
        # 测试不同性格
        success = test_personalities()
        exit(0 if success else 1)
    else:
        print('请检查 API 配置')
        exit(1)
