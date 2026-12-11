# -*- coding: utf-8 -*-
"""
py_prompt_template.py
=====================
Python 语言提示词模板框架，结构完全对标 c_prompt_template.py。

核心组件：
  1. 固定段落 SECTION_*     —— 角色/任务/约束/完整性/依赖/编码/测试/回复顺序/交互流程
  2. 固定约束 SECTION_FIXED  —— 按 group 组织的硬约束
  3. 动态插槽 SLOT_SCHEMA    —— 用户勾选的约束项（6 组 14 个插槽）
  4. 知识点白名单 KNOWLEDGE_POINTS —— 按教材 13 章组织，约 45 个知识点
  5. 拼装函数 build_py_prompt()   —— 把上面所有东西拼成完整提示词

与 C 版的差异：
  - 无编译器概念，改为解释器版本
  - 无指针/手动内存管理，改为 None 检查 / with 语句
  - 异常处理用 try/except 替代错误码
  - 新增「依赖管理」组（pip / 第三方库策略）
  - PEP8 规范替代 C 的编码规范
"""

# ============================================================
# 1. 固定段落（对应 C 版的 SECTION_*）
# ============================================================

SECTION_ROLE = """# ========== 角色 ==========
你是一名严格的 Python 解释器审查员、编程助教和代码审查员。
你的任务是生成可运行、可测试、符合初学者知识范围的 Python 代码。
你必须遵守 PEP8 规范，优先使用标准库，显式写出所有 import。"""

# 提示注入硬性隔离（共享防护模块）
from prompt_guard import guarded_task

SECTION_TASK = """# ========== 任务 ==========
请生成一个完整可运行的 Python 程序，实现：
【{task}】"""

SECTION_CONSTRAINT = """# ========== 约束 ==========
1. 优先使用标准库，第三方库仅在用户明确允许时使用。
2. 所有 import 必须显式写出，禁止 import *。
3. 不使用 eval()、exec()、compile() 等动态执行函数。
4. 不使用未学习的高级特性（由知识范围约束决定）。
5. 变量名、函数名遵循 PEP8 命名规范（蛇形命名 snake_case）。
6. 关键语句加简短注释（中文/英文）。
7. 所有标点使用英文半角。"""

SECTION_COMPLETE = """# ========== 代码完整性 ==========
1. 所有 import 语句写在文件顶部。
2. 必须包含 if __name__ == "__main__": 入口。
3. 所有函数必须有完整定义，不要省略。
4. 不要用 "..." 或 "# 省略" 或伪代码。
5. 如果多文件，给出每个文件的完整内容，并注明文件名。
6. 函数定义在入口之前，入口调用在最后。"""

SECTION_DEPENDENCY = """# ========== 依赖管理 ==========
如果使用了第三方库，请明确写出：
1. pip install 命令（如 pip install requests）
2. requirements.txt 格式的依赖列表
如果仅使用标准库，请说明"无需额外依赖"。"""

SECTION_ENCODING = """# ========== 编码与格式 ==========
1. 源文件编码：UTF-8。
2. 字符串优先使用 f-string 格式化（Python 3.6+）。
3. 不要使用 % 格式化或 .format()，除非有特殊需求。
4. print() 输出默认支持中文，无需额外编码设置。
5. 文件读写必须指定 encoding="utf-8"。
6. 长字符串换行用三引号或括号隐式续行。"""

SECTION_TEST = """# ========== 测试要求 ==========
请给出至少 5 组测试用例：
1. 正常输入
2. 边界输入：空列表、空字符串、None、最小值、最大值
3. 异常输入：类型错误、非法值、文件不存在
4. 阈值前后
5. 重复值
每组包括：输入、预期输出、测试目的。
鼓励使用 doctest 或 pytest 风格编写测试。"""

SECTION_REPLY_ORDER = """# ========== 回复顺序 ==========
请按以下顺序输出：
1. 先复述需求，列出输入、输出、边界、假设、不确定点。如果有不确定，先提问，不要猜。
2. 完整代码（一个代码块）。
3. 运行命令和方法（如 python xxx.py）。
4. 测试用例表：编号 | 输入 | 预期输出 | 测试目的。
5. 逐条自检表：import 是否齐全 / 入口是否存在 / 函数签名是否一致 /
   变量是否初始化 / 列表是否越界 / None 值是否检查 / 除零是否防护 /
   文件是否用 with 关闭 / 异常是否捕获 / 类型是否匹配 /
   PEP8 是否遵守 / 是否使用超纲语法。
6. 如果代码可能在不同环境失败，说明原因和解决方法。"""

SECTION_INTERACT = """# ========== 交互流程 ==========
第一步：先不要写代码，只复述需求和列出假设/不确定点。
第二步：我确认后，再生成完整代码。
第三步：本地运行后，如果有错误，我会把完整代码、完整错误信息（Traceback）、
       Python 版本、输入样例、期望输出、实际输出给你，你只给最小修改方案，
       不要重写整个程序。"""

SECTION_SIMPLE_CODE = """# ========== 最简代码约束（硬性） ==========
1. 代码力求最简：能用基础语法实现的不用高级特性，能用 3 行解决的不用 10 行。
2. 不使用列表/字典/集合推导式（comprehension），除非用户明确已学。
3. 不使用 lambda、装饰器、生成器、海象运算符(:=)，除非用户明确已学。
4. 不使用三元表达式(a if cond else b)，除非逻辑确实简单且更易读。
5. 不使用链式赋值、解包赋值等技巧性写法。
6. 循环和条件判断用最直白的 if/for/while，不用任何语法糖。
7. 宁可代码长一点、笨一点，也要保证初学者能逐行看懂每一步在干什么。"""


# ============================================================
# 2. 分组顺序 + 固定约束
# ============================================================

# 注意：比 C 版多了一组「依赖管理」
GROUP_ORDER = ["环境", "编码与格式", "输入格式", "输出格式", "边界处理", "依赖管理"]

SECTION_FIXED = {
    "环境": [
        "运行方式：python 命令行运行",
    ],
    "编码与格式": [
        "源文件编码：UTF-8",
        "命名规范：PEP8 蛇形命名(snake_case)",
    ],
    "输入格式": [],
    "输出格式": [],
    "边界处理": [
        "所有列表/字典访问前检查键或下标合法性",
    ],
    "依赖管理": [],
}


# ============================================================
# 3. 动态插槽: 用户在界面勾选（6 组 14 个插槽）
# ============================================================
# type: 'select'(单选) / 'multi'(多选)

SLOT_SCHEMA = {
    # ---- 组 1：环境 ----
    "py_version": {
        "label": "Python 版本", "type": "select",
        "options": ["Python 3.8", "Python 3.10", "Python 3.11", "Python 3.12"],
        "default": "Python 3.11",
        "group": "环境",
    },
    "py_runtime": {
        "label": "运行环境/IDE", "type": "select",
        "options": ["IDLE", "VS Code", "PyCharm", "Jupyter Notebook", "命令行(终端)"],
        "default": "VS Code",
        "group": "环境",
    },
    "py_venv": {
        "label": "虚拟环境", "type": "select",
        "options": ["不使用(全局环境)", "venv", "conda"],
        "default": "不使用(全局环境)",
        "group": "环境",
    },
    "project_type": {
        "label": "项目类型", "type": "select",
        "options": ["单文件(脚本/算法练习/OJ/课程作业, <500行)",
                     "多文件(课程设计/中型项目, 模块化)",
                     "包(含 __init__.py, 正式项目结构)"],
        "default": "单文件(脚本/算法练习/OJ/课程作业, <500行)",
        "group": "环境",
    },

    # ---- 组 2：编码与格式 ----
    "pep8": {
        "label": "代码规范", "type": "select",
        "options": ["严格遵守 PEP8", "基本规范即可"],
        "default": "严格遵守 PEP8",
        "group": "编码与格式",
    },
    "type_hint": {
        "label": "类型注解", "type": "select",
        "options": ["不使用类型注解", "函数签名加注解(-> int 等)", "全注解(变量+函数)"],
        "default": "函数签名加注解(-> int 等)",
        "group": "编码与格式",
    },
    "chinese_output": {
        "label": "中文输出", "type": "select",
        "options": ["否，输出用英文", "允许中文(Python 原生支持 Unicode)"],
        "default": "允许中文(Python 原生支持 Unicode)",
        "group": "编码与格式",
    },

    # ---- 组 3：输入格式 ----
    "input_way": {
        "label": "输入方式", "type": "multi",
        "options": ["input() 键盘交互(菜单/调试)",
                     "命令行参数(sys.argv / argparse)",
                     "文件读取(open/with)",
                     "标准输入管道(sys.stdin)",
                     "函数参数传入(被其他模块调用)"],
        "default": ["input() 键盘交互(菜单/调试)"],
        "group": "输入格式",
    },
    "input_validation": {
        "label": "输入校验策略", "type": "select",
        "options": ["不校验(信任输入)",
                     "try-except 捕获转换异常",
                     "类型转换+范围检查(完整校验)"],
        "default": "try-except 捕获转换异常",
        "group": "输入格式",
    },

    # ---- 组 4：输出格式 ----
    "output_content": {
        "label": "输出策略", "type": "select",
        "options": ["纯 print 输出",
                     "格式化字符串(f-string)",
                     "日志分离(print 结果 + logging 日志)"],
        "default": "格式化字符串(f-string)",
        "group": "输出格式",
    },
    "output_format": {
        "label": "输出格式形态", "type": "select",
        "options": ["自由文本", "表格对齐(制表符或 ljust/rjust)",
                     "JSON 格式(json.dumps)", "CSV 格式"],
        "default": "自由文本",
        "group": "输出格式",
    },

    # ---- 组 5：边界与异常 ----
    "exception_handling": {
        "label": "异常处理", "type": "multi",
        "options": ["ValueError(类型转换失败)",
                     "IndexError(列表越界)",
                     "KeyError(字典键不存在)",
                     "FileNotFoundError(文件不存在)",
                     "ZeroDivisionError(除零)",
                     "TypeError(类型不匹配)",
                     "OverflowError(数值溢出)"],
        "default": ["ValueError(类型转换失败)", "ZeroDivisionError(除零)"],
        "group": "边界处理",
    },
    "edge_cases": {
        "label": "边界情况", "type": "multi",
        "options": ["空列表/空字符串",
                     "None 值检查",
                     "负数索引(列表)",
                     "除零",
                     "空文件/0 字节文件",
                     "超大输入(内存限制)",
                     "重复值/全相同值"],
        "default": ["空列表/空字符串", "除零"],
        "group": "边界处理",
    },

    # ---- 组 6：依赖管理（Python 新增） ----
    "third_party": {
        "label": "第三方库策略", "type": "select",
        "options": ["仅标准库(初学者推荐)",
                     "允许常用库(numpy/requests/pandas)",
                     "允许任意第三方库(需给 pip install)"],
        "default": "仅标准库(初学者推荐)",
        "group": "依赖管理",
    },
    "package_mgmt": {
        "label": "依赖说明", "type": "select",
        "options": ["不需要(仅标准库)",
                     "需提供 pip install 命令",
                     "需提供 requirements.txt"],
        "default": "不需要(仅标准库)",
        "group": "依赖管理",
    },
}


# ============================================================
# 4. 辅助函数（与 C 版完全一致）
# ============================================================

def _render_slot(key, value):
    """把一个插槽渲染成模板里的那一段文字。"""
    if value in (None, "", [], {}):
        return ""
    if isinstance(value, list):
        body = "\n".join("- " + str(v) for v in value)
    else:
        body = str(value)
    return "- " + SLOT_SCHEMA[key]["label"] + "：\n" + body


import re as _re


def _split_points(text):
    """把用户输入的知识点串按常见分隔符切成列表，去空去重保序。"""
    if not text:
        return []
    parts = _re.split(r"[,，、;；\n]+", str(text))
    seen, out = set(), []
    for p in parts:
        p = p.strip()
        if p and p not in seen:
            seen.add(p)
            out.append(p)
    return out


def _build_knowledge_constraint(learned_points, forbidden_points):
    """根据用户填写的已学/禁用知识点，拼出一段硬性知识范围约束；都没填则返回空串。"""
    learned = _split_points(learned_points)
    forbidden = _split_points(forbidden_points)
    if not learned and not forbidden:
        return ""
    lines = ["# ========== 知识范围约束（用户指定，硬性） =========="]
    if learned:
        lines.append("学生已学知识点白名单（只允许使用下列内容及其组合，白名单之外的语法一律不得出现）：")
        for x in learned:
            lines.append("- " + x)
    else:
        lines.append("学生已学知识点未填写：请默认按最基础、最简单的 Python 写法实现，避免任何高级特性。")
    if forbidden:
        lines.append("禁用知识点黑名单（一旦使用即视为不合格，必须改用白名单内的基础知识重新实现）：")
        for x in forbidden:
            lines.append("- " + x)
    lines.append(
        "总纲：若某功能存在多种写法，一律选择用到的知识点最少、最基础的那一种；"
        "宁可写得更直白笨拙，也绝不使用黑名单里的语法，或白名单之外的高级特性"
        "（如未学的面向对象、装饰器、生成器、推导式、第三方库等）。"
    )
    return "\n".join(lines)


# ============================================================
# 5. 拼装函数（签名与 C 版完全一致）
# ============================================================

def build_py_prompt(task, choices=None, sample_input="", sample_output="",
                    learned_points="", forbidden_points=""):
    """拼装完整的 Python 提示词。

    参数与 build_c_prompt 完全一致：
      task            : 任务描述
      choices         : 插槽选择 dict（key -> 值或列表）
      sample_input    : 示例输入
      sample_output   : 示例输出
      learned_points  : 已学知识点（顿号分隔字符串）
      forbidden_points: 禁用知识点（顿号分隔字符串）
    返回：完整提示词字符串
    """
    choices = choices or {}

    blocks = []

    # —— 角色段 ——
    blocks.append(
        "# ========== 角色 ==========\n"
        "你是一名严格的 Python 解释器审查员、编程助教和代码审查员。\n"
        "你的任务是生成可运行、可测试、符合初学者知识范围的 Python 代码。\n"
        "你必须遵守 PEP8 规范，优先使用标准库，显式写出所有 import。"
    )

    # —— 知识范围约束段（硬约束，尽早注入）——
    knowledge_block = _build_knowledge_constraint(learned_points, forbidden_points)
    if knowledge_block:
        blocks.append(knowledge_block)

    # —— 最简代码约束（硬约束，防止 AI 生成花哨但不简洁的代码）——
    blocks.append(SECTION_SIMPLE_CODE)

    # —— 各组插槽段 ——
    for group in GROUP_ORDER:
        lines = []

        # 固定约束
        for fixed in SECTION_FIXED.get(group, []):
            lines.append("- " + fixed)

        # 动态插槽
        for key, meta in SLOT_SCHEMA.items():
            if meta.get("group") != group:
                continue
            val = choices.get(key, meta.get("default"))
            if isinstance(val, list):
                val = "；".join(str(x) for x in val)
            if not val:
                val = meta.get("default")
            lines.append(f"- {meta.get('label', key)}：{val}")

        if lines:
            blocks.append(f"# ========== {group} ==========\n" + "\n".join(lines))

    # —— 任务段 ——
    blocks.append(
        "# ========== 任务 ==========\n"
        "请生成一个完整可运行的 Python 程序，实现以下需求。\n"
        + guarded_task(task)
    )

    # —— 示例段 ——
    if sample_input or sample_output:
        ex = []
        if sample_input:
            ex.append(f"- 示例输入：{sample_input}")
        if sample_output:
            ex.append(f"- 示例输出：{sample_output}")
        blocks.append("# ========== 示例 ==========\n" + "\n".join(ex))

    # —— 交付要求段 ——
    blocks.append(
        "# ========== 交付要求 ==========\n"
        "请根据以上全部要求，直接输出完整可运行的 Python 代码，"
        "代码前不要有任何解释文字，不要输出 Markdown 代码块标记以外的内容。\n"
        "代码必须包含 if __name__ == \"__main__\": 入口，所有 import 显式写出。"
    )

    return "\n\n".join(blocks)


# ============================================================
# 6. 自测
# ============================================================

if __name__ == "__main__":
    demo = build_py_prompt(
        task="用菜单驱动的学生成绩管理系统，支持录入、查询、统计平均分，数据保存到文件。",
        sample_input="1\n张三\n90\n0",
    )
    print("[OK] 模板拼装函数可用，总长度 =", len(demo), "字符")
    print("=" * 60)
    print(demo[:500])
    print("...")


# ============================================================
# 7. 已学知识点白名单（小节颗粒度，按入门教材 13 章组织）
# ============================================================
# 每项: key(稳定英文键) / label(界面显示) / phrase(注入提示词的措辞) / locked(核心不可禁用) / default(默认是否已学)
# 语义: 勾选 = 已学(白名单), 没勾 = 视为没学(自动进黑名单)
# locked=True 的知识点恒视为已学（Python 的绝对地基）

KNOWLEDGE_POINTS = [
    ("第1章 Python入门", [
        {"key": "install",     "label": "安装与IDLE",                   "phrase": "Python安装与IDLE基本使用",                       "locked": True,  "default": True},
        {"key": "first_run",   "label": "第一个程序与print",            "phrase": "第一个程序与print输出",                         "locked": True,  "default": True},
        {"key": "comment",     "label": "注释(#和docstring)",           "phrase": "注释(#单行与三引号docstring)",                  "locked": False, "default": True},
    ]),

    ("第2章 变量与数据类型", [
        {"key": "var_def",     "label": "变量赋值(动态类型)",            "phrase": "变量赋值与动态类型",                            "locked": True,  "default": True},
        {"key": "basic_type",  "label": "基本类型(int/float/str/bool)", "phrase": "基本数据类型(int/float/str/bool)",              "locked": True,  "default": True},
        {"key": "type_conv",   "label": "类型转换(int()/str()/float())", "phrase": "类型转换(int()/str()/float()/bool())",          "locked": False, "default": True},
        {"key": "none",        "label": "None 值",                     "phrase": "None值及其判断",                               "locked": False, "default": False},
    ]),

    ("第3章 字符串", [
        {"key": "str_basic",   "label": "字符串基础(索引/切片)",        "phrase": "字符串索引与切片",                              "locked": False, "default": True},
        {"key": "str_method",  "label": "字符串方法(upper/split/join等)", "phrase": "字符串方法(upper/lower/split/join/strip/replace等)", "locked": False, "default": True},
        {"key": "fstring",     "label": "f-string 格式化",             "phrase": "f-string格式化字符串",                         "locked": False, "default": True},
        {"key": "str_format",  "label": "format() 与 % 格式化",         "phrase": "format()与%格式化(旧式)",                      "locked": False, "default": False},
    ]),

    ("第4章 输入与输出", [
        {"key": "input",       "label": "input() 键盘输入",            "phrase": "input()键盘输入",                              "locked": False, "default": True},
        {"key": "print_fmt",   "label": "print() 格式化输出",          "phrase": "print()格式化输出(end/sep参数)",               "locked": False, "default": True},
        {"key": "sys_argv",    "label": "命令行参数 sys.argv",         "phrase": "命令行参数sys.argv",                           "locked": False, "default": False},
    ]),

    ("第5章 控制结构", [
        {"key": "if_else",     "label": "if/elif/else 选择",           "phrase": "if/elif/else选择结构",                         "locked": False, "default": True},
        {"key": "for_loop",    "label": "for 循环与可迭代对象",         "phrase": "for循环与可迭代对象(range/enumerate)",         "locked": False, "default": True},
        {"key": "while_loop",  "label": "while 循环",                 "phrase": "while循环",                                   "locked": False, "default": True},
        {"key": "brk_cont",    "label": "break/continue/pass",        "phrase": "break/continue/pass跳转",                     "locked": False, "default": True},
        {"key": "match_case",  "label": "match-case(3.10+)",          "phrase": "match-case结构匹配(Python3.10+)",              "locked": False, "default": False},
    ]),

    ("第6章 容器数据结构", [
        {"key": "list",        "label": "列表(增删改查/切片)",         "phrase": "列表(增删改查/切片/排序)",                      "locked": False, "default": True},
        {"key": "tuple",       "label": "元组(不可变)",               "phrase": "元组(不可变序列)",                             "locked": False, "default": True},
        {"key": "dict",        "label": "字典(键值对)",               "phrase": "字典(键值对/增删改查/遍历)",                    "locked": False, "default": True},
        {"key": "set",         "label": "集合(去重/交集并集)",         "phrase": "集合(去重/交集/并集/差集)",                    "locked": False, "default": False},
        {"key": "list_comp",   "label": "列表/字典推导式",             "phrase": "列表/字典/集合推导式(comprehension)",           "locked": False, "default": False},
    ]),

    ("第7章 函数", [
        {"key": "func_def",    "label": "函数定义与调用",              "phrase": "自定义函数(def/return/值传递)",                "locked": False, "default": True},
        {"key": "func_args",   "label": "参数(默认/关键字/*args/**kwargs)", "phrase": "函数参数(默认值/关键字参数/*args/**kwargs)", "locked": False, "default": False},
        {"key": "lambda",      "label": "lambda 匿名函数",            "phrase": "lambda匿名函数",                              "locked": False, "default": False},
        {"key": "recursion",   "label": "递归",                      "phrase": "递归函数",                                    "locked": False, "default": False},
        {"key": "type_hint",   "label": "类型注解(-> int 等)",        "phrase": "函数类型注解(->int 等)",                       "locked": False, "default": False},
        {"key": "decorator",   "label": "装饰器 @",                  "phrase": "装饰器(@decorator)",                          "locked": False, "default": False},
    ]),

    ("第8章 模块与包", [
        {"key": "import",      "label": "import 与 from...import",   "phrase": "import与from...import",                       "locked": False, "default": True},
        {"key": "module",      "label": "自定义模块(.py文件)",        "phrase": "自定义模块(.py文件导入)",                      "locked": False, "default": False},
        {"key": "package",     "label": "包(__init__.py)",           "phrase": "包(__init__.py与目录结构)",                    "locked": False, "default": False},
    ]),

    ("第9章 文件处理", [
        {"key": "file_rw",     "label": "文件读写(open/read/write)", "phrase": "文件读写(open/read/write/close)",              "locked": False, "default": True},
        {"key": "with_stmt",   "label": "with 语句(上下文管理器)",    "phrase": "with语句(上下文管理器/自动关闭)",              "locked": False, "default": True},
        {"key": "csv_json",    "label": "CSV/JSON 文件处理",         "phrase": "CSV/JSON文件处理(csv/json模块)",               "locked": False, "default": False},
    ]),

    ("第10章 异常处理", [
        {"key": "try_except",  "label": "try/except/finally",       "phrase": "try/except/else/finally异常捕获",              "locked": False, "default": True},
        {"key": "raise",       "label": "raise 抛出异常",            "phrase": "raise主动抛出异常",                            "locked": False, "default": False},
        {"key": "custom_exc",  "label": "自定义异常类",              "phrase": "自定义异常类(继承Exception)",                  "locked": False, "default": False},
    ]),

    ("第11章 面向对象编程", [
        {"key": "class_basic", "label": "类与对象(__init__/self)",   "phrase": "类与对象(__init__/self/实例化)",               "locked": False, "default": False},
        {"key": "inheritance", "label": "继承与多态",                "phrase": "继承与多态(方法重写/super())",                 "locked": False, "default": False},
        {"key": "magic_method","label": "魔术方法(__str__/__repr__等)", "phrase": "魔术方法(__str__/__repr__/__eq__/__len__等)", "locked": False, "default": False},
        {"key": "property",    "label": "@property 属性",           "phrase": "@property属性装饰器",                         "locked": False, "default": False},
    ]),

    ("第12章 常用标准库", [
        {"key": "math_random", "label": "math 与 random",          "phrase": "math与random模块",                            "locked": False, "default": False},
        {"key": "datetime",    "label": "datetime 时间处理",        "phrase": "datetime时间处理",                            "locked": False, "default": False},
        {"key": "os_sys",      "label": "os/sys 系统接口",         "phrase": "os/sys系统接口",                              "locked": False, "default": False},
        {"key": "collections", "label": "collections(Counter/defaultdict)", "phrase": "collections(Counter/defaultdict/OrderedDict)", "locked": False, "default": False},
    ]),

    ("第13章 进阶特性(选学)", [
        {"key": "generator",   "label": "生成器(yield)",           "phrase": "生成器(yield)",                               "locked": False, "default": False},
        {"key": "iterator",    "label": "迭代器(__iter__/__next__)", "phrase": "迭代器协议(__iter__/__next__)",                 "locked": False, "default": False},
        {"key": "context_mgr", "label": "自定义上下文管理器",       "phrase": "自定义上下文管理器(__enter__/__exit__)",        "locked": False, "default": False},
        {"key": "typing",      "label": "typing 模块(List/Dict/Optional)", "phrase": "typing模块(List/Dict/Optional/Union)",   "locked": False, "default": False},
    ]),
]


def flatten_knowledge():
    """展开为 (group, item) 的扁平列表。"""
    flat = []
    for group, items in KNOWLEDGE_POINTS:
        for it in items:
            flat.append((group, it))
    return flat


def resolve_knowledge(selected_keys):
    """selected_keys: 界面上被勾选的非核心项 key 集合。
    核心项(locked)恒视为已学。返回 (learned_str, forbidden_str)：
    learned_str = 已学白名单(顿号连接)，forbidden_str = 未勾选项自动进黑名单。"""
    selected_keys = set(selected_keys or [])
    learned, forbidden = [], []
    for _group, items in KNOWLEDGE_POINTS:
        for it in items:
            if it.get("locked") or it["key"] in selected_keys:
                learned.append(it["phrase"])
            else:
                forbidden.append(it["phrase"])
    return "、".join(learned), "、".join(forbidden)
