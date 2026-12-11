# project_classifier.py —— 大/小项目自动判断器（第一步：纯规则打分，不调大模型）

# ===================== 信号表 =====================

# 大项目信号：命中其中任意一个词，该"分类"就算命中，整体加 1 分（不是每个词加 1）
# 导入 openai 客户端：先 pip install openai
# 先安装：pip install openai
from openai import OpenAI
import json
import os
import re
import time
import threading
# ===================== 判断函数 =====================
# ---------- 模块拆解函数（接在判断器.py后面） ----------
def generate_module_plan(task_text, api_key=None):
    """调用 DeepSeek，为大项目生成模块规划（不写代码，只做拆解）。"""

    # 1. 设定系统提示词
    system_prompt = (
        "你是一个精通C语言的系统架构师。请根据用户的项目描述，将其拆解为多个独立的模块。\n"
        "要求：\n"
        "1. 不要编写任何代码。\n"
        "2. 明确列出每个模块的名称和核心职责。\n"
        "3. 说明各模块之间的数据交互关系。\n"
        "4. 严格返回一个JSON对象，格式如下：\n"
        '{\n'
        '  "project_name": "项目名称",\n'
        '  "overall_description": "项目整体描述",\n'
        '  "modules": [\n'
        '    {\n'
        '      "module_name": "模块名称",\n'
        '      "description": "该模块的核心职责",\n'
        '      "interfaces": "需要对外提供的函数或接口"\n'
        '    }\n'
        '  ]\n'
        '}'
    )

    # 3. 调用 DeepSeek 模型（经过费用兜底：输入上限 + 频控 + 输出封顶 + 用量统计）
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": task_text},
    ]
    in_tokens = _check_budget(messages)
    client = _get_client(api_key)
    resp = client.chat.completions.create(
        model=MODEL_NAME,
        messages=messages,
        temperature=0.3,
        timeout=30,
        max_tokens=BUDGET["max_output_tokens"],
    )
    out_tokens = getattr(resp, "usage", None) and (resp.usage.completion_tokens or 0) or 0
    in_tokens = (getattr(resp, "usage", None) and resp.usage.prompt_tokens) or in_tokens
    _record_usage(in_tokens, out_tokens)

    # 4. 解析并返回JSON结果
    raw = resp.choices[0].message.content
    data = _extract_json(raw)
    return data
def classify_project(task_text):
    """判断任务是 large 还是 small。
    参数 task_text：用户输入的原始任务描述（字符串）。
    返回 dict：{"type": "large"/"small", "score": 总分, "reasons": 命中理由列表}
    """
    # strip() 去掉首尾多余空格/换行，防止空行被当成有内容；or "" 防止传进来是 None 时 strip 报错
    text = (task_text or "").strip()

    # 输入为空就直接判 small，避免后面在空串里做无意义匹配
    if not text:
        return {"type": "small", "score": 0, "reasons": ["输入为空，默认小项目"]}

    # score 累计总分（可正可负）；reasons 记录每个命中，方便在界面上给用户解释"为什么这么判"
    score = 0
    reasons = []

    # 遍历大项目信号表：.items() 一次拿到 (分类名 cat, 该分类的关键词列表 kws)
    for cat, kws in LARGE_SIGNALS.items():
        # 列表推导：筛出这段文本里命中的关键词。`k in text` 就是"关键词 k 是否出现在文本里"
        hit = [k for k in kws if k in text]
        if hit:                      # 这个分类只要有任意一个词命中
            score += 1               # 整个分类只加 1 分（防止同类词把分数堆虚高）
            # 记录理由：取命中的第一个词展示即可，hit[0] 就是列表第一个元素
            reasons.append(f"[大]{cat}（命中：{hit[0]}）")

    # 同理遍历小项目信号表，命中的分类整体减 1 分
    for cat, kws in SMALL_SIGNALS.items():
        hit = [k for k in kws if k in text]
        if hit:
            score -= 1
            reasons.append(f"[小]{cat}（命中：{hit[0]}）")

    # 三元表达式：score 达到阈值判 large，否则 small
    proj_type = "large" if score >= LARGE_THRESHOLD else "small"

    # 按约定好的契约返回，后面所有流程都靠 result["type"] 当分流开关
    return {"type": proj_type, "score": score, "reasons": reasons}


def classify_project_llm(task_text, api_key=None):
    """调用 DeepSeek 判断任务是 large 还是 small。"""

    # 1) 没有 Key 就直接报错，避免空请求（_get_client 内部也会兜底校验）
    key = api_key or os.getenv("DEEPSEEK_API_KEY", "")
    if not key:
        raise ValueError("未配置 DeepSeek API Key，请传入 api_key 或设置环境变量 DEEPSEEK_API_KEY")

    # 2) 系统提示词：告诉DeepSeek只做分类，并且只返回 JSON
    system_prompt = (
        "你是C语言课程项目的分类器。判断用户描述属于 small 还是 large。\n"
        "large 的特征：多模块/多文件、管理系统、增删改查、文件持久化、结构体数组管理多条记录、课程设计大作业。\n"
        "small 的特征：单一算法、单一功能小工具、单文件、几十到几百行。\n"
        '只输出一个JSON，不要解释，格式：{"type": "large或small", "reason": "一句话理由"}'
    )

    # 5) 调用 DeepSeek 模型（经过费用兜底：输入上限 + 频控 + 输出封顶 + 用量统计）
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": task_text},
    ]
    in_tokens = _check_budget(messages)
    client = _get_client(api_key)
    resp = client.chat.completions.create(
        model=MODEL_NAME,           # deepseek-flash
        messages=messages,
        temperature=0,              # 分类任务设 0，输出更稳定
        timeout=15,                 # 15 秒超时，防止界面卡死
        max_tokens=BUDGET["max_output_tokens"],
    )
    out_tokens = getattr(resp, "usage", None) and (resp.usage.completion_tokens or 0) or 0
    in_tokens = (getattr(resp, "usage", None) and resp.usage.prompt_tokens) or in_tokens
    _record_usage(in_tokens, out_tokens)

    # 6) 取出模型返回的文本
    raw = resp.choices[0].message.content

    # 7) 解析 JSON，得到分类结果（用 _extract_json 容错，兼容 ```json 围栏）
    data = _extract_json(raw)

    # 8) 返回和规则器一致的结构，方便后续统一处理
    return {
        "type": data.get("type", "small"),
        "score": None,
        "reasons": [f"[DeepSeek]{data.get('reason', '')}"],
    }
def classify_project_hybrid(task_text, api_key=None):
    """先跑规则，拿不准时才叫大模型复核。"""

    # 1) 先跑规则打分器（你第 9 轮已经写好的那个）
    result = classify_project(task_text)

    # 2) 规则很有把握时（分数远离阈值），直接采纳，不浪费一次 API 调用
    #    这里假设阈值是 2，分数 >=3 或 <=-1 视为"很确定"
    if result["score"] >= 3 or result["score"] <= -1:
        return result

    # 3) 规则拿不准（分数在 -0 ~ 2 之间）→ 看有没有 API key
    if not api_key:
        # 没 key 就退回规则结论，保证离线可用
        result["reasons"].append("[提示]分数处于边界，未配置API，采用规则结果")
        return result

    # 4) 有 key → 调大模型复核，以模型结论为准
    try:
        llm_result = classify_project_llm(task_text, api_key)
        llm_result["reasons"] += result["reasons"]   # 把规则命中也带上，方便你看
        return llm_result
    except Exception as e:
        # 5) 网络/解析任何异常，都不让程序崩，退回规则结论
        result["reasons"].append(f"[提示]模型调用失败({e})，采用规则结果")
        return result
def _extract_json(text):
    """从模型返回里安全抠出 JSON，兼容 ```json 包裹和前后废话。"""
    if not text:
        raise ValueError("模型返回为空")
    # 去掉 markdown 代码围栏
    text = re.sub(r"```(?:json)?", "", text).strip("` \n")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # 兜底：正则抓第一个 {...} 块（贪婪到最后一个 }）
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if not m:
            raise
        return json.loads(m.group(0))
LARGE_SIGNALS = {
    # 出现"多文件/模块化/联调"等词 → 说明工程结构复杂，倾向大项目
    "多文件/模块化":  ["多文件", "模块化", "分模块", "多个模块", ".h", "头文件", "集成", "联调"],
    # 出现"管理系统/课程设计/平台"等词 → 典型大作业特征
    "系统/管理/课程设计类": ["管理系统", "学生管理", "图书管理", "成绩管理", "信息管理系统",
                        "课程设计", "大作业", "系统", "平台"],
    # 出现"增删改查/录入/统计"等词 → 有数据维护逻辑，往往需要模块拆分
    "增删改查(CRUD)": ["增删改查", "添加记录", "删除记录", "修改记录", "查询", "录入", "统计"],
    # 出现"文件读写/持久化/csv"等词 → 需要数据持久化，复杂度上升
    "文件读写":       ["文件读取", "写入文件", "持久化", "保存到文件", "读取txt", "读取文件", "csv"],
    # 出现"结构体/链表/多条记录"等词 → 需要数据结构管理
    "数据结构管理":   ["结构体数组", "链表", "结构体", "多条记录", "大量数据", "记录数"],
    # 出现"2000行/大型/完整项目"等词 → 用户直接描述了规模
    "规模描述":       ["2000行", "几千行", "上千行", "大型", "完整项目"],
    "安全/检测/识别类": [
    "恶意代码", "病毒", "木马", "恶意软件", "恶意程序", "恶意样本",
    "检测器", "识别器", "扫描器", "分析器", "特征码", "哈希校验",
    "安全检测", "威胁检测", "恶意", "漏洞", "渗透", "防火墙",
    "入侵检测", "日志分析", "行为分析", "沙箱",
     ],
     "网络/通信类": [
    "聊天室", "服务器", "客户端", "套接字", "socket", "TCP", "UDP",
    "HTTP", "网络通信", "端口扫描", "Ping", "Web服务器", "多线程",
    "并发", "网络嗅探", "网络编程",
     ],
     "系统/工具类": [
    "Shell", "文本编辑器", "文件管理器", "压缩工具", "解压工具",
    "日志系统", "任务调度", "定时器", "内存池", "缓存",
    "JSON解析器", "配置文件解析器", "编译器", "解释器",
    "简单数据库", "键值存储", "进程管理",
    ],
    "游戏/交互类": [
    "贪吃蛇", "俄罗斯方块", "五子棋", "扫雷", "2048",
    "迷宫游戏", "井字棋", "成语大会", "猜成语",
    "菜单驱动", "主菜单", "子菜单", "交互界面",
     ],
    "综合/工程类": [
    "课程设计", "大作业", "综合项目", "实训项目", "期末项目",
    "多文件", "头文件", ".h", ".c", "makefile", "模块化",
    "分模块", "多个模块", "集成", "联调",
    ],
     }

# 小项目信号：命中其中任意一个词，该"分类"整体减 1 分（用来抵消误判，把简单题压回 small）
SMALL_SIGNALS = {
    # 单一算法词 → 大概率是一道练习题，不该判成大项目
    "单一算法":       ["排序", "冒泡", "查找", "二分", "递归", "阶乘", "斐波那契", "水仙花", "回文"],
    # 单一功能小工具词 → 同样偏小项目
    "单一功能小工具": ["计算器", "小游戏", "猜数字", "打印", "转换", "判断", "求和", "求最大"],
    # 明确表示"一个函数/单文件/写个" → 用户自己就说要小的
    "单文件描述":     ["一个函数", "单文件", "写个", "实现一个", "小例子"],
    "基础语法练习": [
    "求和", "求差", "求积", "求商", "最大值", "最小值",
    "平均值", "绝对值", "交换两个数", "三个数排序",
    "判断奇偶", "判断正负", "判断闰年", "分段函数",
    "温度转换", "单位转换", "人民币大写",
    ],
    "单一算法题": [
    "冒泡排序", "选择排序", "插入排序", "快速排序",
    "二分查找", "线性查找", "最大公约数", "最小公倍数",
    "素数判断", "水仙花数", "斐波那契", "阶乘", "猴子吃桃",
    "回文数", "回文字符串", "字符串反转",
    ],
    "简单输入输出": [
    "打印", "输出", "输入", "格式化输出", "九九乘法表",
    "打印三角形", "打印菱形", "打印图案", "hello world",
    "输出星号", "输出图形",
    ],
    "单功能小工具": [
    "计算器", "猜数字", "随机数生成", "密码生成器",
    "单位换算", "进制转换", "日期计算", "简单加密",
    "简单解密", "文件复制", "文件统计",
    ],
}

# 判断阈值：总分 >= 这个值就判定为大项目。先拍 2，后面用真实例子跑一圈再校准
LARGE_THRESHOLD = 2



# ===================== 自动化路线：调用DeepSeek自动填充模板 =====================
# 说明：以下函数只在"检测到 API Key"时由 main.py 调用，做两件事——
#   A) 判断项目大小（classify_project_llm 已存在，这里补一个统一返回 source 的封装）
#   B) 自动填充"能从需求推出来"的模板内容；报错/原代码类字段绝不代填。

# ===================== LLM 配置：DeepSeek =====================
# 统一模型网关：换模型/换厂商只需改这里，业务代码不用动。
# deepseek-flash = DeepSeek-V4.1-Flash，官方当前成本最低的模型（$0.15/$0.60 每 1M tokens）。
MODEL_NAME = "deepseek-flash"
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"


def _get_client(api_key):
    """统一创建 LLM 客户端（DeepSeek，OpenAI 兼容接口）。"""
    key = api_key or os.getenv("DEEPSEEK_API_KEY", "")
    if not key:
        raise ValueError("未配置 DeepSeek API Key")
    return OpenAI(api_key=key, base_url=DEEPSEEK_BASE_URL)


# ===================== 费用兜底：Token 上限 + 频控 + 用量统计 =====================
# 目标：即使被刷（恶意/程序异常），也不会产生不可控的费用。
# 三件套：
#   1) 单次调用 Token 上限：输入超限直接拒绝，不发起请求；输出超限由 max_tokens 硬性封顶。
#   2) 请求频控：滑动窗口内限流，超出则抛异常（上层已有兜底，程序不会崩）。
#   3) 用量统计 + 告警：累计用量与费用，超阈值告警；会话用量可被界面读取展示。

# —— 预算配置（可按需调整，单位：tokens / 人民币）——
BUDGET = {
    # 单次调用
    "max_input_tokens": 4000,      # 单次输入 token 上限（超出直接拒绝，估算值）
    "max_output_tokens": 2048,     # 单次输出 token 上限（传给 max_tokens 硬性封顶）

    # 频控（滑动窗口）
    "window_seconds": 60,          # 滑动窗口时长（秒）
    "max_calls_per_window": 10,    # 窗口内最多调用次数

    # 累计用量告警（整个进程生命周期）
    "daily_budget_cny": 5.0,       # 单日费用告警线（人民币），超过则告警
}

# DeepSeek deepseek-flash 单价（元 / 1M tokens），用于粗略费用估算
_PRICE_INPUT_PER_1M = 1.08   # $0.15 ≈ 1.08 元（按 7.2 汇率粗估，仅用于告警展示）
_PRICE_OUTPUT_PER_1M = 4.32  # $0.60 ≈ 4.32 元

# 进程级用量统计 + 频控状态（受锁保护，线程安全）
_usage_lock = threading.Lock()
_usage = {
    "calls": 0,                 # 总调用次数
    "input_tokens": 0,          # 累计输入 token
    "output_tokens": 0,         # 累计输出 token
    "est_cost_cny": 0.0,        # 估算费用（元）
    "call_times": [],           # 频控滑动窗口内的时间戳列表
    "daily_reset": "",          # 上次日期（用于跨天重置每日告警）
    "daily_warned": False,      # 是否已触发当日告警
}


def _estimate_tokens(text):
    """粗略估算文本 token 数：中文按 1 字≈1 token，英文按 1 词≈1.3 token。
    只用于「超限拒绝」与「费用估算」，不必精确到 DeepSeek 的真实分词。"""
    if not text:
        return 0
    s = str(text)
    cjk = sum(1 for ch in s if '\u4e00' <= ch <= '\u9fff')
    other = len(s) - cjk
    return int(cjk + other * 0.4)


class _BudgetExceeded(Exception):
    """费用兜底触发的异常（输入超限 / 频控）。"""
    pass


def _check_budget(messages):
    """在真正发起请求前，做「输入 token 上限 + 频控」检查。
    通过则返回估算的输入 token 数；不通过抛 _BudgetExceeded。"""
    now = time.time()
    today = time.strftime("%Y-%m-%d")

    with _usage_lock:
        # —— 跨天重置每日告警标记 ——
        if _usage["daily_reset"] != today:
            _usage["daily_reset"] = today
            _usage["daily_warned"] = False

        # —— 1) 输入 token 上限 ——
        total_text = "\n".join(m.get("content", "") or "" for m in messages)
        in_tokens = _estimate_tokens(total_text)
        if in_tokens > BUDGET["max_input_tokens"]:
            raise _BudgetExceeded(
                f"输入过长（约 {in_tokens} tokens，上限 {BUDGET['max_input_tokens']}），"
                f"已拒绝本次调用以控制费用。请精简输入内容。"
            )

        # —— 2) 频控（滑动窗口）——
        window_start = now - BUDGET["window_seconds"]
        _usage["call_times"] = [t for t in _usage["call_times"] if t > window_start]
        if len(_usage["call_times"]) >= BUDGET["max_calls_per_window"]:
            raise _BudgetExceeded(
                f"请求过于频繁（{BUDGET['window_seconds']} 秒内超过 "
                f"{BUDGET['max_calls_per_window']} 次），已限流，请稍后再试。"
            )
        _usage["call_times"].append(now)

    return in_tokens


def _record_usage(in_tokens, out_tokens):
    """请求完成后累计用量并做告警判断。"""
    cost = (in_tokens / 1_000_000) * _PRICE_INPUT_PER_1M + \
           (out_tokens / 1_000_000) * _PRICE_OUTPUT_PER_1M
    with _usage_lock:
        _usage["calls"] += 1
        _usage["input_tokens"] += in_tokens
        _usage["output_tokens"] += out_tokens
        _usage["est_cost_cny"] += cost


def get_usage_report():
    """返回当前累计用量与预算状态，供界面展示（线程安全快照）。"""
    with _usage_lock:
        exceeded = _usage["est_cost_cny"] >= BUDGET["daily_budget_cny"]
        return {
            "calls": _usage["calls"],
            "input_tokens": _usage["input_tokens"],
            "output_tokens": _usage["output_tokens"],
            "est_cost_cny": round(_usage["est_cost_cny"], 4),
            "daily_budget_cny": BUDGET["daily_budget_cny"],
            "budget_exceeded": exceeded,
            "max_input_tokens": BUDGET["max_input_tokens"],
            "max_output_tokens": BUDGET["max_output_tokens"],
        }


def _call_llm(api_key, system_prompt, user_prompt, temperature=0.2, timeout=30):
    """统一调用 DeepSeek，返回原始文本。无 Key 直接报错，交给上层兜底。
    每次调用都经过费用兜底：输入上限 + 频控 + 输出封顶 + 用量统计。"""
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    # 费用兜底：请求前检查（输入超限 / 频控）
    in_tokens = _check_budget(messages)

    client = _get_client(api_key)
    resp = client.chat.completions.create(
        model=MODEL_NAME,
        messages=messages,
        temperature=temperature,
        timeout=timeout,
        max_tokens=BUDGET["max_output_tokens"],  # 输出硬性封顶
    )

    # 记录用量（从真实 usage 取，取不到则用估算）
    out_tokens = 0
    if getattr(resp, "usage", None):
        out_tokens = resp.usage.completion_tokens or 0
        in_tokens = resp.usage.prompt_tokens or in_tokens
    _record_usage(in_tokens, out_tokens)

    return resp.choices[0].message.content


def classify_project_auto(task_text, api_key=None):
    """自动化路线的项目大小判断：有 Key 用DeepSeek，失败或无 Key 退回规则。
    返回带 source 字段，便于界面显示"谁判的"。"""
    text = (task_text or "").strip()
    if not text:
        return {"type": "small", "score": 0, "reasons": ["输入为空，默认小项目"], "source": "默认"}
    if api_key:
        try:
            r = classify_project_llm(text, api_key)
            r["source"] = "DeepSeek判断"
            return r
        except Exception as e:
            r = classify_project(text)
            r["source"] = "规则（DeepSeek调用失败：%s）" % e
            return r
    r = classify_project(text)
    r["source"] = "规则"
    return r


def fill_small_choices_llm(task_text, schema, api_key=None):
    """小项目：让DeepSeek为 SLOT_SCHEMA 每个插槽选值。
    只接受模型选中的"合法选项"，自造选项一律丢弃。返回 {key: value}。"""
    if not schema:
        return {}
    lines = ["请根据用户的编程需求，为下列每个插槽各选一个（或若干个）最合适的选项。"]
    for k, meta in schema.items():
        opts = meta.get("options", []) or []
        is_multi = isinstance(meta.get("default"), list) or meta.get("type") == "multi" or meta.get("multi")
        tag = "可多选" if is_multi else "单选"
        lines.append("- %s（%s，%s）：%s" % (k, meta.get("label", k), tag, " | ".join(str(o) for o in opts)))
    lines.append("")
    lines.append("用户需求：" + (task_text or ""))
    lines.append("")
    lines.append('只返回JSON，键为上面的英文key，值为选中项的"完整文字"（多选用数组）。不要解释，不要自造选项。')
    user_prompt = "\n".join(lines)
    system_prompt = "你是C语言提示词配置助手。只能从给定选项中选择，禁止发明选项。只输出一个JSON。"

    raw = _call_llm(api_key, system_prompt, user_prompt, temperature=0.2, timeout=30)
    data = _extract_json(raw)
    if not isinstance(data, dict):
        return {}

    result = {}
    for k, meta in schema.items():
        opts = meta.get("options", []) or []
        is_multi = isinstance(meta.get("default"), list) or meta.get("type") == "multi" or meta.get("multi")
        v = data.get(k)
        if is_multi:
            if isinstance(v, list):
                picked = [x for x in v if x in opts]
                if picked:
                    result[k] = picked
        else:
            if isinstance(v, str) and v in opts:
                result[k] = v
    return result


# 大项目各阶段：哪些参数可由 AI 预填（能从需求/拆解推出来），哪些必须用户自己填（报错/原代码类）
LARGE_AI_FILLABLE = {
    "stage1": ["project_goal", "env"],
    "stage2": ["project_name", "module_func", "module_list", "interfaces",
               "data_structs", "inputs", "outputs", "returns", "boundaries", "error_handling", "env"],
    "stage3": [],   # 报错阶段：全部字段（完整代码/错误信息/实际输出等）只能用户填
    "stage4": [],   # 集成阶段：文件列表/现象/错误信息等只能用户填
}

LARGE_USER_ONLY = {
    "stage1": ["learned_points", "forbidden"],
    "stage2": ["module_name", "done_modules"],
    "stage3": ["project_name", "module_name", "full_code", "error_msg", "input_sample", "expect", "actual"],
    "stage4": ["project_name", "file_list", "phenomenon", "error_msg", "interfaces",
               "data_structs", "compile_cmd", "input_sample", "expect", "actual"],
}


def fill_large_stage_llm(task_text, api_key=None, stage="stage1", module_name=None):
    """大项目：按阶段让DeepSeek预填"可推断"参数；stage3/stage4 直接返回空
    （报错信息、你的原代码必须你自己贴，AI 绝不代填）。"""
    task_text = (task_text or "").strip()

    if stage == "stage1":
        # 只把"项目目标"填成用户需求；已学知识点/禁用知识点属用户信息，留给你自己填
        return {"project_goal": task_text}

    if stage == "stage2":
        plan = generate_module_plan(task_text, api_key)
        if not isinstance(plan, dict):
            return {}
        project_name = plan.get("project_name", "")
        modules = plan.get("modules", []) or []
        module_list = "、".join(m.get("module_name", "") for m in modules if m.get("module_name"))
        ifs = []
        for m in modules:
            if m.get("interfaces"):
                ifs.append("%s: %s" % (m.get("module_name", ""), m["interfaces"]))
        interfaces = "\n".join(ifs)
        func_text = ""
        if module_name:
            for m in modules:
                if m.get("module_name") == module_name:
                    func_text = m.get("description", "")
                    break
        if not func_text:
            func_text = plan.get("overall_description", "")
        return {
            "project_name": project_name,
            "module_list": module_list,
            "interfaces": interfaces,
            "module_func": func_text,
            "data_structs": plan.get("overall_description", ""),
        }

    # stage3 / stage4：报错/原代码类，AI 不代填
    return {}


# ===================== 提示词练习场：AI 讲解引擎 =====================
# 复用上面的 _call_llm / _extract_json，不引入新依赖
# 设计思路：规则引擎（prompt_scorer.py）负责确定性评分，
#           本函数负责把冷冰冰的分数翻译成有温度的教学讲解

def explain_prompt_score(prompt_text, score_report, api_key=None):
    """调用DeepSeek，把体检报告翻译成逐条教学讲解。

    参数：
      prompt_text  - 用户写的原始提示词（字符串）
      score_report - prompt_scorer.score_prompt() 返回的体检报告 dict
      api_key      - DeepSeek API Key（可选，不传则从环境变量读）

    返回：讲解 dict，结构如下：
      {
        "overall_comment": str,    # 总体评价（1-2句话）
        "dimensions": [            # 每个维度的讲解（顺序同 score_report）
          {
            "key": str,
            "label": str,
            "status": str,         # 透传 score_report 的状态
            "why_important": str,  # 为什么这个维度重要
            "good": str,           # 学生写得好的地方（引用原文片段，没有则空串）
            "bad": str,            # 学生写得不好的地方（没有则空串）
            "fix": str,            # 具体修改建议 + 示例
          }
        ],
        "encouragement": str       # 鼓励语（1句话）
      }

    异常：API 调用失败时返回兜底 dict（status 降级），不抛异常。
    """
    # 1) 构造维度摘要给DeepSeek看（不传完整 why/example，让DeepSeek自己组织语言）
    dim_lines = []
    for i, d in enumerate(score_report.get("dimensions", []), 1):
        status_cn = {"full": "完整覆盖", "partial": "部分覆盖", "missing": "完全缺失"}.get(d["status"], d["status"])
        passed = "；".join(d.get("passed_checks", [])) or "无"
        failed = "；".join(d.get("failed_checks", [])) or "无"
        dim_lines.append(
            f"{i}. {d['label']}（{status_cn}，{d['score']}/10）\n"
            f"   已覆盖：{passed}\n"
            f"   未覆盖：{failed}"
        )
    dim_text = "\n".join(dim_lines)

    # 2) system prompt：让DeepSeek扮演提示词工程老师
    system_prompt = (
        "你是一位提示词工程（Prompt Engineering）老师，正在批改学生写的编程提示词作业。\n"
        "你会收到两样东西：\n"
        "1. 学生写的提示词原文\n"
        "2. 机器生成的体检报告（9 个维度的命中情况 + 总分）\n\n"
        "你的任务是逐条讲解每个维度，语气要像老师批改作业：\n"
        "- 鼓励为主，但问题要讲透\n"
        "- 写得好的地方要具体引用学生的原文片段\n"
        "- 写得不好的地方要指出缺了什么、为什么会导致问题\n"
        "- 修改建议要给具体的示例文字，让学生能直接抄\n"
        "- 用中文，口语化，不要用 markdown 标题\n\n"
        "严格返回一个 JSON 对象，格式：\n"
        '{\n'
        '  "overall_comment": "总体评价，1-2句话",\n'
        '  "dimensions": [\n'
        '    {\n'
        '      "key": "维度英文key",\n'
        '      "label": "维度中文名",\n'
        '      "status": "full/partial/missing",\n'
        '      "why_important": "为什么这个维度重要，1句话",\n'
        '      "good": "学生写得好的地方，引用原文片段；没有则填空串",\n'
        '      "bad": "学生写得不好的地方，指出缺什么；没有则填空串",\n'
        '      "fix": "具体修改建议，给一个示例文字"\n'
        '    }\n'
        '  ],\n'
        '  "encouragement": "一句鼓励语"\n'
        '}\n'
        "只输出 JSON，不要解释，不要用 markdown 代码块包裹。"
    )

    # 3) user prompt：学生提示词 + 体检报告
    user_prompt = (
        f"【学生写的提示词】\n{prompt_text}\n\n"
        f"【机器体检报告】\n"
        f"总分：{score_report.get('total_score', 0)}/100\n"
        f"评级：{score_report.get('level', '')}\n"
        f"百分位：超过 {score_report.get('percentile', 0)}% 的用户\n\n"
        f"各维度详情：\n{dim_text}\n\n"
        f"请逐条讲解。"
    )

    # 4) 调DeepSeek（temperature 稍高，让讲解更自然）
    try:
        raw = _call_llm(api_key, system_prompt, user_prompt, temperature=0.5, timeout=45)
        data = _extract_json(raw)
    except Exception as e:
        # 兜底：返回一个最小结构，不让前端崩
        return {
            "overall_comment": f"AI 讲解暂时不可用（{e}），请参考体检报告的维度详情自行分析。",
            "dimensions": [],
            "encouragement": "规则评分依然有效，多看看哪些维度标了 ❌ 和 ⚠️，补上它们就能提分！",
            "_error": str(e),
        }

    # 5) 校验 + 补全结构
    if not isinstance(data, dict):
        data = {"overall_comment": str(data), "dimensions": [], "encouragement": ""}

    dims = data.get("dimensions", [])
    if not isinstance(dims, list):
        dims = []

    # 对齐维度数量：DeepSeek可能漏几个，按 score_report 的顺序补齐
    report_dims = score_report.get("dimensions", [])
    if len(dims) < len(report_dims):
        seen_keys = {d.get("key") for d in dims if isinstance(d, dict)}
        for rd in report_dims:
            if rd["key"] not in seen_keys:
                dims.append({
                    "key": rd["key"],
                    "label": rd["label"],
                    "status": rd["status"],
                    "why_important": rd.get("why", ""),
                    "good": "",
                    "bad": "（AI 未讲解此维度，请参考体检报告）",
                    "fix": rd.get("example_good", ""),
                })

    return {
        "overall_comment": data.get("overall_comment", ""),
        "dimensions": dims,
        "encouragement": data.get("encouragement", ""),
    }
