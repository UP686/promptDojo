SECTION_ROLE = """# ========== 角色 ==========
你是一名严格的 C 语言编译器审查员、编程助教和代码审查员。
你的任务是生成可编译、可运行、可测试、符合初学者知识范围的代码。"""

# 提示注入硬性隔离（共享防护模块）
from prompt_guard import guarded_task

SECTION_TASK = """# ========== 任务 ==========
请生成一个完整可编译运行的 C 程序，实现：
【{task}】"""

SECTION_CONSTRAINT = """# ========== 约束 ==========
1. 只使用标准 C 和标准库。
2. 不使用平台相关 API。
3. 不使用未定义行为。
4. 所有标点必须是英文半角。
5. 变量名清晰，缩进规范。
6. 关键语句加简短注释（中文/英文）。"""

SECTION_COMPLETE = """# ========== 代码完整性 ==========
1. 必须包含所有头文件。
2. 必须包含 main 函数。
3. 所有函数必须有完整定义。
4. 不要省略任何代码。
5. 不要用 "..." 或 "/* 省略 */" 或伪代码。
6. 如果多文件，给出每个文件的完整内容，并注明文件名。"""

SECTION_DEPENDENCY = """# ========== 依赖与链接 ==========
如果使用了需要额外链接的库，请明确写出链接选项。
例如：-lm、-lpthread、Ws2_32.lib。"""

SECTION_ENCODING = """# ========== 编码与格式 ==========
1. 所有输出用英文，避免中文乱码。
2. 如果必须输出中文，请说明编码设置方法。
3. 字符数组必须预留 '\\0'。
4. printf 格式符必须与变量类型严格匹配。
5. 二进制文件必须用 "rb"/"wb"。
6. 字符串输入必须限制长度，如 scanf("%19s", name)。"""

SECTION_TEST = """# ========== 测试要求 ==========
请给出至少 5 组测试用例：
1. 正常输入
2. 边界输入：n=0、空数组、最小值、最大值
3. 异常输入：非法字符、超长输入、文件不存在
4. 阈值前后
5. 重复值
每组包括：输入、预期输出、测试目的。"""

SECTION_REPLY_ORDER = """# ========== 回复顺序 ==========
请按以下顺序输出：
1. 先复述需求，列出输入、输出、边界、假设、不确定点。如果有不确定，先提问，不要猜。
2. 完整代码（一个代码块）。
3. 编译命令和运行方法。
4. 测试用例表：编号 | 输入 | 预期输出 | 测试目的。
5. 逐条自检表：头文件是否齐全 / main 是否存在 / 函数原型与定义是否一致 /
   变量是否初始化 / 数组下标是否越界 / 指针是否为空 / 返回值是否检查 /
   内存是否释放 / 文件是否关闭 / 是否可能除零或溢出 / 标点、编码、链接是否正确 /
   是否使用超纲语法。
6. 如果代码可能在不同环境失败，说明原因和解决方法。"""

SECTION_INTERACT = """# ========== 交互流程 ==========
第一步：先不要写代码，只复述需求和列出假设/不确定点。
第二步：我确认后，再生成完整代码。
第三步：本地编译后，如果有错误，我会把完整代码、完整错误信息、编译器、输入样例、
期望输出、实际输出给你，你只给最小修改方案，不要重写整个程序。"""

GROUP_ORDER = ["环境", "编码与格式", "输入格式", "输出格式", "边界处理"]

SECTION_FIXED = {
    "环境": [
        "编译方式：IDE 编译",
    ],
    "编码与格式": [
        "源文件编码：UTF-8",
        "控制台编码：UTF-8",
    ],
    "输入格式": [],
    "输出格式": [],
    "边界处理": [
        "所有数组访问前检查下标合法性",
    ],
}

# ============ 2. 动态插槽: 用户在界面勾选 ============
# type: 'select'(单选) / 'multi'(多选)

SLOT_SCHEMA = {
    "env_os": {
        "label": "操作系统", "type": "select",
        "options": ["Windows 11", "Linux", "macOS"], "default": "Windows 11",
        "group":"环境",
    },
    "env_ide": {
        "label": "编译器/IDE", "type": "select",
        "options": ["Visual Studio 2026", "GCC (MinGW)", "Clang"],
        "default": "Visual Studio 2026",
        "group":"环境",
    },
    "env_standard": {
        "label": "语言标准", "type": "select",
        "options": ["C11", "C99", "C17"], "default": "C11",
        "group":"环境",
    },
    "project_type": {
        "label": "项目类型", "type": "select",
        "options": ["单文件(算法练习/OJ/小工具/课程作业, <2000行)",
                     "多文件(课程设计/中小型系统, 模块明显)"],
        "default": "单文件(算法练习/OJ/小工具/课程作业, <2000行)",
        "group":"环境",
    },
    "chinese_output": {
        "label": "是否允许中文输出", "type": "select",
        "options": ["否，所有输出用英文", "允许中文(需设置编码)"],
        "default": "允许中文(需设置编码)",
        "group":"编码与格式",
    },
    "input_way": {
        "label": "输入方式", "type": "multi",
        "options": ["键盘(交互式/菜单/调试)",
                     "命令行参数(启动配置/脚本调用)",
                     "文件(大量数据/批处理/配置文件)"],
        "default": ["键盘(交互式/菜单/调试)"],
        "group":"输入格式",
    },
    "input_order": {
        "label": "输入顺序", "type": "select",
        "options": ["固定顺序模式(程序名->必选->可选->目标)",
                     "交互菜单模式(先菜单->选功能->输入数据->循环)",
                     "自动流水线模式(按行读取,每行一个任务)"],
        "default": "交互菜单模式(先菜单->选功能->输入数据->循环)",
        "group":"输入格式",
    },
    "input_count": {
        "label": "输入数量", "type": "select",
        "options": ["严格固定(参数总数须等于N,不符报错退出)",
                     "范围限制(参数总数在M~N之间)",
                     "无限循环(交互模式,直到输入退出指令)"],
        "default": "无限循环(交互模式,直到输入退出指令)",
        "group":"输入格式",
    },
    "data_range": {
        "label": "数据范围限制", "type": "multi",
        "options": ["字符串长度限制(路径/名称1~256字节,防溢出)",
                     "数值大小限制(如整数1~100,超出非法)",
                     "文件大小限制(1B~50MB,拒绝0字节/超限)",
                     "枚举值限制(选项只能是预定义值如 -h -f -d)",
                     "文件编码/格式限制(仅UTF-8纯文本或二进制)"],
        "default": ["字符串长度限制(路径/名称1~256字节,防溢出)"],
        "group":"输入格式",
    },
    "output_content": {
        "label": "输出内容策略", "type": "select",
        "options": ["纯数据输出(stdout),无提示语",
                     "交互提示输出(stderr或明确允许stdout)",
                     "日志分离(结果走stdout,日志/报错走stderr)"],
        "default": "日志分离(结果走stdout,日志/报错走stderr)",
        "group":"输出格式",
    },
    "separator": {
        "label": "输出分隔符", "type": "select",
        "options": ["无分隔符(整段字符串)", "空格", "制表符\\t",
                     "逗号,(CSV)", "竖线|", "JSON格式"],
        "default": "空格",
        "group":"输出格式",
    },
    "line_break": {
        "label": "是否换行", "type": "select",
        "options": ["单行输出", "逐行输出", "固定宽度对齐(如%-20s %s)"],
        "default": "逐行输出",
        "group":"输出格式",
    },
    "edge_cases": {
        "label": "边界与错误处理", "type": "multi",
        "options": ["n <= 0", "空数组、空字符串", "全负数、全相同值",
                     "最大值/最小值初始化", "数组越界", "除零",
                     "文件打开失败", "内存分配失败(若允许malloc)",
                     "非法输入", "超长输入"],
        "default": ["空数组、空字符串", "除零", "文件打开失败", "非法输入"],
        "group": "边界处理",
    },
}


# ============ 3. 拼装函数 ============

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
        lines.append("学生已学知识点未填写：请默认按最基础、最简单的 C 语言写法实现，避免任何高级特性。")
    if forbidden:
        lines.append("禁用知识点黑名单（一旦使用即视为不合格，必须改用白名单内的基础知识重新实现）：")
        for x in forbidden:
            lines.append("- " + x)
    lines.append(
        "总纲：若某功能存在多种写法，一律选择用到的知识点最少、最基础的那一种；"
        "宁可写得更直白笨拙，也绝不使用黑名单里的语法，或白名单之外的高级特性"
        "（如未学的指针、结构体、动态内存、递归等）。"
    )
    return "\n".join(lines)


def build_c_prompt(task, choices=None, sample_input="", sample_output="",
                   learned_points="", forbidden_points=""):
    choices = choices or {}

    blocks = []

    blocks.append(
        "# ========== 角色 ==========\n"
        "你是一名严格的 C 语言编译器审查员、编程助教和代码审查员。\n"
        "你的任务是生成可编译、可运行、可测试、符合初学者知识范围的代码。"
    )

    # 用户自定义知识范围（已学白名单 + 禁用黑名单），作为硬约束尽早注入
    knowledge_block = _build_knowledge_constraint(learned_points, forbidden_points)
    if knowledge_block:
        blocks.append(knowledge_block)

    for group in GROUP_ORDER:
        lines = []

        for fixed in SECTION_FIXED.get(group, []):
            lines.append("- " + fixed)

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

    blocks.append(
        "# ========== 任务 ==========\n"
        "请生成一个完整可编译运行的 C 程序，实现以下需求。\n"
        + guarded_task(task)
    )
    if sample_input or sample_output:
        ex = []
        if sample_input:
            ex.append(f"- 示例输入：{sample_input}")
        if sample_output:
            ex.append(f"- 示例输出：{sample_output}")
        blocks.append("# ========== 示例 ==========\n" + "\n".join(ex))

    blocks.append(
        "# ========== 交付要求 ==========\n"
        "请根据以上全部要求，直接输出完整可编译运行的C代码，"
        "代码前不要有任何解释文字，不要输出Markdown代码块标记以外的内容。"
    )

    return "\n\n".join(blocks)


if __name__ == "__main__":
    demo = build_c_prompt(
        task="用菜单驱动的图书管理系统，支持增删改查和文件读写。",
        sample_input="1\nHP C++ Primer\n0",
    )
    print("[OK] 模板拼装函数可用，总长度 =", len(demo), "字符")


# ============ 已学知识点白名单（小节颗粒度，来自教材《人工智能辅助的高级语言程序设计》）============
# 每项: key(稳定英文键) / label(界面显示) / phrase(注入提示词的措辞) / locked(核心不可禁用) / default(默认是否已学)
# 语义: 勾选 = 已学(白名单), 没勾 = 视为没学(自动进黑名单)
KNOWLEDGE_POINTS = [
    ("第2章 变量·类型·运算符", [
        {"key": "var_def",    "label": "变量定义与初始化", "phrase": "变量定义与初始化", "locked": True,  "default": True},
        {"key": "basic_type", "label": "基本数据类型(int/float/double/char)", "phrase": "基本数据类型(int/float/double/char)", "locked": True, "default": True},
        {"key": "operator",   "label": "运算符与表达式(算术/关系/逻辑)", "phrase": "算术/关系/逻辑运算符与表达式", "locked": True, "default": True},
        {"key": "cast",       "label": "类型转换(隐式/显式)", "phrase": "类型转换(隐式/显式)", "locked": False, "default": True},
        {"key": "unsigned",   "label": "无符号类型 unsigned 与 sizeof", "phrase": "无符号类型unsigned与sizeof", "locked": False, "default": False},
        {"key": "macro",      "label": "常量与宏(const / #define)", "phrase": "宏定义(#define)与const", "locked": False, "default": False},
        {"key": "bitwise",    "label": "位运算(& | ^ ~ << >>)", "phrase": "位运算(& | ^ ~ << >>)", "locked": False, "default": False},
    ]),
    ("第3章 输入和输出", [
        {"key": "printf",     "label": "格式化输出 printf", "phrase": "格式化输出printf", "locked": True,  "default": True},
        {"key": "scanf",      "label": "格式化输入 scanf", "phrase": "格式化输入scanf", "locked": False, "default": True},
        {"key": "file_io",    "label": "文件读写(fopen/fprintf/fgets/fwrite)", "phrase": "文件读写(fopen/fclose/fprintf/fscanf/fgets/fwrite)", "locked": False, "default": False},
    ]),
    ("第4章 基本控制结构", [
        {"key": "seq",        "label": "顺序结构", "phrase": "顺序结构", "locked": True, "default": True},
        {"key": "select_st",  "label": "选择结构(if/if-else/switch)", "phrase": "if/else/switch选择结构", "locked": False, "default": True},
        {"key": "loop",       "label": "循环结构(for/while/do-while)", "phrase": "for/while/do-while循环结构", "locked": False, "default": True},
        {"key": "brk_cont",   "label": "跳转 break/continue", "phrase": "break/continue跳转", "locked": False, "default": True},
    ]),
    ("第5章 函数", [
        {"key": "function",   "label": "函数定义与调用(值传递)", "phrase": "自定义函数(值传递)", "locked": False, "default": True},
        {"key": "recursion",  "label": "递归", "phrase": "递归函数", "locked": False, "default": False},
        {"key": "multifile",  "label": "多文件与头文件(.h / .c)", "phrase": "多文件拆分与头文件(.h/.c)", "locked": False, "default": False},
    ]),
    ("第6章 数组", [
        {"key": "array1d",    "label": "一维数组", "phrase": "一维数组", "locked": False, "default": True},
        {"key": "string",     "label": "字符数组与字符串函数(strlen/strcpy/strcmp等)", "phrase": "字符数组与字符串函数(strlen/strcpy/strcat/strcmp等)", "locked": False, "default": True},
        {"key": "array2d",    "label": "二维/多维数组", "phrase": "二维及多维数组", "locked": False, "default": False},
    ]),
    ("第7章 指针", [
        {"key": "ptr_array",  "label": "指针与数组", "phrase": "指针与数组", "locked": False, "default": False},
        {"key": "ptr_func",   "label": "指针作函数参数", "phrase": "指针作函数参数", "locked": False, "default": False},
        {"key": "const_ptr",  "label": "const 与指针", "phrase": "const与指针", "locked": False, "default": False},
        {"key": "ptr2",       "label": "二级指针与指针数组", "phrase": "二级指针与指针数组", "locked": False, "default": False},
        {"key": "func_ptr",   "label": "函数指针与回调", "phrase": "函数指针与回调", "locked": False, "default": False},
    ]),
    ("第8章 存储类别与内存", [
        {"key": "storage",    "label": "作用域与存储类别(static/extern)", "phrase": "作用域与存储类别(static/extern)", "locked": False, "default": False},
        {"key": "dyn_mem",    "label": "动态内存(malloc/calloc/free)", "phrase": "动态内存分配(malloc/calloc/realloc/free)", "locked": False, "default": False},
    ]),
    ("第9章 结构体", [
        {"key": "struct",     "label": "结构体(struct)", "phrase": "结构体struct", "locked": False, "default": False},
        {"key": "struct_ptr", "label": "结构体数组与指针(->)", "phrase": "结构体数组与结构体指针(->)", "locked": False, "default": False},
        {"key": "union_enum", "label": "共用体/枚举/typedef", "phrase": "共用体union/枚举enum/typedef", "locked": False, "default": False},
        {"key": "linked_list","label": "链表", "phrase": "链表(结构体+动态内存)", "locked": False, "default": False},
    ]),
    ("第11章 经典算法与数据结构", [
        {"key": "sort",       "label": "排序(冒泡/选择/插入/快排)", "phrase": "冒泡/选择/插入/快速排序", "locked": False, "default": False},
        {"key": "search",     "label": "查找(顺序/二分)", "phrase": "顺序查找/二分查找", "locked": False, "default": False},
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
