# -*- coding: utf-8 -*-
"""
MCP 工具服务器：把工具层的 11 个能力以 Model Context Protocol 暴露出去。

基于官方 mcp SDK（2.x，MCPServer），通过 stdio 传输，
智能体（或任何 MCP 客户端）可以像调用本地函数一样调用这些工具。
"""
from mcp.server.mcpserver import MCPServer

import tools_core

app = MCPServer(
    name='life-assistant',
    title='小智生活助理工具服务',
    version='1.0.0',
    description='为「小智」智能体提供天气、预报、出行、待办、计算、时间、笔记等工具。',
)


@app.tool()
def get_weather(city: str) -> str:
    '''查询指定城市的实时天气。'''
    return tools_core.get_weather(city)


@app.tool()
def get_forecast(city: str, days: int = 3) -> str:
    '''查询指定城市未来几天的天气预报。'''
    return tools_core.get_forecast(city, days)


@app.tool()
def todo_add(title: str, due: str = '') -> str:
    '''向待办清单添加一条任务。'''
    return tools_core.todo_add(title, due)


@app.tool()
def todo_list() -> str:
    '''查看当前待办清单。'''
    return tools_core.todo_list()


@app.tool()
def todo_done(task_id: int) -> str:
    '''把指定编号的待办标记为已完成。'''
    return tools_core.todo_done(task_id)


@app.tool()
def calculate(expression: str) -> str:
    '''安全地计算一个数学表达式。'''
    return tools_core.calculate(expression)


@app.tool()
def get_current_time() -> str:
    '''获取当前日期和时间。'''
    return tools_core.get_current_time()


@app.tool()
def save_note(title: str, content: str) -> str:
    '''保存一篇 Markdown 笔记。'''
    return tools_core.save_note(title, content)


@app.tool()
def list_notes() -> str:
    '''列出所有已保存的笔记。'''
    return tools_core.list_notes()


@app.tool()
def read_note(title: str) -> str:
    '''按标题读取笔记内容。'''
    return tools_core.read_note(title)


@app.tool()
def get_travel_advice(city: str, days: int = 1) -> str:
    '''根据天气预报生成指定城市的出行建议。'''
    return tools_core.get_travel_advice(city, days)


if __name__ == '__main__':
    app.run('stdio')