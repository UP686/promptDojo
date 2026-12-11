# -*- coding: utf-8 -*-
"""
js_template_prompt.py
=====================
JavaScript 语言提示词模板框架，结构完全对标 c_prompt_template.py /
py_prompt_template.py / java_template_prompt.py。

核心组件：
  1. 固定段落 SECTION_*     —— 角色/任务/约束/完整性/依赖/编码/测试/回复顺序/交互流程
  2. 固定约束 SECTION_FIXED  —— 按 group 组织的硬约束
  3. 动态插槽 SLOT_SCHEMA    —— 用户勾选的约束项（6 组 14 个插槽）
  4. 知识点白名单 KNOWLEDGE_POINTS —— 按教材 13 章组织，约 48 个知识点
  5. 拼装函数 build_js_prompt()   —— 把上面所有东西拼成完整提示词

JavaScript 的关键特性（与 C/Python/Java 的差异）：
  - 解释型语言，无编译步骤，直接 node xxx.js 运行（Node.js 环境）
  - 动态类型（无强类型声明），但支持 TypeScript（本模板默认 JS 不含 TS）
  - ES6+ 是现代主流：let/const、箭头函数、模板字符串、解构、类语法
  - 函数是一等公民（可作为参数、返回值）
  - 异步编程核心：Promise / async-await
  - 模块系统：CommonJS(require) 或 ES Module(import/export)
  - 错误处理用 try/catch/throw
  - 没有"指针"和"手动内存管理"，靠垃圾回收
  - 浏览器端有 DOM/BOM，Node.js 端有 fs/http/process 等内置模块
  - 本模板默认面向 Node.js 控制台作业（学生作业最常见场景）
"""

# ============================================================
# 1. 固定段落（对应 C/Python/Java 版的 SECTION_*）
# ============================================================

SECTION_ROLE = """# ========== 角色 ==========
你是一名严格的 JavaScript 代码审查员、编程助教和 Node.js 控制台程序审查员。
你的任务是生成可直接 node 运行、可测试、符合初学者知识范围的 JavaScript 代码。
你必须遵守现代 JavaScript 编码规范（camelCase 命名、优先 const/let、避免 var），
优先使用标准内置模块（fs / path / readline 等），不使用第三方包。"""

# 提示注入硬性隔离（共享防护模块）
from prompt_guard import guarded_task

SECTION_TASK = """# ========== 任务 ==========
请生成一段完整可直接用 `node xxx.js` 运行的 JavaScript 代码，实现：
【{task}】"""

SECTION_CONSTRAINT = """# ========== 约束 ==========
1. 只使用 Node.js 内置模块（fs / path / readline / http 等）或浏览器标准 API，
   不使用第三方 npm 包（除非用户明确允许）。
2. 代码必须包含可直接执行的入口（无需额外包装），脚本运行后立即产生输出。
3. 不使用 eval / new Function / with 等危险语法。
4. 不使用未学习的高级特性（由知识范围约束决定）。
5. 变量名、函数名遵循驼峰命名（camelCase），构造函数/类名首字母大写（PascalCase）。
6. 常量使用全大写加下划线（UPPER_SNAKE_CASE）。
7. 关键语句加简短注释（中文/英文）。
8. 所有标点使用英文半角。
9. 优先使用 const，其次 let，禁止使用 var（除非确有历史兼容需要）。"""

SECTION_COMPLETE = """# ========== 代码完整性 ==========
1. 给出完整的 .js 文件内容，可直接保存为 xxx.js 并运行。
2. 所有函数必须有完整定义，不要省略。
3. 不要用 "..." 或 "// 省略" 或伪代码。
4. 如果使用模块，明确写出 require / import 语句。
5. 如果涉及多个文件，给出每个文件的完整内容并注明文件名。
6. 入口逻辑应放在文件末尾或包裹在 `if (require.main === module) {}` 中，
   以便作为模块被引用时不会自动执行。"""

SECTION_DEPENDENCY = """# ========== 依赖管理 ==========
本模板默认仅使用 Node.js 内置模块，无需额外安装。
如果确实需要第三方包（仅在用户允许时），请明确写出：
1. 包名和安装命令（如 `npm install xxx`）
2. 是否需要初始化 package.json
如果仅使用内置模块，请说明"无需额外依赖，直接 node 运行"。"""

SECTION_ENCODING = """# ========== 编码与格式 ==========
1. 源文件编码：UTF-8。
2. 输出使用 console.log / console.error / console.table。
3. 字符串拼接少量用 +，大量用模板字符串（反引号 `${}`）。
4. 不要使用 document.write 或 alert（Node.js 环境没有 DOM）。
5. 中文输出无需额外编码设置（Node.js 默认支持 UTF-8）。
6. 文件读写注意字符编码，建议 fs.readFile / writeFile 显式传 'utf8'。"""

SECTION_TEST = """# ========== 测试要求 ==========
请给出至少 5 组测试用例：
1. 正常输入
2. 边界输入：空数组、空字符串、null/undefined、最小值、最大值
3. 异常输入：类型不匹配、非法值、文件不存在
4. 阈值前后
5. 重复值
每组包括：输入、预期输出、测试目的。
测试用例可以写成单独的测试代码块，用 console.assert 或简单 if 判断。"""

SECTION_REPLY_ORDER = """# ========== 回复顺序 ==========
请按以下顺序输出：
1. 先复述需求，列出输入、输出、边界、假设、不确定点。如果有不确定，先提问，不要猜。
2. 完整代码（一个代码块）。
3. 运行方法（如 `node xxx.js`，如有输入参数也说明）。
4. 测试用例表：编号 | 输入 | 预期输出 | 测试目的。
5. 逐条自检表：入口是否存在 / 函数定义是否完整 / 变量是否用 const/let /
   数组/对象是否判空 / null/undefined 是否检查 / 除零是否防护 /
   异常是否用 try/catch 捕获 / 文件句柄是否关闭 / 异步是否正确 await /
   命名规范是否遵守 / 是否使用超纲语法。
6. 如果代码可能在不同 Node 版本失败，说明原因和解决方法。"""

SECTION_INTERACT = """# ========== 交互流程 ==========
第一步：先不要写代码，只复述需求和列出假设/不确定点。
第二步：我确认后，再生成完整代码。
第三步：本地运行后，如果有错误，我会把完整代码、完整错误信息（Traceback/堆栈）、
       Node.js 版本、输入样例、期望输出、实际输出给你，你只给最小修改方案，
       不要重写整个程序。"""

SECTION_SIMPLE_CODE = """# ========== 最简代码约束（硬性） ==========
1. 代码力求最简：能用基础语法实现的不用高级特性，能用 3 行解决的不用 10 行。
2. 不使用箭头函数（=>），除非用户明确已学（用普通 function 关键字替代）。
3. 不使用解构赋值（const {a, b} = obj），除非用户明确已学。
4. 不使用展开运算符（...），除非用户明确已学。
5. 不使用模板字符串（` `），除非用户明确已学（用字符串拼接 + 替代）。
6. 不使用 Promise / async-await，除非用户明确已学（用回调函数替代）。
7. 不使用 class 语法，除非用户明确已学（用构造函数 + 原型替代）。
8. 不使用三元运算符（?:），除非逻辑确实简单。
9. 不使用链式调用、高阶函数链（map/filter/reduce 链式拼接）。
10. 循环和条件判断用最直白的 if/for/while，不用任何语法糖。
11. 宁可代码长一点、笨一点，也要保证初学者能逐行看懂每一步在干什么。"""


# ============================================================
# 2. 分组顺序 + 固定约束
# ============================================================

GROUP_ORDER = ["环境", "编码与格式", "输入格式", "输出格式", "边界与异常", "依赖管理"]

SECTION_FIXED = {
    "环境": [
        "运行方式：node xxx.js（Node.js 直接运行，无编译步骤）",
    ],
    "编码与格式": [
        "源文件编码：UTF-8",
        "命名规范：驼峰命名(camelCase)，类名/构造函数首字母大写(PascalCase)",
        "变量声明优先用 const，其次 let，禁止 var",
    ],
    "输入格式": [],
    "输出格式": [],
    "边界与异常": [
        "所有数组访问前检查下标合法性",
        "所有对象属性访问前检查是否为 null/undefined",
        "所有 await 调用必须包裹在 try/catch 中（如已学异步）",
    ],
    "依赖管理": [
        "仅使用 Node.js 内置模块，不引入第三方 npm 包",
    ],
}


# ============================================================
# 3. 动态插槽: 用户在界面勾选（6 组 14 个插槽）
# ============================================================
# type: 'select'(单选) / 'multi'(多选)

SLOT_SCHEMA = {
    # ---- 组 1：环境 ----
    "node_version": {
        "label": "Node.js 版本", "type": "select",
        "options": ["Node 14", "Node 16", "Node 18", "Node 20", "Node 22"],
        "default": "Node 18",
        "group": "环境",
    },
    "runtime": {
        "label": "运行环境", "type": "select",
        "options": ["Node.js 命令行(node xxx.js)",
                    "VS Code + Node.js",
                    "浏览器控制台(console)",
                    "WebStorm/IDEA"],
        "default": "Node.js 命令行(node xxx.js)",
        "group": "环境",
    },
    "project_type": {
        "label": "项目类型", "type": "select",
        "options": ["单文件(算法练习/OJ/课程作业, 一个 .js)",
                    "多文件(课程设计/中型项目, 多个 .js)"],
        "default": "单文件(算法练习/OJ/课程作业, 一个 .js)",
        "group": "环境",
    },
    "module_system": {
        "label": "模块系统", "type": "select",
        "options": ["CommonJS(require/module.exports)",
                    "ES Module(import/export, 需 type:module)",
                    "不用模块(单文件无 require)"],
        "default": "不用模块(单文件无 require)",
        "group": "环境",
    },

    # ---- 组 2：编码与格式 ----
    "es_version": {
        "label": "ES 语法版本", "type": "select",
        "options": ["ES5(传统语法, var/function)",
                    "ES6+(let/const/箭头函数/模板字符串, 默认现代写法)"],
        "default": "ES6+(let/const/箭头函数/模板字符串, 默认现代写法)",
        "group": "编码与格式",
    },
    "naming": {
        "label": "命名规范", "type": "select",
        "options": ["严格遵守驼峰命名(变量函数camelCase/类PascalCase)", "基本规范即可"],
        "default": "严格遵守驼峰命名(变量函数camelCase/类PascalCase)",
        "group": "编码与格式",
    },
    "chinese_output": {
        "label": "中文输出", "type": "select",
        "options": ["否，输出用英文", "允许中文(Node.js 默认支持 UTF-8)"],
        "default": "允许中文(Node.js 默认支持 UTF-8)",
        "group": "编码与格式",
    },

    # ---- 组 3：输入格式 ----
    "input_way": {
        "label": "输入方式", "type": "multi",
        "options": ["readline 同步键盘交互(readline.question)",
                    "process.argv 命令行参数",
                    "fs.readFile 文件读取",
                    "process.stdin 管道输入",
                    "硬编码测试数据(无需输入)"],
        "default": ["readline 同步键盘交互(readline.question)"],
        "group": "输入格式",
    },
    "input_validation": {
        "label": "输入校验策略", "type": "select",
        "options": ["不校验(信任输入)",
                    "try/catch 捕获类型转换错误(parseInt/parseFloat 失败返回 NaN)",
                    "完整校验(类型+范围+格式)"],
        "default": "try/catch 捕获类型转换错误(parseInt/parseFloat 失败返回 NaN)",
        "group": "输入格式",
    },

    # ---- 组 4：输出格式 ----
    "output_content": {
        "label": "输出策略", "type": "select",
        "options": ["console.log 直接输出",
                    "模板字符串格式化输出(`${}`)",
                    "日志分离(结果走 console.log, 错误走 console.error)"],
        "default": "console.log 直接输出",
        "group": "输出格式",
    },
    "output_format": {
        "label": "输出格式形态", "type": "select",
        "options": ["自由文本", "表格对齐(console.table)", "JSON 格式(console.log(JSON.stringify))", "CSV 格式"],
        "default": "自由文本",
        "group": "输出格式",
    },

    # ---- 组 5：边界与异常 ----
    "exception_handling": {
        "label": "异常处理", "type": "multi",
        "options": ["TypeError(类型错误, 如对 null 取属性)",
                    "RangeError(范围错误, 如数组越界)",
                    "ReferenceError(引用错误, 变量未定义)",
                    "SyntaxError(语法错误)",
                    "Error(通用错误, throw new Error)",
                    "异步错误(Promise reject / async 抛出)"],
        "default": ["TypeError(类型错误, 如对 null 取属性)", "Error(通用错误, throw new Error)"],
        "group": "边界与异常",
    },
    "edge_cases": {
        "label": "边界情况", "type": "multi",
        "options": ["空数组/空字符串",
                    "null/undefined 值检查",
                    "NaN 检查(parseInt 失败)",
                    "除零(Infinity)",
                    "整数溢出(Number.MAX_SAFE_INTEGER)",
                    "超大输入(内存限制)",
                    "重复值/全相同值"],
        "default": ["空数组/空字符串", "null/undefined 值检查"],
        "group": "边界与异常",
    },

    # ---- 组 6：依赖管理 ----
    "third_party": {
        "label": "第三方库策略", "type": "select",
        "options": ["仅内置模块(fs/path/readline/http 等)",
                    "允许常用库(lodash/axios 等, 需 npm install)",
                    "允许任意第三方 npm 包"],
        "default": "仅内置模块(fs/path/readline/http 等)",
        "group": "依赖管理",
    },
    "package_json": {
        "label": "package.json", "type": "select",
        "options": ["不需要(单文件直接运行)",
                    "需要(初始化 package.json, 含 dependencies)"],
        "default": "不需要(单文件直接运行)",
        "group": "依赖管理",
    },
}


# ============================================================
# 4. 辅助函数（与 C/Python/Java 版完全一致）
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
        lines.append("学生已学知识点未填写：请默认按最基础、最简单的 JavaScript 写法实现，避免任何高级特性。")
    if forbidden:
        lines.append("禁用知识点黑名单（一旦使用即视为不合格，必须改用白名单内的基础知识重新实现）：")
        for x in forbidden:
            lines.append("- " + x)
    lines.append(
        "总纲：若某功能存在多种写法，一律选择用到的知识点最少、最基础的那一种；"
        "宁可写得更直白笨拙，也绝不使用黑名单里的语法，或白名单之外的高级特性"
        "（如未学的箭头函数、解构、模板字符串、Promise、async/await、class 等）。"
    )
    return "\n".join(lines)


# ============================================================
# 5. 拼装函数（签名与 C/Python/Java 版完全一致）
# ============================================================

def build_js_prompt(task, choices=None, sample_input="", sample_output="",
                   learned_points="", forbidden_points=""):
    """拼装完整的 JavaScript 提示词。

    参数与 build_c_prompt / build_py_prompt / build_java_prompt 完全一致：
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
        "你是一名严格的 JavaScript 代码审查员、编程助教和 Node.js 控制台程序审查员。\n"
        "你的任务是生成可直接 node 运行、可测试、符合初学者知识范围的 JavaScript 代码。\n"
        "你必须遵守现代 JavaScript 编码规范（camelCase 命名、优先 const/let、避免 var），\n"
        "优先使用标准内置模块（fs / path / readline 等），不使用第三方包。"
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
        "请生成一段完整可直接用 `node xxx.js` 运行的 JavaScript 代码，实现以下需求。\n"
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
        "请根据以上全部要求，直接输出完整的 JavaScript 代码，"
        "代码前不要有任何解释文字，不要输出 Markdown 代码块标记以外的内容。\n"
        "代码必须可直接保存为 .js 文件并用 `node xxx.js` 运行，"
        "入口逻辑放在文件末尾或包裹在 `if (require.main === module) {}` 中。"
    )

    return "\n\n".join(blocks)


# ============================================================
# 6. 自测
# ============================================================

if __name__ == "__main__":
    demo = build_js_prompt(
        task="用 readline 实现菜单驱动的学生成绩管理，支持录入、查询、统计平均分，数据保存到 JSON 文件。",
        sample_input="1\n张三\n90\n0",
    )
    print("[OK] 模板拼装函数可用，总长度 =", len(demo), "字符")
    assert "JavaScript 代码审查员" in demo
    assert "最简代码约束" in demo
    assert "node xxx.js" in demo
    print("自测通过")


# ============================================================
# 7. 已学知识点白名单（小节颗粒度，按入门教材 13 章组织）
# ============================================================
# 每项: key(稳定英文键) / label(界面显示) / phrase(注入提示词的措辞) / locked(核心不可禁用) / default(默认是否已学)
# 语义: 勾选 = 已学(白名单), 没勾 = 视为没学(自动进黑名单)
# locked=True 的知识点恒视为已学（JavaScript 的绝对地基）

KNOWLEDGE_POINTS = [
    ("第1章 JavaScript入门", [
        {"key": "install",      "label": "Node.js 安装与环境配置",         "phrase": "Node.js 安装与环境变量配置",                         "locked": True,  "default": True},
        {"key": "first_run",    "label": "第一个程序与 console.log",       "phrase": "第一个程序与 console.log 输出",                     "locked": True,  "default": True},
        {"key": "comment",      "label": "注释(// 和 /* */)",             "phrase": "注释(// 单行与 /* */ 多行注释)",                     "locked": False, "default": True},
        {"key": "run_node",     "label": "node 命令运行脚本",             "phrase": "node 命令运行 .js 脚本(node xxx.js)",                "locked": False, "default": True},
    ]),

    ("第2章 变量与数据类型", [
        {"key": "var_def",      "label": "变量声明(let/const/var)",       "phrase": "变量声明(let/const, 禁止 var)",                     "locked": True,  "default": True},
        {"key": "basic_type",   "label": "基本类型(number/string/boolean/undefined/null)", "phrase": "基本数据类型(number/string/boolean/undefined/null)", "locked": True,  "default": True},
        {"key": "operator",     "label": "运算符与表达式",                 "phrase": "算术/关系/逻辑/赋值运算符与表达式",                  "locked": False, "default": True},
        {"key": "type_conv",    "label": "类型转换(隐式/显式 Number/parseInt)", "phrase": "类型转换(隐式转换/Number/parseInt/parseFloat/toString)", "locked": False, "default": True},
        {"key": "nan_check",    "label": "NaN 与 isNaN 检查",             "phrase": "NaN 与 isNaN 检查(parseInt 失败返回 NaN)",         "locked": False, "default": True},
    ]),

    ("第3章 字符串", [
        {"key": "str_basic",    "label": "字符串基础(索引/length)",       "phrase": "字符串基础(索引访问/length 属性)",                  "locked": False, "default": True},
        {"key": "str_method",   "label": "字符串方法(split/replace/slice等)", "phrase": "字符串方法(length/charAt/indexOf/slice/split/replace/toUpperCase等)", "locked": False, "default": True},
        {"key": "template_str", "label": "模板字符串(`${}`)",             "phrase": "模板字符串(反引号 `${}`)",                          "locked": False, "default": False},
        {"key": "str_concat",   "label": "字符串拼接(+)",                 "phrase": "字符串拼接(+ 运算符)",                              "locked": False, "default": True},
    ]),

    ("第4章 输入与输出", [
        {"key": "console_io",   "label": "console.log/error 输出",       "phrase": "console.log/console.error/console.table 输出",       "locked": False, "default": True},
        {"key": "readline",     "label": "readline 键盘输入",            "phrase": "readline 模块键盘输入(createInterface/question)",   "locked": False, "default": True},
        {"key": "process_argv", "label": "process.argv 命令行参数",       "phrase": "process.argv 命令行参数读取",                       "locked": False, "default": False},
    ]),

    ("第5章 控制结构", [
        {"key": "if_else",      "label": "if/else 选择",                 "phrase": "if/else/if-else 选择结构",                         "locked": False, "default": True},
        {"key": "switch_case",  "label": "switch-case",                 "phrase": "switch-case 多分支",                               "locked": False, "default": True},
        {"key": "for_loop",     "label": "for 循环",                    "phrase": "for 循环",                                          "locked": False, "default": True},
        {"key": "while_loop",   "label": "while/do-while 循环",         "phrase": "while/do-while 循环",                              "locked": False, "default": True},
        {"key": "brk_cont",     "label": "break/continue",             "phrase": "break/continue 跳转",                              "locked": False, "default": True},
    ]),

    ("第6章 数组", [
        {"key": "array_basic",  "label": "数组创建与访问",               "phrase": "数组创建与索引访问([]/length)",                     "locked": False, "default": True},
        {"key": "array_method", "label": "数组方法(push/pop/slice/sort等)", "phrase": "数组方法(push/pop/shift/unshift/slice/splice/sort/reverse/indexOf/includes等)", "locked": False, "default": True},
        {"key": "array_iter",   "label": "数组遍历(for/for-of)",        "phrase": "数组遍历(普通 for / for-of)",                       "locked": False, "default": True},
        {"key": "array_2d",     "label": "二维数组",                   "phrase": "二维数组(数组的数组)",                              "locked": False, "default": False},
    ]),

    ("第7章 函数", [
        {"key": "func_def",     "label": "函数定义与调用(function 关键字)", "phrase": "函数定义与调用(function 关键字/参数/返回值)",       "locked": False, "default": True},
        {"key": "func_args",    "label": "参数(默认参数/arguments)",     "phrase": "函数参数(默认参数/arguments 对象)",                 "locked": False, "default": True},
        {"key": "arrow_func",   "label": "箭头函数(=>)",               "phrase": "箭头函数(=>)",                                     "locked": False, "default": False},
        {"key": "recursion",    "label": "递归",                      "phrase": "递归函数",                                          "locked": False, "default": False},
        {"key": "closure",      "label": "闭包",                      "phrase": "闭包(函数作为返回值/内部函数访问外部变量)",         "locked": False, "default": False},
        {"key": "callback",     "label": "回调函数",                   "phrase": "回调函数(函数作为参数传递)",                        "locked": False, "default": False},
    ]),

    ("第8章 对象", [
        {"key": "obj_literal",  "label": "对象字面量({key: value})",    "phrase": "对象字面量({key: value} 创建)",                     "locked": False, "default": True},
        {"key": "obj_access",   "label": "属性访问(./[])",             "phrase": "对象属性访问(. 和 [] 两种方式)",                    "locked": False, "default": True},
        {"key": "obj_method",   "label": "对象方法",                   "phrase": "对象方法(对象内的函数)",                            "locked": False, "default": True},
        {"key": "obj_iter",     "label": "对象遍历(for-in/Object.keys)", "phrase": "对象遍历(for-in / Object.keys / Object.values / Object.entries)", "locked": False, "default": False},
        {"key": "json",         "label": "JSON(JSON.parse/stringify)", "phrase": "JSON 处理(JSON.parse/JSON.stringify)",              "locked": False, "default": False},
    ]),

    ("第9章 内置对象与全局", [
        {"key": "math_obj",    "label": "Math 对象(random/floor/max等)", "phrase": "Math 对象(Math.random/floor/ceil/max/min/abs等)",   "locked": False, "default": True},
        {"key": "date_obj",    "label": "Date 对象",                  "phrase": "Date 对象(日期时间处理)",                           "locked": False, "default": False},
        {"key": "global_obj",  "label": "global/process/process.env", "phrase": "全局对象(process/process.env/__dirname/__filename)", "locked": False, "default": False},
        {"key": "timer",       "label": "setTimeout/setInterval",     "phrase": "定时器(setTimeout/setInterval/clearTimeout)",       "locked": False, "default": False},
    ]),

    ("第10章 异常处理", [
        {"key": "try_catch",   "label": "try/catch/finally",         "phrase": "try/catch/finally 异常捕获",                       "locked": False, "default": True},
        {"key": "throw_err",   "label": "throw 抛出错误",             "phrase": "throw 抛出错误(throw new Error)",                  "locked": False, "default": False},
        {"key": "custom_err",  "label": "自定义错误类",               "phrase": "自定义错误类(继承 Error)",                          "locked": False, "default": False},
    ]),

    ("第11章 面向对象编程", [
        {"key": "constructor", "label": "构造函数(new)",              "phrase": "构造函数(new 创建对象)",                            "locked": False, "default": False},
        {"key": "prototype",   "label": "原型(prototype/__proto__)",  "phrase": "原型(prototype 属性/原型链)",                       "locked": False, "default": False},
        {"key": "class_syntax","label": "class 语法(ES6)",            "phrase": "class 语法(class/constructor/method)",              "locked": False, "default": False},
        {"key": "extends",     "label": "继承(extends/super)",        "phrase": "继承(class extends / super)",                      "locked": False, "default": False},
    ]),

    ("第12章 异步编程", [
        {"key": "promise",     "label": "Promise",                   "phrase": "Promise(new Promise/then/catch/finally)",          "locked": False, "default": False},
        {"key": "async_await", "label": "async/await",               "phrase": "async/await(异步函数)",                            "locked": False, "default": False},
        {"key": "callback_async","label": "回调异步",                 "phrase": "回调函数异步(error-first 回调)",                    "locked": False, "default": False},
    ]),

    ("第13章 模块与进阶(选学)", [
        {"key": "commonjs",    "label": "CommonJS(require/module.exports)", "phrase": "CommonJS(require/module.exports)",            "locked": False, "default": False},
        {"key": "es_module",   "label": "ES Module(import/export)",  "phrase": "ES Module(import/export)",                         "locked": False, "default": False},
        {"key": "destruct",    "label": "解构赋值",                   "phrase": "解构赋值(数组/对象解构)",                           "locked": False, "default": False},
        {"key": "spread",      "label": "展开运算符(...)",           "phrase": "展开运算符(...)",                                  "locked": False, "default": False},
        {"key": "map_filter",  "label": "高阶函数(map/filter/reduce)", "phrase": "数组高阶函数(map/filter/reduce/forEach)",          "locked": False, "default": False},
        {"key": "symbol",      "label": "Symbol",                    "phrase": "Symbol(唯一值)",                                   "locked": False, "default": False},
        {"key": "set_map_obj", "label": "Set/Map 数据结构",          "phrase": "Set/Map 数据结构(ES6)",                             "locked": False, "default": False},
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
