# -*- coding: utf-8 -*-
"""
对话后端：负责“理解用户意图”这一环。

- OpenAIBackend：调用大模型（gpt-4o-mini 等），支持 Function Calling，
  模型自主决定调用哪个工具，工具结果回填后继续对话。
- OfflineBackend：不联网的后备方案，用关键词 + 正则做意图识别，
  保证没有 API Key 也能完整演示“能说会做”。
"""
from __future__ import annotations

import json
import random
import re

from tools_core import TOOL_SPECS

SYSTEM_PROMPT = '''你是「小智」，一个中文 AI 生活助理，能说会做：
1. 能与用户自然对话，语气友好、简洁；
2. 能调用工具完成实际任务：查天气、未来预报、出行计划、待办管理、计算、时间、笔记；
3. 需要执行操作时调用对应工具，拿到工具结果后用自然的中文总结给用户；
4. 与任务无关的闲聊就正常聊天，不要强行调用工具；
5. 回答尽量控制在 150 字以内。'''


class OpenAIBackend:
    """基于 OpenAI Chat Completions + Function Calling 的智能体大脑。"""

    def __init__(self, api_key=None, base_url=None, model='gpt-4o-mini'):
        from openai import AsyncOpenAI
        self.model = model
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        self.messages = [{'role': 'system', 'content': SYSTEM_PROMPT}]

    async def think(self, user_input, tools, execute):
        """一轮对话：让模型决定说话还是调用工具，直到给出最终回复。"""
        self.messages.append({'role': 'user', 'content': user_input})
        for _ in range(6):
            response = await self.client.chat.completions.create(
                model=self.model, messages=self.messages, tools=tools, tool_choice='auto')
            message = response.choices[0].message
            self.messages.append(self._dump_message(message))
            if not message.tool_calls:
                return message.content or '（模型没有返回内容）'
            for call in message.tool_calls:
                name = call.function.name
                try:
                    arguments = json.loads(call.function.arguments or '{}')
                except json.JSONDecodeError:
                    arguments = {}
                result = await execute(name, arguments)
                self.messages.append({
                    'role': 'tool', 'tool_call_id': call.id, 'content': str(result)})
        return '抱歉，这个任务有点复杂，我暂时完成不了，请简化后再试。'

    @staticmethod
    def _dump_message(message):
        msg = {'role': 'assistant', 'content': message.content}
        if message.tool_calls:
            msg['tool_calls'] = [{
                'id': call.id, 'type': 'function',
                'function': {'name': call.function.name, 'arguments': call.function.arguments},
            } for call in message.tool_calls]
        return msg

    def clear(self):
        self.messages = [{'role': 'system', 'content': SYSTEM_PROMPT}]


# ---------- 离线意图识别 ----------

_STOP_WORDS = ['一下', '帮我做', '帮我', '请', '请问', '我想', '想知道', '查', '查查', '查询',
               '看看', '今天', '明天', '后天', '现在', '目前', '怎么样', '如何',
               '不错', '还行', '市', '省', '未来', '接下来', '做', '一个', '安排',
               '定制', '规划', '我', '你']


def _clean_city(raw):
    city = re.sub(r'[0-9一二两三四五六七八九十]+ *(?:天|日)', '', raw)
    for word in _STOP_WORDS:
        city = city.replace(word, '')
    city = city.strip('的，,。 ')
    return city or None


class OfflineBackend:
    """离线后备后端：不调用大模型，基于关键词与正则完成意图识别与参数抽取。"""

    def decide(self, text):
        """返回 (工具定义, 参数) 或 (None, None)。"""
        for spec in TOOL_SPECS:
            hit = any(keyword in text for keyword in spec.get('keywords', []))
            if not hit and spec.get('regex'):
                hit = bool(re.search(spec['regex'], text))
            if hit:
                args = self.extract_args(spec['name'], text)
                return spec, args
        return None, None

    def extract_args(self, name, text):
        if name in ('get_weather', 'get_forecast'):
            return self._weather_args(text)
        if name == 'todo_add':
            return self._todo_add_args(text)
        if name == 'todo_done':
            return self._todo_done_args(text)
        if name == 'calculate':
            return self._calculate_args(text)
        if name == 'save_note':
            return self._save_note_args(text)
        if name == 'read_note':
            return self._read_note_args(text)
        if name == 'get_travel_advice':
            return self._travel_args(text)
        return {}

    # --- 天气 / 预报 ---

    def _weather_args(self, text):
        city = self._find_city(text)
        if not city:
            return None
        args = {'city': city}
        if '预报' in text or '未来' in text:
            args['days'] = self._parse_days(text)
        return args

    def _parse_days(self, text):
        match = re.search(r'([0-9一二两三四五六七八九十]+) *(?:天|日)', text)
        if not match:
            return 1
        raw = match.group(1)
        if raw.isdigit():
            return int(raw)
        return {'一': 1, '两': 2, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6,
                '七': 7, '八': 8, '九': 9, '十': 10}.get(raw, 1)

    def _find_city(self, text):
        patterns = [
            r'(?:查|查一下|查查|查询|看看|帮我查|我想知道|请问|想知道)?'
            r'(?P<city>[一-龥A-Za-z]{2,12}?)'
            r'(?:的|今天|明天|后天)?'
            r'(?:天气|气温|温度|冷不冷|热不热|下雨|下雪|预报)',
            r'(?:天气|预报)(?:怎么样|如何)?[，,。 ]*(?P<city>[一-龥A-Za-z]{2,12})',
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                city = _clean_city(match.group('city'))
                if city:
                    return city
        return None

    # --- 待办 ---

    def _todo_add_args(self, text):
        patterns = [
            r'(?:添加|加入|新建|加一个|记下|写下|安排)(?:一个|一条)?待办[：:，,]?(?P<content>.{1,40}?)[。！!]?$',
            r'提醒我(?P<content>.{1,40})',
            r'(?:todo|待办)[：:]\s*(?P<content>.{1,40})',
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                content = match.group('content').strip('。！! ，,')
                if content:
                    return {'title': content}
        return None

    def _todo_done_args(self, text):
        match = re.search(r'(?:完成|做完|搞定|标记|划掉)(?:待办|任务)? *#? *([0-9]+)', text)
        if match:
            return {'task_id': int(match.group(1))}
        return None

    # --- 计算 ---

    def _calculate_args(self, text):
        patterns = [
            r'(?:计算|算一下|帮我算|等于多少|结果是多少)[：:]? *(?P<expr>[-+*/%(). 0-9]+)',
            r'(?P<expr>[-+*/%(). 0-9]{2,}) *(?:等于多少|是多少|等于|=)',
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return {'expression': match.group('expr').strip()}
        return None

    # --- 笔记 ---

    def _save_note_args(self, text):
        match = re.search(r'(?:记笔记|保存笔记|写一篇?笔记|存个笔记)[：:]?(?P<content>.{1,80})', text)
        if not match:
            return None
        content = match.group('content').strip()
        if '：' in content:
            title, body = content.split('：', 1)
        elif ':' in content:
            title, body = content.split(':', 1)
        else:
            space_index = content.find(' ')
            if space_index > 0:
                title, body = content[:space_index], content[space_index + 1:]
            else:
                title, body = content[:12], content
        return {'title': title.strip() or '未命名笔记', 'content': body.strip()}

    def _read_note_args(self, text):
        match = re.search(r'(?:读|查看|打开)(?:一下)?笔记[：:《]?(?P<title>[一-龥A-Za-z0-9]{1,20})', text)
        if match:
            return {'title': match.group('title').strip()}
        return None

    # --- 出行 ---

    def _travel_args(self, text):
        days = self._parse_days(text)
        match = (
            re.search(r'(?:去|到)(?P<city>[一-龥A-Za-z]{2,12}?)(?:玩|旅游|旅行|出差|逛逛)', text)
            or re.search(
                r'(?P<city>[一-龥A-Za-z0-9 ]{2,14}?)'
                r'(?:的)?(?=(?:出行计划|出行建议|旅行攻略|行程安排|旅行|旅游|行程|攻略|日游|游))', text)
        )
        if not match:
            return None
        city = _clean_city(match.group('city'))
        if not city:
            return None
        return {'city': city, 'days': days}

    # --- 闲聊兜底 ---

    def fallback(self, text):
        low = text.strip().lower()
        if any(word in low for word in ('你好', '您好', '嗨', 'hello', 'hi', '早上好', '下午好', '晚上好')):
            return ('你好呀，我是小智，你的 AI 生活助理～ 我会查天气、做行程、管待办、'
                    '算算术、记笔记，试试对我说“查一下杭州的天气”吧！')
        if any(word in low for word in ('谢谢', '感谢', '辛苦')):
            return '不客气，能帮到你就好～'
        if any(word in low for word in ('再见', '拜拜', 'bye')):
            return '再见啦，有需要随时叫我！'
        if any(word in low for word in ('你是谁', '介绍一下你自己', '你能做什么', '你会什么', '你的功能')):
            return ('我是“小智”，一个“能说会做”的智能体：既能和你自然对话，'
                    '也能调用工具完成实际任务。试试：“查一下上海的天气”“添加待办：写作业”“计算 99*99”。')
        return random.choice([
            '这个话题我不太擅长，但查天气、出行计划、待办、计算、笔记我都在行哦。',
            '我主要擅长生活助理类任务，比如“查一下北京的天气”“添加待办：买牛奶”。',
            '可以试试对我说：“帮我做杭州 3 天的出行计划”，或者“现在几点了”。',
        ])

    def clear(self):
        pass


def build_openai_tools():
    """把 TOOL_SPECS 转成 OpenAI Function Calling 需要的 tools 格式。"""
    return [{
        'type': 'function',
        'function': {
            'name': spec['name'],
            'description': spec['description'],
            'parameters': spec['parameters'],
        },
    } for spec in TOOL_SPECS]