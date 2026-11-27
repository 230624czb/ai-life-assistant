# -*- coding: utf-8 -*-
"""小智：能说会做的 AI 生活助理（命令行入口）。"""
import argparse
import asyncio
import os
import sys

from agent_core import LifeAssistantAgent
from llm_backend import OfflineBackend, OpenAIBackend
from mcp_bridge import MCPToolBridge
from tools_core import TOOL_SPECS

try:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
except Exception:
    pass

BANNER = '''==============================================
  小智 · AI 生活助理（能说会做）
  查天气 / 出行计划 / 待办管理 / 计算 / 笔记
  输入 /help 查看命令，/exit 退出
=============================================='''


def build_parser():
    parser = argparse.ArgumentParser(description='小智 · AI 生活助理')
    parser.add_argument('--backend', choices=['openai', 'offline'], default=None,
                        help='对话后端：openai（需要 OPENAI_API_KEY）或 offline（无需 Key）')
    parser.add_argument('--model', default='gpt-4o-mini', help='OpenAI 模型名（默认 gpt-4o-mini）')
    parser.add_argument('--mcp', action='store_true', help='工具调用走 MCP 服务器（stdio 子进程）')
    return parser


async def repl(agent, tool_names):
    while True:
        try:
            line = await asyncio.to_thread(input, '你 > ')
        except (EOFError, KeyboardInterrupt):
            print()
            break
        text = line.strip()
        if not text:
            continue
        if text in ('/exit', '退出'):
            print('小智 > 再见啦，有需要随时叫我！')
            break
        if text == '/help':
            print('小智 > 可用命令：/help 帮助；/tools 工具列表；/clear 清空对话；/exit 退出。')
            continue
        if text == '/tools':
            print('小智 > 我能调用的工具：' + '、'.join(tool_names))
            continue
        if text == '/clear':
            agent.clear()
            print('小智 > 对话已清空。')
            continue
        reply = await agent.achat(text)
        print('小智 > ' + reply)


async def amain():
    args = build_parser().parse_args()
    backend_name = args.backend or ('openai' if os.environ.get('OPENAI_API_KEY') else 'offline')
    if backend_name == 'openai':
        backend = OpenAIBackend(model=args.model)
        print('[模式] OpenAI 后端，模型：{0}'.format(args.model))
    else:
        backend = OfflineBackend()
        print('[模式] 离线后端（未配置 OPENAI_API_KEY，使用关键词意图识别）')
    agent = LifeAssistantAgent(backend=backend)
    if args.mcp:
        async with MCPToolBridge() as bridge:
            agent.bridge = bridge
            tool_names = await bridge.list_tools()
            print('[模式] 工具调用走 MCP 服务器，共 {0} 个工具'.format(len(tool_names)))
            print(BANNER)
            await repl(agent, tool_names)
    else:
        tool_names = [spec['name'] for spec in TOOL_SPECS]
        print('[模式] 工具进程内直接调用')
        print(BANNER)
        await repl(agent, tool_names)


if __name__ == '__main__':
    try:
        asyncio.run(amain())
    except KeyboardInterrupt:
        sys.exit(0)