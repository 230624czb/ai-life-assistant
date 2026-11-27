# -*- coding: utf-8 -*-
"""
智能体核心：把“大脑”（对话后端）和“手脚”（工具层 / MCP 桥）串起来。

工作流程：
用户输入 → 后端理解意图（大模型 Function Calling 或离线关键词识别）
        → 调用工具（进程内直调 或 经 MCP 服务器）
        → 把工具结果整理成自然语言回复。
"""
from __future__ import annotations

import asyncio

from llm_backend import OfflineBackend, OpenAIBackend, build_openai_tools
from tools_core import TOOL_REGISTRY


class LifeAssistantAgent:
    def __init__(self, backend=None, bridge=None):
        self.backend = backend or OfflineBackend()
        self.bridge = bridge  # 为 None 时直接调用进程内工具

    async def achat(self, text):
        if isinstance(self.backend, OpenAIBackend):
            return await self.backend.think(text, build_openai_tools(), self._execute)
        spec, args = self.backend.decide(text)
        if spec is None:
            return self.backend.fallback(text)
        if args is None:
            return spec.get('hint', '我理解你想做这件事，但还缺少一点信息，请换个说法试试。')
        result = await self._execute(spec['name'], args)
        prefix = spec.get('reply_prefix', '')
        if prefix:
            return '{0}\n{1}'.format(prefix, result)
        return result

    async def _execute(self, name, args):
        if self.bridge is not None:
            return await self.bridge.call_tool(name, args)
        spec = TOOL_REGISTRY.get(name)
        if spec is None:
            return '工具 {0} 不存在。'.format(name)
        try:
            return str(spec['func'](**args))
        except TypeError:
            return '工具参数有误，请换个说法再试一次。'

    def chat(self, text):
        """同步封装，方便简单场景直接调用。"""
        return asyncio.run(self.achat(text))

    def clear(self):
        self.backend.clear()