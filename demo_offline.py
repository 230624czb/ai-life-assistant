# -*- coding: utf-8 -*-
"""离线演示脚本：不依赖大模型 API Key，一键演示“能说会做”。"""
import sys

try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

from agent_core import LifeAssistantAgent
from llm_backend import OfflineBackend

DEMO_INPUTS = [
    '你好呀，介绍一下你自己吧',
    '查一下杭州的天气',
    '帮我加一个待办：完成《AI 智能体》课程作业',
    '再添加一条待办：周六和同学去爬山，记得带水',
    '看看我的待办清单',
    '完成待办 1',
    '计算 356 * 24 + 1000',
    '现在几点了',
    '帮我做一个杭州 3 天的出行计划',
    '记笔记：学习心得 今天学会了用 MCP 给智能体加工具，收获很大',
    '读笔记：学习心得',
    '谢谢，再见',
]


def main():
    agent = LifeAssistantAgent(backend=OfflineBackend())
    print('=' * 60)
    print('小智 · AI 生活助理 —— 离线演示（无需 API Key）')
    print('=' * 60)
    for text in DEMO_INPUTS:
        print('你 > {0}'.format(text))
        print('小智 > {0}'.format(agent.chat(text)))
        print()


if __name__ == '__main__':
    main()