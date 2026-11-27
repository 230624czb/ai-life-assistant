# -*- coding: utf-8 -*-
"""
工具层：智能体“会做”的能力都实现在这里。

设计说明：
1. 每个工具都是独立的普通函数，不依赖任何智能体框架，可单独测试；
2. 所有工具通过 TOOL_SPECS 统一注册（名称、用途、参数 Schema、离线触发词）；
3. 同一套工具既能被智能体直接调用，也能被 MCP 服务器包装后对外提供，
   实现“工具定义”与“工具使用”的解耦。
"""
from __future__ import annotations

import ast
import json
import operator
import re
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / 'data'
TODO_FILE = DATA_DIR / 'todos.json'
NOTES_DIR = DATA_DIR / 'notes'

WEEKDAYS = ['星期一', '星期二', '星期三', '星期四', '星期五', '星期六', '星期日']


# ---------- 通用小工具 ----------

def _read_json(path, default):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding='utf-8'))
        except (json.JSONDecodeError, OSError):
            return default
    return default


def _write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def _fetch_wttr(city):
    """请求 wttr.in 天气接口，返回解析后的 JSON 数据。"""
    url = 'https://wttr.in/{0}?format=j1&lang=zh'.format(urllib.parse.quote(city.strip()))
    with urllib.request.urlopen(url, timeout=15) as resp:
        return json.loads(resp.read().decode('utf-8'))


# ---------- 天气 ----------

def get_weather(city: str) -> str:
    """查询指定城市的实时天气。"""
    try:
        data = _fetch_wttr(city)
    except Exception as exc:
        return '天气服务暂时不可用（{0}），请稍后再试。'.format(exc.__class__.__name__)
    current = data['current_condition'][0]
    desc = current.get('lang_zh', [{}])[0].get('value', '未知')
    return (
        '{city} 当前天气：{desc}，气温 {temp}℃（体感 {feels}℃），'
        '湿度 {humidity}%，风速 {wind} km/h。'.format(
            city=city.strip(), desc=desc, temp=current.get('temp_C', '?'),
            feels=current.get('FeelsLikeC', '?'),
            humidity=current.get('humidity', '?'),
            wind=current.get('windspeedKmph', '?'))
    )


def get_forecast(city: str, days: int = 3) -> str:
    """查询指定城市未来几天的天气预报。"""
    days = max(1, min(int(days), 3))
    try:
        data = _fetch_wttr(city)
    except Exception as exc:
        return '天气预报服务暂时不可用（{0}），请稍后再试。'.format(exc.__class__.__name__)
    lines = ['{0} 未来 {1} 天天气预报：'.format(city.strip(), days)]
    for item in data['weather'][:days]:
        lines.append(
            '{date}：{min_t}℃ ~ {max_t}℃，平均 {avg}℃，日照 {sun} 小时，紫外线指数 {uv}'.format(
                date=item.get('date', ''), min_t=item.get('mintempC', '?'),
                max_t=item.get('maxtempC', '?'), avg=item.get('avgtempC', '?'),
                sun=item.get('sunHour', '?'), uv=item.get('uvIndex', '?')))
    return '\n'.join(lines)


# ---------- 待办清单 ----------

def todo_add(title: str, due: str = '') -> str:
    """向待办清单添加一条任务。"""
    data = _read_json(TODO_FILE, {'next_id': 1, 'items': []})
    item = {
        'id': data['next_id'],
        'title': title.strip(),
        'due': due.strip(),
        'done': False,
        'created': datetime.now().strftime('%Y-%m-%d %H:%M'),
    }
    data['items'].append(item)
    data['next_id'] += 1
    _write_json(TODO_FILE, data)
    return '已添加待办 #{id}：{title}'.format(id=item['id'], title=item['title'])


def todo_list() -> str:
    """查看当前待办清单。"""
    data = _read_json(TODO_FILE, {'next_id': 1, 'items': []})
    if not data['items']:
        return '待办清单是空的，享受清闲时光吧～'
    lines = []
    for item in data['items']:
        mark = '√' if item['done'] else '○'
        due = '（截止 {0}）'.format(item['due']) if item['due'] else ''
        lines.append('{mark} #{id} {title}{due}'.format(
            mark=mark, id=item['id'], title=item['title'], due=due))
    return '当前待办清单：\n' + '\n'.join(lines)


def todo_done(task_id: int) -> str:
    """把指定编号的待办标记为已完成。"""
    data = _read_json(TODO_FILE, {'next_id': 1, 'items': []})
    for item in data['items']:
        if item['id'] == int(task_id):
            if item['done']:
                return '待办 #{0} 已经是完成状态啦。'.format(task_id)
            item['done'] = True
            _write_json(TODO_FILE, data)
            return '已标记完成：#{0} {1}，太棒了！'.format(item['id'], item['title'])
    return '没有找到编号为 {0} 的待办，可以输入“待办清单”看看有哪些任务。'.format(task_id)


# ---------- 计算器（安全的表达式求值） ----------

_BIN_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
}
_UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def _eval_node(node):
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        return _BIN_OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError('unsupported expression')


def calculate(expression: str) -> str:
    """安全地计算一个数学表达式。"""
    text = expression.strip()
    try:
        value = _eval_node(ast.parse(text, mode='eval'))
    except ZeroDivisionError:
        return '除数不能为 0 哦。'
    except (SyntaxError, ValueError, TypeError):
        return '这个算式我看不太懂，试试类似“计算 12.5 * 8 + 3”的写法。'
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return '{expr} = {value}'.format(expr=text, value=value)


# ---------- 时间 ----------

def get_current_time() -> str:
    """获取当前日期和时间。"""
    now = datetime.now()
    return '现在是 {0}，{1}。'.format(now.strftime('%Y年%m月%d日 %H:%M:%S'), WEEKDAYS[now.weekday()])


# ---------- 笔记 ----------

def _note_path(title):
    safe = re.sub(r'[<>:"/|?*]', '_', title.strip()) or '未命名笔记'
    return NOTES_DIR / (safe + '.md')


def save_note(title: str, content: str) -> str:
    """保存一篇 Markdown 笔记。"""
    path = _note_path(title)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('# {0}\n\n{1}\n'.format(title.strip(), content.strip()), encoding='utf-8')
    return '笔记《{0}》已保存到 data/notes/{1}'.format(title.strip(), path.name)


def list_notes() -> str:
    """列出所有已保存的笔记。"""
    NOTES_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(NOTES_DIR.glob('*.md'))
    if not files:
        return '还没有保存过笔记。'
    return '已有笔记：' + '、'.join(item.stem for item in files)


def read_note(title: str) -> str:
    """按标题读取笔记内容。"""
    path = _note_path(title)
    if not path.exists():
        return '没有找到笔记《{0}》，可以输入“笔记列表”看看。'.format(title.strip())
    return path.read_text(encoding='utf-8').strip()


# ---------- 出行建议 ----------

def get_travel_advice(city: str, days: int = 1) -> str:
    """根据天气预报生成指定城市的出行建议。"""
    days = max(1, min(int(days), 3))
    try:
        data = _fetch_wttr(city)
    except Exception as exc:
        return '暂时获取不到 {0} 的天气信息（{1}），出行计划生成失败，请稍后再试。'.format(
            city.strip(), exc.__class__.__name__)
    days_data = data['weather'][:days]
    lines = ['为你定制了「{0} {1} 日游」出行计划：'.format(city.strip(), days), '']
    total = 0.0
    for index, day in enumerate(days_data, start=1):
        total += float(day.get('avgtempC', 15))
        lines.append('第 {0} 天（{1}）：{2}℃ ~ {3}℃，上午游览城市地标，下午品尝当地美食；'.format(
            index, day.get('date', ''), day.get('mintempC', '?'), day.get('maxtempC', '?')))
    lines.append('')
    avg = total / len(days_data)
    if avg < 10:
        lines.append('穿着建议：气温偏低，建议穿厚外套并注意保暖。')
    elif avg < 22:
        lines.append('穿着建议：温度舒适，长袖加薄外套即可。')
    else:
        lines.append('穿着建议：天气偏热，建议短袖出行并做好防晒。')
    lines.append('小提示：出发前随时问我“查一下 {0} 的天气”，可以获取实时天气。'.format(city.strip()))
    return '\n'.join(lines)


# ---------- 工具注册表 ----------

TOOL_SPECS = [
    {'name': 'todo_done', 'func': todo_done,
     'description': '把指定编号的待办任务标记为已完成。',
     'parameters': {'type': 'object', 'properties': {
         'task_id': {'type': 'integer', 'description': '待办编号'}}, 'required': ['task_id']},
     'keywords': ['完成待办', '做完待办', '搞定待办', '标记完成', '划掉待办'],
     'reply_prefix': '收到：',
     'hint': '想完成哪条待办？比如“完成待办 1”。'},
    {'name': 'todo_list', 'func': todo_list,
     'description': '查看当前全部待办任务。',
     'parameters': {'type': 'object', 'properties': {}},
     'keywords': ['待办清单', '待办列表', '有哪些待办', '看看待办', '我的待办'],
     'reply_prefix': ''},
    {'name': 'read_note', 'func': read_note,
     'description': '按标题读取一篇笔记的内容。',
     'parameters': {'type': 'object', 'properties': {
         'title': {'type': 'string', 'description': '笔记标题'}}, 'required': ['title']},
     'keywords': ['读笔记', '查看笔记', '打开笔记'],
     'reply_prefix': '',
     'hint': '想读哪篇笔记？可以先输入“笔记列表”。'},
    {'name': 'list_notes', 'func': list_notes,
     'description': '列出所有已保存的笔记。',
     'parameters': {'type': 'object', 'properties': {}},
     'keywords': ['笔记列表', '有哪些笔记', '我的笔记'],
     'reply_prefix': ''},
    {'name': 'save_note', 'func': save_note,
     'description': '保存一篇 Markdown 笔记。',
     'parameters': {'type': 'object', 'properties': {
         'title': {'type': 'string', 'description': '笔记标题'},
         'content': {'type': 'string', 'description': '笔记正文'}}, 'required': ['title', 'content']},
     'keywords': ['记笔记', '保存笔记', '写笔记', '存个笔记', '写一篇笔记'],
     'reply_prefix': '已保存：',
     'hint': '想记什么笔记？比如“记笔记：学习心得 今天学会了 MCP”。'},
    {'name': 'get_current_time', 'func': get_current_time,
     'description': '获取当前日期和时间。',
     'parameters': {'type': 'object', 'properties': {}},
     'keywords': ['几点', '现在时间', '日期', '星期几', '今天几号', '时间'],
     'reply_prefix': ''},
    {'name': 'get_weather', 'func': get_weather,
     'description': '查询指定城市的实时天气（天气现象、气温、体感温度、湿度、风速）。',
     'parameters': {'type': 'object', 'properties': {
         'city': {'type': 'string', 'description': '城市名，例如：北京、上海、杭州'}}, 'required': ['city']},
     'keywords': ['天气', '气温', '温度', '冷不冷', '热不热', '下雨', '下雪'],
     'reply_prefix': '已为你查到天气：',
     'hint': '想查哪个城市的天气？比如“查一下北京天气”。'},
    {'name': 'get_forecast', 'func': get_forecast,
     'description': '查询指定城市未来几天的天气预报。',
     'parameters': {'type': 'object', 'properties': {
         'city': {'type': 'string', 'description': '城市名，例如：北京、上海、杭州'},
         'days': {'type': 'integer', 'description': '预报天数，1-3'}}, 'required': ['city']},
     'keywords': ['预报', '未来三天', '未来几天', '未来一周'],
     'reply_prefix': '未来天气预报如下：',
     'hint': '想查哪个城市的预报？比如“杭州未来三天预报”。'},
    {'name': 'get_travel_advice', 'func': get_travel_advice,
     'description': '根据天气预报生成指定城市的出行建议和行程安排。',
     'parameters': {'type': 'object', 'properties': {
         'city': {'type': 'string', 'description': '目的地城市'},
         'days': {'type': 'integer', 'description': '游玩天数，1-3'}}, 'required': ['city']},
     'keywords': ['出行计划', '出行建议', '旅行', '旅游', '行程', '攻略', '日游'],
     'regex': r'去[一-龥A-Za-z]{2,10}(?:玩|旅游|旅行|出差|逛逛)',
     'reply_prefix': '小智为你生成：',
     'hint': '想去哪座城市、玩几天？比如“帮我做杭州 3 天的出行计划”。'},
    {'name': 'calculate', 'func': calculate,
     'description': '安全地计算一个数学表达式，支持加减乘除、括号和乘方。',
     'parameters': {'type': 'object', 'properties': {
         'expression': {'type': 'string', 'description': '数学表达式，例如 12.5 * 8 + 3'}},
         'required': ['expression']},
     'keywords': ['计算', '算一下', '帮我算', '等于多少', '是多少', '算式'],
     'reply_prefix': '计算结果：',
     'hint': '想算什么？比如“计算 3.5 * 8 + 2”。'},
    {'name': 'todo_add', 'func': todo_add,
     'description': '向待办清单添加一条任务。',
     'parameters': {'type': 'object', 'properties': {
         'title': {'type': 'string', 'description': '任务内容'},
         'due': {'type': 'string', 'description': '截止时间（可选）'}}, 'required': ['title']},
     'keywords': ['添加待办', '加入待办', '新建待办', '加一个待办', '提醒我', '待办'],
     'reply_prefix': '好的，记下这条待办：',
     'hint': '想添加什么待办？比如“添加待办：周三前交实验报告”。'},
]

TOOL_REGISTRY = {spec['name']: spec for spec in TOOL_SPECS}