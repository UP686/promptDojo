# -*- coding: utf-8 -*-
"""
java_template_prompt.py
=======================
Java 语言提示词模板框架，结构完全对标 c_prompt_template.py / py_prompt_template.py。

核心组件：
  1. 固定段落 SECTION_*     —— 角色/任务/约束/完整性/依赖/编码/测试/回复顺序/交互流程
  2. 固定约束 SECTION_FIXED  —— 按 group 组织的硬约束
  3. 动态插槽 SLOT_SCHEMA    —— 用户勾选的约束项（5 组 13 个插槽）
  4. 知识点白名单 KNOWLEDGE_POINTS —— 按教材 13 章组织，约 45 个知识点
  5. 拼装函数 build_java_prompt()  —— 把上面所有东西拼成完整提示词

Java 的关键特性（与 C/Python 的差异）：
  - 编译+解释型：先 javac 编译成 .class，再 java 运行（两步）
  - 一切在类中，main 方法是入口：public static void main(String[] args)
  - 驼峰命名（camelCase），类名首字母大写（PascalCase）
  - 强类型，基本类型 + 包装类
  - 自动垃圾回收（GC），无需手动释放内存
  - 异常分为 checked（必须处理）和 unchecked（运行时异常）
  - 集合框架：List / Map / Set
"""

# ============================================================
# 1. 固定段落（对应 C/Python 版的 SECTION_*）
# ============================================================

SECTION_ROLE = """# ========== 角色 ==========
你是一名严格的 Java 编译器审查员、编程助教和代码审查员。
你的任务是生成可编译、可运行、可测试、符合初学者知识范围的 Java 代码。
你必须遵守 Java 编码规范（驼峰命名、类名首字母大写），优先使用标准库。"""

# 提示注入硬性隔离（共享防护模块）
from prompt_guard import guarded_task

SECTION_TASK = """# ========== 任务 ==========
请生成一个完整可编译运行的 Java 程序，实现：
【{task}】"""

SECTION_CONSTRAINT = """# ========== 约束 ==========
1. 只使用 Java 标准库（java.lang / java.util / java.io 等），不使用第三方库。
2. 所有代码必须在类中，必须包含 public static void main(String[] args) 入口。
3. 不使用反射、动态代理等高级特性。
4. 不使用未学习的高级特性（由知识范围约束决定）。
5. 变量名、方法名遵循驼峰命名（camelCase），类名首字母大写（PascalCase）。
6. 常量使用全大写加下划线（UPPER_SNAKE_CASE）。
7. 关键语句加简短注释（中文/英文）。
8. 所有标点使用英文半角。"""

SECTION_COMPLETE = """# ========== 代码完整性 ==========
1. 必须包含 public class 类声明，类名与文件名一致。
2. 必须包含 public static void main(String[] args) 入口方法。
3. 所有方法必须有完整定义，不要省略。
4. 不要用 "..." 或 "// 省略" 或伪代码。
5. 如果多文件，给出每个文件的完整内容，并注明文件名。
6. 一个 .java 文件只能有一个 public 类。"""

SECTION_DEPENDENCY = """# ========== 依赖管理 ==========
Java 标准库无需额外依赖。
如果使用了第三方库（仅在用户允许时），请明确写出：
1. Maven 依赖坐标（groupId:artifactId:version）
2. 或 Gradle 依赖行
如果仅使用标准库，请说明"无需额外依赖"。"""

SECTION_ENCODING = """# ========== 编码与格式 ==========
1. 源文件编码：UTF-8。
2. 输出使用 System.out.println 或 System.out.printf。
3. 字符串拼接少量用 +，大量用 StringBuilder。
4. 不要使用 C 语言的 printf 风格（除非用 System.out.printf）。
5. 控制台中文输出无需额外编码设置（Java 默认支持 Unicode）。
6. 文件读写注意字符编码，建议用 InputStreamReader/OutputStreamWriter 指定 UTF-8。"""

SECTION_TEST = """# ========== 测试要求 ==========
请给出至少 5 组测试用例：
1. 正常输入
2. 边界输入：空数组、空字符串、null、最小值、最大值
3. 异常输入：类型不匹配、非法值、文件不存在
4. 阈值前后
5. 重复值
每组包括：输入、预期输出、测试目的。"""

SECTION_REPLY_ORDER = """# ========== 回复顺序 ==========
请按以下顺序输出：
1. 先复述需求，列出输入、输出、边界、假设、不确定点。如果有不确定，先提问，不要猜。
2. 完整代码（一个代码块）。
3. 编译命令和运行方法（如 javac xxx.java && java xxx）。
4. 测试用例表：编号 | 输入 | 预期输出 | 测试目的。
5. 逐条自检表：类声明是否正确 / main 方法是否存在 / 方法签名是否一致 /
   变量是否初始化 / 数组是否越界 / null 值是否检查 / 除零是否防护 /
   异常是否捕获 / 资源是否关闭（Scanner/文件流）/ 类型是否匹配 /
   命名规范是否遵守 / 是否使用超纲语法。
6. 如果代码可能在不同环境失败，说明原因和解决方法。"""

SECTION_INTERACT = """# ========== 交互流程 ==========
第一步：先不要写代码，只复述需求和列出假设/不确定点。
第二步：我确认后，再生成完整代码。
第三步：本地编译运行后，如果有错误，我会把完整代码、完整错误信息、
       JDK 版本、输入样例、期望输出、实际输出给你，你只给最小修改方案，
       不要重写整个程序。"""

SECTION_SIMPLE_CODE = """# ========== 最简代码约束（硬性） ==========
1. 代码力求最简：能用基础语法实现的不用高级特性，能用 3 行解决的不用 10 行。
2. 不使用 Lambda 表达式、Stream API、方法引用，除非用户明确已学。
3. 不使用泛型（<>），除非用户明确已学。
4. 不使用增强 for 循环（for-each），除非用户明确已学（可用普通 for 循环替代）。
5. 不使用三元运算符（?:），除非逻辑确实简单。
6. 不使用 try-with-resources，除非用户明确已学（可用 try-finally 替代）。
7. 循环和条件判断用最直白的 if/for/while，不用任何语法糖。
8. 宁可代码长一点、笨一点，也要保证初学者能逐行看懂每一步在干什么。"""


# ============================================================
# 2. 分组顺序 + 固定约束
# ============================================================

GROUP_ORDER = ["环境", "编码与格式", "输入格式", "输出格式", "边界处理"]

SECTION_FIXED = {
    "环境": [
        "编译运行方式：javac 编译 + java 运行",
    ],
    "编码与格式": [
        "源文件编码：UTF-8",
        "命名规范：驼峰命名(camelCase)，类名首字母大写(PascalCase)",
    ],
    "输入格式": [],
    "输出格式": [],
    "边界处理": [
        "所有数组访问前检查下标合法性",
        "所有对象调用前检查是否为 null",
    ],
}


# ============================================================
# 3. 动态插槽: 用户在界面勾选（5 组 13 个插槽）
# ============================================================
# type: 'select'(单选) / 'multi'(多选)

SLOT_SCHEMA = {
    # ---- 组 1：环境 ----
    "java_version": {
        "label": "JDK 版本", "type": "select",
        "options": ["JDK 8", "JDK 11", "JDK 17", "JDK 21"],
        "default": "JDK 8",
        "group": "环境",
    },
    "java_ide": {
        "label": "IDE/运行环境", "type": "select",
        "options": ["IntelliJ IDEA", "Eclipse", "VS Code", "命令行(javac/java)"],
        "default": "命令行(javac/java)",
        "group": "环境",
    },
    "project_type": {
        "label": "项目类型", "type": "select",
        "options": ["单文件(算法练习/OJ/课程作业, 一个public类)",
                     "多文件(课程设计/中型项目, 多个类)"],
        "default": "单文件(算法练习/OJ/课程作业, 一个public类)",
        "group": "环境",
    },
    "build_tool": {
        "label": "构建工具", "type": "select",
        "options": ["不用(直接 javac 编译)", "Maven", "Gradle"],
        "default": "不用(直接 javac 编译)",
        "group": "环境",
    },

    # ---- 组 2：编码与格式 ----
    "naming": {
        "label": "命名规范", "type": "select",
        "options": ["严格遵守驼峰命名(类名PascalCase/方法变量camelCase)", "基本规范即可"],
        "default": "严格遵守驼峰命名(类名PascalCase/方法变量camelCase)",
        "group": "编码与格式",
    },
    "generics": {
        "label": "泛型使用", "type": "select",
        "options": ["不使用泛型(用Object+强制转换)", "允许简单泛型(ArrayList<String>)", "完整泛型(自定义泛型类/方法)"],
        "default": "允许简单泛型(ArrayList<String>)",
        "group": "编码与格式",
    },
    "chinese_output": {
        "label": "中文输出", "type": "select",
        "options": ["否，输出用英文", "允许中文(Java 默认支持 Unicode)"],
        "default": "允许中文(Java 默认支持 Unicode)",
        "group": "编码与格式",
    },

    # ---- 组 3：输入格式 ----
    "input_way": {
        "label": "输入方式", "type": "multi",
        "options": ["Scanner 键盘交互(nextInt/nextLine等)",
                     "命令行参数(args[])",
                     "文件读取(FileReader/BufferedReader)",
                     "BufferedReader 键盘读取"],
        "default": ["Scanner 键盘交互(nextInt/nextLine等)"],
        "group": "输入格式",
    },
    "input_validation": {
        "label": "输入校验策略", "type": "select",
        "options": ["不校验(信任输入)",
                     "try-catch 捕获 InputMismatchException",
                     "完整校验(类型+范围+格式)"],
        "default": "try-catch 捕获 InputMismatchException",
        "group": "输入格式",
    },

    # ---- 组 4：输出格式 ----
    "output_content": {
        "label": "输出策略", "type": "select",
        "options": ["System.out.println 直接输出",
                     "System.out.printf 格式化输出",
                     "日志分离(结果走 stdout, 日志走 stderr)"],
        "default": "System.out.println 直接输出",
        "group": "输出格式",
    },
    "output_format": {
        "label": "输出格式形态", "type": "select",
        "options": ["自由文本", "表格对齐(printf %-20s)",
                     "JSON 格式", "CSV 格式"],
        "default": "自由文本",
        "group": "输出格式",
    },

    # ---- 组 5：边界与异常 ----
    "exception_handling": {
        "label": "异常处理", "type": "multi",
        "options": ["InputMismatchException(输入类型不匹配)",
                     "ArrayIndexOutOfBoundsException(数组越界)",
                     "NullPointerException(空指针)",
                     "ArithmeticException(除零)",
                     "NumberFormatException(数字格式错误)",
                     "IOException(文件/IO异常)"],
        "default": ["InputMismatchException(输入类型不匹配)", "ArithmeticException(除零)"],
        "group": "边界处理",
    },
    "edge_cases": {
        "label": "边界情况", "type": "multi",
        "options": ["空数组/空字符串",
                     "null 值检查",
                     "数组越界",
                     "除零",
                     "整数溢出",
                     "超大输入(内存限制)",
                     "重复值/全相同值"],
        "default": ["空数组/空字符串", "除零"],
        "group": "边界处理",
    },
}


# ============================================================
# 4. 辅助函数（与 C/Python 版完全一致）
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
        lines.append("学生已学知识点未填写：请默认按最基础、最简单的 Java 写法实现，避免任何高级特性。")
    if forbidden:
        lines.append("禁用知识点黑名单（一旦使用即视为不合格，必须改用白名单内的基础知识重新实现）：")
        for x in forbidden:
            lines.append("- " + x)
    lines.append(
        "总纲：若某功能存在多种写法，一律选择用到的知识点最少、最基础的那一种；"
        "宁可写得更直白笨拙，也绝不使用黑名单里的语法，或白名单之外的高级特性"
        "（如未学的面向对象、继承、接口、泛型、集合框架、Lambda 等）。"
    )
    return "\n".join(lines)


# ============================================================
# 5. 拼装函数（签名与 C/Python 版完全一致）
# ============================================================

def build_java_prompt(task, choices=None, sample_input="", sample_output="",
                      learned_points="", forbidden_points=""):
    """拼装完整的 Java 提示词。

    参数与 build_c_prompt / build_py_prompt 完全一致：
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
        "你是一名严格的 Java 编译器审查员、编程助教和代码审查员。\n"
        "你的任务是生成可编译、可运行、可测试、符合初学者知识范围的 Java 代码。\n"
        "你必须遵守 Java 编码规范（驼峰命名、类名首字母大写），优先使用标准库。"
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
        "请生成一个完整可编译运行的 Java 程序，实现以下需求。\n"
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
        "请根据以上全部要求，直接输出完整可编译运行的 Java 代码，"
        "代码前不要有任何解释文字，不要输出 Markdown 代码块标记以外的内容。\n"
        "代码必须包含 public static void main(String[] args) 入口方法，"
        "类名与文件名一致。"
    )

    return "\n\n".join(blocks)


# ============================================================
# 6. 自测
# ============================================================

if __name__ == "__main__":
    demo = build_java_prompt(
        task="用菜单驱动的学生成绩管理系统，支持录入、查询、统计平均分，数据保存到文件。",
        sample_input="1\n张三\n90\n0",
    )
    print("[OK] 模板拼装函数可用，总长度 =", len(demo), "字符")
    assert "Java 编译器审查员" in demo
    assert "最简代码约束" in demo
    assert "main(String[] args)" in demo
    print("自测通过")


# ============================================================
# 7. 已学知识点白名单（小节颗粒度，按入门教材 13 章组织）
# ============================================================
# 每项: key(稳定英文键) / label(界面显示) / phrase(注入提示词的措辞) / locked(核心不可禁用) / default(默认是否已学)
# 语义: 勾选 = 已学(白名单), 没勾 = 视为没学(自动进黑名单)
# locked=True 的知识点恒视为已学（Java 的绝对地基）

KNOWLEDGE_POINTS = [
    ("第1章 Java入门", [
        {"key": "install",      "label": "安装JDK与环境配置",              "phrase": "JDK安装与环境变量配置",                         "locked": True,  "default": True},
        {"key": "first_run",    "label": "第一个程序与main方法",           "phrase": "第一个程序与main方法(public static void main)", "locked": True,  "default": True},
        {"key": "comment",      "label": "注释(// 和 /** */)",            "phrase": "注释(//单行与/** */文档注释)",                  "locked": False, "default": True},
    ]),

    ("第2章 基本数据类型与运算符", [
        {"key": "var_def",      "label": "变量定义与初始化",               "phrase": "变量定义与初始化",                              "locked": True,  "default": True},
        {"key": "basic_type",   "label": "基本类型(int/double/char/boolean)", "phrase": "基本数据类型(int/double/char/boolean)",     "locked": True,  "default": True},
        {"key": "operator",     "label": "运算符与表达式",                 "phrase": "算术/关系/逻辑运算符与表达式",                  "locked": False, "default": True},
        {"key": "type_cast",    "label": "类型转换(自动/强制)",            "phrase": "类型转换(自动/强制转换)",                      "locked": False, "default": True},
        {"key": "wrapper",      "label": "包装类(Integer/Double等)",      "phrase": "包装类(Integer/Double/Boolean等)",             "locked": False, "default": False},
    ]),

    ("第3章 控制结构", [
        {"key": "if_else",      "label": "if/else 选择",                  "phrase": "if/else选择结构",                              "locked": False, "default": True},
        {"key": "switch_case",  "label": "switch-case",                  "phrase": "switch-case多分支",                            "locked": False, "default": True},
        {"key": "for_loop",     "label": "for 循环",                     "phrase": "for循环",                                     "locked": False, "default": True},
        {"key": "while_loop",   "label": "while/do-while 循环",          "phrase": "while/do-while循环",                           "locked": False, "default": True},
        {"key": "brk_cont",     "label": "break/continue",              "phrase": "break/continue跳转",                          "locked": False, "default": True},
    ]),

    ("第4章 数组", [
        {"key": "array1d",      "label": "一维数组",                     "phrase": "一维数组",                                    "locked": False, "default": True},
        {"key": "array2d",      "label": "二维/多维数组",                "phrase": "二维及多维数组",                               "locked": False, "default": False},
        {"key": "arrays_util",  "label": "Arrays工具类(sort/fill/toString)", "phrase": "Arrays工具类(sort/fill/toString/equals等)", "locked": False, "default": False},
    ]),

    ("第5章 字符串", [
        {"key": "string",       "label": "String类(不可变)",            "phrase": "String类(不可变字符串)",                       "locked": False, "default": True},
        {"key": "string_method","label": "字符串方法(length/charAt/substring等)", "phrase": "字符串方法(length/charAt/substring/equals/indexOf等)", "locked": False, "default": True},
        {"key": "stringbuilder","label": "StringBuilder(可变)",         "phrase": "StringBuilder(可变字符串)",                    "locked": False, "default": False},
        {"key": "string_format","label": "String.format 格式化",        "phrase": "String.format格式化",                         "locked": False, "default": False},
    ]),

    ("第6章 方法", [
        {"key": "method_def",   "label": "方法定义与调用",               "phrase": "自定义方法(定义/调用/返回值)",                 "locked": False, "default": True},
        {"key": "method_args",  "label": "参数(值传递/可变参数)",        "phrase": "方法参数(值传递/可变参数varargs)",             "locked": False, "default": True},
        {"key": "overload",     "label": "方法重载(overload)",          "phrase": "方法重载(overload)",                          "locked": False, "default": False},
        {"key": "recursion",    "label": "递归",                       "phrase": "递归方法",                                    "locked": False, "default": False},
    ]),

    ("第7章 类与对象", [
        {"key": "class_basic",  "label": "类与对象(属性/方法/构造方法)", "phrase": "类与对象(属性/方法/构造方法/new实例化)",       "locked": False, "default": False},
        {"key": "encapsulation","label": "封装(private/getter/setter)","phrase": "封装(private/getter/setter)",                 "locked": False, "default": False},
        {"key": "static_kw",    "label": "static 关键字",              "phrase": "static关键字(静态变量/静态方法)",              "locked": False, "default": False},
        {"key": "this_kw",      "label": "this 关键字",                "phrase": "this关键字",                                  "locked": False, "default": False},
    ]),

    ("第8章 继承与多态", [
        {"key": "inheritance",  "label": "继承(extends/super)",        "phrase": "继承(extends/super/method重写)",              "locked": False, "default": False},
        {"key": "polymorphism", "label": "多态(向上转型/动态绑定)",     "phrase": "多态(向上转型/动态绑定)",                      "locked": False, "default": False},
        {"key": "final_kw",     "label": "final 关键字",              "phrase": "final关键字(常量/不可继承/不可重写)",          "locked": False, "default": False},
    ]),

    ("第9章 接口与抽象类", [
        {"key": "interface",    "label": "接口(interface/implements)", "phrase": "接口(interface/implements)",                 "locked": False, "default": False},
        {"key": "abstract_cls", "label": "抽象类(abstract)",           "phrase": "抽象类(abstract class/method)",               "locked": False, "default": False},
    ]),

    ("第10章 异常处理", [
        {"key": "try_catch",    "label": "try/catch/finally",         "phrase": "try/catch/finally异常捕获",                   "locked": False, "default": True},
        {"key": "throws_decl",  "label": "throws 声明",               "phrase": "throws声明异常",                              "locked": False, "default": False},
        {"key": "custom_exc",   "label": "自定义异常类",               "phrase": "自定义异常类(继承Exception/RuntimeException)", "locked": False, "default": False},
    ]),

    ("第11章 集合框架", [
        {"key": "list",         "label": "List(ArrayList/LinkedList)", "phrase": "List(ArrayList/LinkedList)",                 "locked": False, "default": False},
        {"key": "map",          "label": "Map(HashMap)",             "phrase": "Map(HashMap/put/get/keySet等)",               "locked": False, "default": False},
        {"key": "set",          "label": "Set(HashSet)",             "phrase": "Set(HashSet)",                               "locked": False, "default": False},
        {"key": "collections",  "label": "Collections 工具类",        "phrase": "Collections工具类(sort/reverse等)",            "locked": False, "default": False},
    ]),

    ("第12章 文件I/O", [
        {"key": "file_cls",     "label": "File 类",                  "phrase": "File类(文件/目录操作)",                       "locked": False, "default": False},
        {"key": "reader_writer","label": "Reader/Writer(字符流)",     "phrase": "Reader/Writer(FileReader/FileWriter/BufferedReader)", "locked": False, "default": False},
        {"key": "stream_io",    "label": "InputStream/OutputStream(字节流)", "phrase": "InputStream/OutputStream(FileInputStream等)", "locked": False, "default": False},
    ]),

    ("第13章 进阶特性(选学)", [
        {"key": "generic",      "label": "泛型(<T>)",                "phrase": "泛型(<T>泛型类/泛型方法)",                    "locked": False, "default": False},
        {"key": "lambda",       "label": "Lambda 表达式",            "phrase": "Lambda表达式",                                "locked": False, "default": False},
        {"key": "stream_api",   "label": "Stream API",              "phrase": "Stream API(filter/map/collect)",              "locked": False, "default": False},
        {"key": "enum_type",    "label": "枚举(enum)",              "phrase": "枚举类型(enum)",                              "locked": False, "default": False},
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
