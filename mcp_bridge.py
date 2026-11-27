# -*- coding: utf-8 -*-
"""
MCP 客户端桥：智能体通过它把工具调用代理给 MCP 服务器。

使用 mcp SDK 的 stdio 客户端，与本地的 mcp_server.py 子进程通信，
实现“智能体大脑”与“工具执行”的解耦。
"""
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class MCPToolBridge:
    def __init__(self, command='python', args=None):
        self.command = command
        self.args = list(args) if args else ['mcp_server.py']

    async def __aenter__(self):
        self._stdio = stdio_client(
            StdioServerParameters(command=self.command, args=self.args))
        self._read, self._write = await self._stdio.__aenter__()
        self._session = ClientSession(self._read, self._write)
        await self._session.__aenter__()
        await self._session.initialize()
        return self

    async def __aexit__(self, exc_type, exc, tb):
        await self._session.__aexit__(exc_type, exc, tb)
        await self._stdio.__aexit__(exc_type, exc, tb)

    async def list_tools(self):
        result = await self._session.list_tools()
        return [tool.name for tool in result.tools]

    async def call_tool(self, name, arguments):
        result = await self._session.call_tool(name, arguments)
        parts = []
        for item in result.content:
            if getattr(item, 'type', None) == 'text':
                parts.append(item.text)
        return '\n'.join(parts) if parts else str(result)