# 小智 · AI 生活助理（能说会做）

一个具备**语言交互（会说）**和**行动执行（会做）**能力的 AI 智能体课程作业项目。

- 会说：支持自然语言对话，理解任务意图；
- 会做：能调用工具完成实际操作 —— 查天气、生成出行计划、管理待办、计算、记笔记；
- 支持 **MCP（Model Context Protocol）**：工具通过 MCP 服务器暴露，智能体与工具解耦；
- 无 API Key 也能跑：内置离线意图识别后备模式，开箱即用演示。

## 功能一览

| 工具 | 说明 | 示例 |
| --- | --- | --- |
| get_weather | 查询城市实时天气（数据源 wttr.in，免 Key） | “查一下杭州的天气” |
| get_forecast | 未来几天天气预报 | “杭州未来三天预报” |
| get_travel_advice | 根据天气生成出行计划 | “帮我做杭州 3 天的出行计划” |
| todo_add / todo_list / todo_done | 待办清单管理（本地 JSON 持久化） | “添加待办：写作业” |
| calculate | 安全的数学表达式计算 | “计算 356 * 24 + 1000” |
| get_current_time | 当前日期时间 | “现在几点了” |
| save_note / list_notes / read_note | Markdown 笔记管理 | “记笔记：学习心得 …” |

## 总体架构

```
你 > 自然语言输入
        │
        ▼
┌─────────────────┐   意图理解（OpenAI Function Calling / 离线关键词识别）
│  对话后端 Backend │
└────────┬────────┘
         │ 决定调用哪个工具 + 参数
         ▼
┌─────────────────┐   工具执行（两种方式，可切换）
│  工具调用层      │
│  ① 进程内直调    │
│  ② 经 MCP 桥接   │── stdio ──▶ MCP 工具服务器（mcp_server.py）
└────────┬────────┘
         ▼
   工具层 tools_core.py（纯函数实现，与框架解耦）
         │
         ▼
   整理成自然语言回复
         │
         ▼
小智 > 回复
```

## 快速开始

环境要求：Python 3.10+（开发环境为 3.12）。

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2a. 离线模式：无需任何 API Key，直接体验“能说会做”
python main.py --backend offline

# 2b. OpenAI 模式：先配置 API Key（Windows PowerShell）
$env:OPENAI_API_KEY = "sk-你的密钥"
python main.py --backend openai --model gpt-4o-mini

# 2c. MCP 模式：工具调用走 MCP 服务器（stdio 子进程）
python main.py --backend offline --mcp
```

也可以一键运行离线演示脚本：

```bash
python demo_offline.py
```

聊天中输入 `/help` 查看命令，`/tools` 查看工具列表，`/exit` 退出。

## 使用示例

```
你 > 查一下杭州的天气
小智 > 已为你查到天气：
杭州 当前天气：Sunny，气温 20℃（体感 19℃），湿度 42%，风速 5 km/h。

你 > 帮我加一个待办：完成《AI 智能体》课程作业
小智 > 好的，记下这条待办：
已添加待办 #1：完成《AI 智能体》课程作业

你 > 完成待办 1
小智 > 收到：
已标记完成：#1 完成《AI 智能体》课程作业，太棒了！

你 > 计算 356 * 24 + 1000
小智 > 计算结果：
356 * 24 + 1000 = 9544

你 > 帮我做一个杭州 3 天的出行计划
小智 > 小智为你生成：
为你定制了「杭州 3 日游」出行计划：
第 1 天（2026-11-27）：9℃ ~ 20℃，上午游览城市地标，下午品尝当地美食；
...
穿着建议：温度舒适，长袖加薄外套即可。
```

## 项目结构

```
ai-life-assistant/
├── main.py           # 命令行入口（--backend / --model / --mcp）
├── agent_core.py     # 智能体核心：意图 → 工具调用 → 自然语言回复
├── llm_backend.py    # 对话后端：OpenAI Function Calling + 离线意图识别
├── tools_core.py     # 工具层：11 个工具的纯实现 + 统一注册表
├── mcp_server.py     # MCP 工具服务器（官方 mcp SDK，stdio）
├── mcp_bridge.py     # MCP 客户端桥：把工具调用代理给 MCP 服务器
├── demo_offline.py   # 离线一键演示脚本
├── requirements.txt  # 依赖：openai、mcp
└── data/             # 运行时数据（待办、笔记），已加入 .gitignore
```

## 技术要点

1. **Function Calling 智能体循环**：OpenAI 模式下，把工具定义以 JSON Schema 注入模型，
   模型自主决定“直接回答”还是“调用工具”，工具结果回填后继续对话，循环直到给出最终回复。
2. **MCP 解耦**：工具实现（tools_core.py）与工具暴露（mcp_server.py）分离，
   智能体通过 stdio 客户端连接 MCP 服务器调用工具，任何 MCP 客户端（如 Claude Desktop、
   Codex）也能复用这套工具。
3. **离线兜底**：没有 API Key 时用关键词 + 正则完成意图识别与参数抽取，
   让课程演示不依赖外部服务。
4. **安全计算**：计算器基于 `ast` 白名单节点递归求值，不会执行任意代码。

## 已知限制

- 离线模式是简化的意图识别，复杂长句建议使用 OpenAI 模式；
- 天气数据来自 wttr.in，偶有波动，属正常现象；
- MCP 集成使用 mcp SDK 2.x 的 MCPServer API。

## 第二次团队作业：设计文档与原型

- 高保真可点击原型（前台 + 后台共 11 屏）：https://230624czb.github.io/ai-life-assistant/prototype/
- 《智行小组_系统设计说明书》：docs/design/智行小组_系统设计说明书.pdf
- 《智行小组_数据库设计说明书》：docs/design/智行小组_数据库设计说明书.pdf
- 全部设计图（用例图 / 活动图 / 类图 / 时序图 / 协作图 / ER 图 / 部署图）：docs/design/diagrams/

## 后续扩展

- 接入向量数据库做长期记忆与 RAG；
- 增加更多工具：发邮件、翻译、网页搜索、本地文件管理；
- 用 Streamlit / Gradio 做 Web 界面。