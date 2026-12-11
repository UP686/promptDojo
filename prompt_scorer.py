# prompt_scorer.py — 提示词练习场：规则评分引擎 + 练习任务库
#
# 设计原则：
#   1. 零依赖（仅用 re），零 API 调用，毫秒级返回
#   2. 9 个评分维度对齐 c_prompt_template.SLOT_SCHEMA 的 group 结构
#      让"练习"和"工具使用"是同一套语言
#   3. 规则评分 + AI 讲解分层：本模块只做规则评分（确定性、稳定），
#      AI 讲解由 project_classifier.explain_prompt_score() 负责
#   4. 每个维度拆成若干子检查，粒度细到"你提到了 OS 但没提编译器"

import re

# ============ 评分维度定义 ============
# 每个维度包含：
#   key          - 稳定英文键（用于前端引用）
#   label        - 中文显示名
#   why          - 为什么这个维度重要（教学讲解，会展示给用户）
#   weight       - 权重（目前都为 1，后续可调）
#   checks       - 子检查列表，每个子检查有 name + patterns
#                  patterns 是正则字符串列表，命中任意一个即算通过
#                  使用 re.IGNORECASE，中英文混合均可
#   example_good - 好的写法示例（教学用）
#   example_bad  - 差的写法示例（教学用）
#
# 评分规则：
#   每个子检查等权重
#   维度得分 = (命中的子检查数 / 总子检查数) × 10
#   总分 = 各维度得分之和 / (维度数 × 10) × 100
#   状态：full(全部命中) / partial(部分命中) / missing(全部未命中)

SCORING_DIMENSIONS = [
    # 1. 角色定义
    {
        "key": "role",
        "label": "角色定义",
        "why": "告诉 AI 它是谁，能让输出的语气、深度、专业度更精准。"
               "没定义角色的提示词，AI 可能写成教程、写成散文、写成聊天，都不符合你的预期。",
        "weight": 1,
        "checks": [
            {
                "name": "定义了 AI 的身份/角色",
                "patterns": [
                    r"你是.{0,15}(助教|审查员|编译器|专家|老师|工程师|程序员|助手|助教)",
                    r"扮演.{0,10}(助教|审查员|编译器|专家|老师|工程师)",
                    r"作为.{0,10}(助教|审查员|编译器|专家|老师|工程师)",
                    r"你的角色",
                    r"你的身份",
                    r"你是一名",
                    r"请你作为",
                    r"please act as",
                    r"you are (a|an)",
                ],
            },
        ],
        "example_good": "你是一名严格的编程助教，负责按规范审查代码并给出教学讲解。",
        "example_bad": "直接写「写一个冒泡排序」，没定义 AI 是谁",
    },

    # 2. 任务描述
    {
        "key": "task",
        "label": "任务描述",
        "why": "明确的任务动词+具体对象让 AI 知道要做什么。"
               "模糊的任务会导致输出偏离需求，比如「帮我写个代码」AI 不知道写什么。",
        "weight": 1,
        "checks": [
            {
                "name": "包含明确的任务动词",
                "patterns": [
                    r"实现|编写|写一个|写一|完成|生成|制作|做一个|implement|write|create|build",
                ],
            },
            {
                "name": "描述了具体的功能对象",
                "patterns": [
                    r"冒泡排序|选择排序|插入排序|快速排序|归并排序",
                    r"管理系统|计算器|链表|栈|队列|二叉树|贪吃蛇|俄罗斯方块",
                    r"成绩管理|图书管理|学生管理|信息管理",
                    r"猜数字|日历|密码|加密|解密|转换",
                    r"求和|求积|求最大|求最小|平均值|素数|阶乘|斐波那契",
                    r"排序|查找|遍历|插入|删除|修改|查询|录入|统计",
                    r"程序|代码|函数|算法",
                ],
            },
        ],
        "example_good": "请实现一个冒泡排序算法，输入一组整数，输出升序排列结果。",
        "example_bad": "帮我写个代码（没说什么功能）",
    },

    # 3. 知识范围约束
    {
        "key": "knowledge",
        "label": "知识范围约束",
        "why": "限制 AI 使用的语法范围，确保生成的代码学生看得懂。"
               "这是本工具的核心差异化功能——市面上的提示词工具都没有这一层。",
        "weight": 1,
        "checks": [
            {
                "name": "限制了 AI 可用的语法/知识点",
                "patterns": [
                    r"只用|不使用|不要用|禁止|已学|白名单|不允许|避免使用|只能用|仅使用",
                    r"知识范围|不要使用|不可用|尚未学习|还没学|没学过",
                    r"只能使用|限定|范围内",
                ],
            },
        ],
        "example_good": "只用已学过的语法（如变量、循环、数组、函数），不要用超纲的特性。",
        "example_bad": "完全没限制知识范围，AI 可能用超纲语法",
    },

    # 4. 运行环境
    {
        "key": "env",
        "label": "运行环境",
        "why": "指定操作系统、运行工具链、语言版本，避免生成代码在你的环境跑不起来。"
               "不指定环境，AI 可能生成 Linux 专有 API 或用了你环境不支持的语法版本。",
        "weight": 1,
        "checks": [
            {
                "name": "提到操作系统",
                "patterns": [
                    r"windows|win10|win11|linux|ubuntu|macos|mac os|mac|操作系统",
                ],
            },
            {
                "name": "提到运行工具链/IDE",
                "patterns": [
                    r"visual studio|vs2026|vs2022|vs2019|gcc|mingw|clang|dev-?c|codeblocks|code::blocks|编译器|ide",
                    r"python\s*3|解释器|pycharm|vscode|idle|venv|虚拟环境",
                    r"jdk|java\s*\d|javac|jvm|eclipse|intellij|idea|maven|gradle",
                    r"node\.?js|node\s*\d|npm|deno|bun",
                    r"工具链|运行环境|开发环境",
                ],
            },
            {
                "name": "提到语言版本/标准",
                "patterns": [
                    r"c11|c99|c89|c17|c23|c标准|语言标准|ansi c|标准c",
                    r"python\s*3\.\d+|py3|python版本",
                    r"java\s*\d|jdk\s*\d|java版本",
                    r"es6|es2015|es2016|es2020|ecma|es模块|commonjs|js版本",
                    r"版本|标准",
                ],
            },
        ],
        "example_good": "运行环境：Windows 11，使用对应语言的稳定版本和官方工具链。",
        "example_bad": "没说环境，AI 可能生成你环境跑不起来的代码",
    },

    # 5. 编码与格式
    {
        "key": "encoding",
        "label": "编码与格式",
        "why": "避免中文乱码、格式符错误、字符数组溢出等常见坑。"
               "编码问题是大一学生最常遇到的「代码能跑但输出乱码」的元凶。",
        "weight": 1,
        "checks": [
            {
                "name": "提到编码或输出语言",
                "patterns": [
                    r"utf-?8|gbk|gb2312|编码|英文输出|中文输出|避免乱码|encoding|ascii",
                    r"输出用英文|输出用中文|控制台编码",
                ],
            },
            {
                "name": "提到代码风格规范",
                "patterns": [
                    r"缩进|注释|命名|规范|风格|变量名清晰|code style|indent",
                    r"英文半角|标点|格式符",
                ],
            },
        ],
        "example_good": "所有输出用英文避免乱码，关键语句加注释，变量名清晰，缩进规范。",
        "example_bad": "没提编码，运行时可能满屏乱码",
    },

    # 6. 输入方式
    {
        "key": "input",
        "label": "输入方式",
        "why": "说清数据从哪来、什么格式，AI 才能写出正确的输入逻辑。"
               "不指定输入，AI 可能用命令行参数而你老师要求 scanf。",
        "weight": 1,
        "checks": [
            {
                "name": "提到输入来源",
                "patterns": [
                    r"键盘|scanf|命令行参数|文件输入|读取文件|argv|stdin|标准输入|交互",
                    r"从文件|从键盘|用户输入",
                    r"input\s*\(|sys\.argv|raw_input|readline",
                    r"scanner|nextint|nextline|system\.in",
                    r"process\.argv|prompt|fs\.read",
                ],
            },
            {
                "name": "提到输入格式/顺序",
                "patterns": [
                    r"输入顺序|输入格式|固定顺序|菜单|每行一个|先输入|input format",
                    r"交互菜单|自动流水线|按行读取",
                ],
            },
        ],
        "example_good": "输入方式：键盘交互式，先输入整数 n，再输入 n 个整数。",
        "example_bad": "没说输入，AI 可能用命令行参数而你老师要求 scanf",
    },

    # 7. 输出格式
    {
        "key": "output",
        "label": "输出格式",
        "why": "说清输出长什么样，避免 AI 加一堆废话提示语或格式不对。"
               "不指定输出，AI 可能加「请输入...」「结果是...」等你不想要的提示语。",
        "weight": 1,
        "checks": [
            {
                "name": "提到输出方式/内容",
                "patterns": [
                    r"printf|输出到|stdout|打印|显示|屏幕|output|print|cout",
                    r"输出结果|输出内容",
                    r"console\.log|println|system\.out|f-string|模板字符串",
                ],
            },
            {
                "name": "提到输出格式细节",
                "patterns": [
                    r"分隔符|换行|格式|对齐|csv|json|空格分隔|逗号|output format|每行",
                    r"单行输出|逐行输出|固定宽度",
                ],
            },
        ],
        "example_good": "输出到屏幕，每个数用空格分隔，末尾换行。",
        "example_bad": "没说输出格式，AI 可能加一堆「请输入...」的提示语",
    },

    # 8. 边界与异常处理
    {
        "key": "edge_case",
        "label": "边界与异常处理",
        "why": "根据你的市场调研，58% 的学生遇到 AI 生成代码边界出错。"
               "明确要求边界处理能大幅减少这类问题——这是调研数据直接验证的痛点。",
        "weight": 1,
        "checks": [
            {
                "name": "提到边界情况",
                "patterns": [
                    r"空数组|空字符串|空列表|边界|n\s*<=?\s*0|n\s*=\s*0",
                    r"最小值|最大值|空|越界|负数|零|全相同|全负",
                ],
            },
            {
                "name": "提到异常/错误处理",
                "patterns": [
                    r"除零|非法输入|异常|错误处理|文件打开失败|内存分配失败|溢出",
                    r"返回值检查|容错|报错|退出|校验|合法性",
                    r"valueerror|indexerror|keyerror|typeerror|zerodivisionerror|try|except|raise",
                    r"nullpointerexception|空指针|npe|throws|try\s*catch",
                    r"nan|undefined|null|infinity|isfinite|typeof",
                ],
            },
        ],
        "example_good": "处理边界：空数组、n<=0、全相同值；非法输入要报错退出。",
        "example_bad": "没提边界，AI 生成的代码输入空数组直接段错误",
    },

    # 9. 交付要求
    {
        "key": "deliver",
        "label": "交付要求",
        "why": "说清你要什么形式的交付，避免 AI 只给片段或加一堆解释文字。"
               "不指定交付形式，AI 可能只给一段函数不给 main 函数。",
        "weight": 1,
        "checks": [
            {
                "name": "要求完整可编译代码",
                "patterns": [
                    r"完整代码|可编译|可运行|main函数|包含所有|不要省略|完整可编译",
                    r"full code|complete|runnable|compilable",
                    r"不要用\s*\.\.\.|不要省略|不要伪代码",
                    r"if __name__|__main__|入口函数|主函数",
                    r"public static void main|class.*main",
                    r"node.*入口|直接可运行|\.js\s*文件",
                ],
            },
            {
                "name": "要求测试用例",
                "patterns": [
                    r"测试|用例|样例|验证|test case|example|sample",
                    r"测试数据|测试输入|预期输出",
                ],
            },
        ],
        "example_good": "请输出完整可运行的代码，包含主入口，给出至少 3 组测试用例。",
        "example_bad": "没说交付形式，AI 可能只给一段函数不给 main",
    },
]


# ============ 评分核心逻辑 ============

def _match_any(text, patterns):
    """对一组正则 pattern 做匹配（大小写不敏感），命中任意一个返回 True。
    如果某个 pattern 正则编译失败，降级为子串匹配，保证不会因为 pattern 写错而崩溃。"""
    for p in patterns:
        try:
            if re.search(p, text, re.IGNORECASE):
                return True
        except re.error:
            # 正则编译失败，降级为子串匹配
            if p.lower() in text.lower():
                return True
    return False


def score_prompt(prompt_text, language=None):
    """评分主函数。
    
    输入：用户写的提示词文本（字符串）
    返回：体检报告 dict，结构如下：
      {
        "total_score": int,         # 0-100 总分
        "percentile": int,          # 0-100，超过百分之多少的用户（基于调研数据）
        "level": str,               # 评级文字
        "suggestion": str,          # 总体建议
        "missing_dims": [str],      # 完全缺失的维度名列表
        "partial_dims": [str],      # 部分覆盖的维度名列表
        "full_dims": [str],         # 完整覆盖的维度名列表
        "dimensions": [             # 每个维度的详细结果
          {
            "key": str,
            "label": str,
            "why": str,             # 为什么重要（教学讲解）
            "status": str,          # "full" | "partial" | "missing"
            "score": int,           # 0-10
            "passed_checks": [str], # 命中的子检查名
            "failed_checks": [str], # 未命中的子检查名
            "example_good": str,
            "example_bad": str,
          }
        ]
      }
    """
    text = (prompt_text or "").strip()
    if not text:
        return {
            "total_score": 0,
            "percentile": 0,
            "level": "空提示词",
            "suggestion": "请先写一段提示词再评分。",
            "missing_dims": [],
            "partial_dims": [],
            "full_dims": [],
            "dimensions": [],
        }

    dimensions_result = []
    total = 0
    missing_dims = []
    partial_dims = []
    full_dims = []

    for dim in SCORING_DIMENSIONS:
        checks = dim["checks"]
        passed = []
        failed = []

        for chk in checks:
            if _match_any(text, chk["patterns"]):
                passed.append(chk["name"])
            else:
                failed.append(chk["name"])

        n_total = len(checks)
        n_pass = len(passed)
        score = int(n_pass / n_total * 10) if n_total > 0 else 0

        # 判断状态
        if n_pass == 0:
            status = "missing"
            missing_dims.append(dim["label"])
        elif n_pass == n_total:
            status = "full"
            full_dims.append(dim["label"])
        else:
            status = "partial"
            partial_dims.append(dim["label"])

        dimensions_result.append({
            "key": dim["key"],
            "label": dim["label"],
            "why": dim["why"],
            "status": status,
            "score": score,
            "passed_checks": passed,
            "failed_checks": failed,
            "example_good": dim.get("example_good", ""),
            "example_bad": dim.get("example_bad", ""),
        })
        total += score

    # 总分换算到 0-100
    max_total = len(SCORING_DIMENSIONS) * 10
    total_score = int(total / max_total * 100)

    # 百分位（基于调研数据：仅 22.6% 的学生每次都写完整提示词）
    # 线性映射：0分→15百分位，100分→95百分位
    percentile = min(95, max(15, int(total_score * 0.8 + 15)))

    # 评级
    if total_score >= 85:
        level = "优秀"
    elif total_score >= 70:
        level = "良好"
    elif total_score >= 50:
        level = "及格"
    elif total_score >= 30:
        level = "待改进"
    else:
        level = "初学者"

    # 总体建议
    suggestion_parts = []
    if missing_dims:
        suggestion_parts.append("完全缺失：" + "、".join(missing_dims))
    if partial_dims:
        suggestion_parts.append("部分覆盖：" + "、".join(partial_dims))
    if not missing_dims and not partial_dims:
        suggestion_parts.append("所有维度都覆盖到了！可以尝试更精细的约束，或加上测试用例要求")
    suggestion = "；".join(suggestion_parts) + "。"

    return {
        "total_score": total_score,
        "percentile": percentile,
        "level": level,
        "suggestion": suggestion,
        "missing_dims": missing_dims,
        "partial_dims": partial_dims,
        "full_dims": full_dims,
        "dimensions": dimensions_result,
        "language": language,
    }


# ============ 练习任务库 ============
# 每个任务包含：
#   id             - 稳定 ID
#   title          - 任务标题
#   difficulty     - 难度等级（入门/进阶/挑战）
#   knowledge_keys - 涉及的知识点 key（对应 c_prompt_template.KNOWLEDGE_POINTS 的 key）
#   desc           - 任务描述（展示给用户看）
#   hint           - 提示（引导用户思考该写哪些维度）
#   min_pass_score - 及格分数线（用于判定是否通过）
#   bad_example    - 一个"差提示词"示例（供用户参考，不强制展示）

PRACTICE_TASKS = [
    {
        "id": "task_01",
        "title": "冒泡排序",
        "difficulty": "入门",
        "knowledge_keys": ["array1d", "loop", "select_st"],
        "desc": "用{lang}写一个冒泡排序程序。用户输入一组整数，程序输出升序排列后的结果。",
        "hint": "想想你要告诉 AI：用什么编译环境？输入从哪来？输出什么格式？要不要处理空数组？",
        "min_pass_score": 50,
        "bad_example": "写一个冒泡排序",
    },
    {
        "id": "task_02",
        "title": "学生成绩管理系统",
        "difficulty": "进阶",
        "knowledge_keys": ["struct", "file_io", "function", "loop"],
        "desc": "用{lang}写一个学生成绩管理系统，支持录入学生信息、查询成绩、计算平均分，数据需要保存到文件。",
        "hint": "这是一个稍大的项目。想想你要不要限制 AI 用的语法范围？文件读写要怎么处理？非法输入怎么办？",
        "min_pass_score": 60,
        "bad_example": "写一个学生成绩管理系统",
    },
    {
        "id": "task_03",
        "title": "命令行计算器",
        "difficulty": "入门",
        "knowledge_keys": ["select_st", "function", "operator", "scanf", "printf"],
        "desc": "用{lang}写一个简单的命令行计算器，支持加减乘除四则运算，用户输入两个数和运算符，程序输出结果。",
        "hint": "除法要考虑除零错误吗？输入格式是什么样的？输出要不要加提示语？",
        "min_pass_score": 50,
        "bad_example": "写个计算器",
    },
    {
        "id": "task_04",
        "title": "单链表操作",
        "difficulty": "进阶",
        "knowledge_keys": ["linked_list", "struct", "ptr_array", "dyn_mem"],
        "desc": "用{lang}实现一个单链表，支持插入、删除、遍历、查找操作。",
        "hint": "链表涉及指针和动态内存。如果你还没学这些，要怎么限制 AI？内存分配失败怎么办？",
        "min_pass_score": 60,
        "bad_example": "写一个链表",
    },
    {
        "id": "task_05",
        "title": "猜数字游戏",
        "difficulty": "入门",
        "knowledge_keys": ["loop", "select_st", "scanf", "printf"],
        "desc": "用{lang}写一个猜数字游戏。程序随机生成 1-100 的数字，用户输入猜测，程序提示「大了」或「小了」，直到猜中。",
        "hint": "要不要限制猜测次数？输入非法字符（如字母）怎么办？输出格式要不要统一？",
        "min_pass_score": 50,
        "bad_example": "写个猜数字游戏",
    },
]


def get_task(task_id):
    """按 id 取单个练习任务。找不到返回 None。"""
    for t in PRACTICE_TASKS:
        if t["id"] == task_id:
            return t
    return None


# 语言名映射（用于任务描述填充）
LANG_LABEL = {
    "C/C++": "C语言",
    "Python": "Python",
    "Java": "Java",
    "JavaScript": "JavaScript",
}


def get_task_desc(task, language):
    """根据语言返回任务描述（把 {lang} 占位符替换为对应语言名）。

    任务库里的 desc 用 {lang} 占位，保证一个题目适配四种语言。
    """
    if not task:
        return ""
    desc = task.get("desc", "")
    lang_label = LANG_LABEL.get(language, language or "所选语言")
    try:
        return desc.format(lang=lang_label)
    except (KeyError, IndexError):
        return desc


def list_task_ids():
    """返回所有任务 id 列表。"""
    return [t["id"] for t in PRACTICE_TASKS]


# ============ 辅助函数：格式化体检报告（纯文本版，用于调试或简化展示） ============

def format_report_text(report):
    """把 score_prompt 返回的体检报告格式化成纯文本，方便调试或日志。"""
    if not report or not report.get("dimensions"):
        return report.get("suggestion", "无报告")

    lines = []
    lines.append("=" * 60)
    lines.append("提示词体检报告")
    lines.append("=" * 60)
    lines.append(f"总分：{report['total_score']}/100  评级：{report['level']}")
    lines.append(f"超过 {report['percentile']}% 的用户（调研数据：仅 22.6% 每次都写完整提示词）")
    lines.append(f"总体建议：{report['suggestion']}")
    lines.append("")

    for d in report["dimensions"]:
        icon = "[OK]" if d["status"] == "full" else "[!]" if d["status"] == "partial" else "[X]"
        lines.append(f"  {icon} {d['label']}：{d['score']}/10")
        if d["passed_checks"]:
            lines.append(f"      已覆盖：{', '.join(d['passed_checks'])}")
        if d["failed_checks"]:
            lines.append(f"      未覆盖：{', '.join(d['failed_checks'])}")

    lines.append("")
    lines.append("=" * 60)
    return "\n".join(lines)


# ============ 自测 ============

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("prompt_scorer.py 自测")
    print("=" * 60)

    # 测试 1：极差的提示词
    print("\n--- 测试 1：极差提示词 ---")
    bad = "写一个冒泡排序"
    r1 = score_prompt(bad)
    print(format_report_text(r1))

    # 测试 2：中等提示词
    print("\n--- 测试 2：中等提示词 ---")
    medium = (
        "用C语言写一个冒泡排序程序。"
        "在Windows上用Visual Studio编译。"
        "从键盘输入一组整数，输出排序后的结果。"
        "处理空数组的情况。"
    )
    r2 = score_prompt(medium)
    print(format_report_text(r2))

    # 测试 3：完整提示词
    print("\n--- 测试 3：完整提示词 ---")
    good = (
        "你是一名严格的 C 语言编程助教。\n"
        "请用 C11 标准，在 Windows 11 上用 Visual Studio 2026 编译，"
        "实现一个冒泡排序程序。\n"
        "只用变量、循环、数组、函数，不要用指针和动态内存。\n"
        "输入方式：键盘交互，先输入整数 n，再输入 n 个整数。\n"
        "输出到屏幕，每个数用空格分隔，末尾换行。\n"
        "处理边界：空数组、n<=0 时输出提示并退出。非法输入要报错。\n"
        "所有输出用英文避免乱码，关键语句加注释，变量名清晰。\n"
        "请输出完整可编译的 C 代码，包含 main 函数，给出至少 3 组测试用例。"
    )
    r3 = score_prompt(good)
    print(format_report_text(r3))

    # 测试 4：空输入
    print("\n--- 测试 4：空输入 ---")
    r4 = score_prompt("")
    print(f"总分：{r4['total_score']}  提示：{r4['suggestion']}")

    # 测试 5：任务库
    print("\n--- 测试 5：练习任务库 ---")
    print(f"共 {len(PRACTICE_TASKS)} 个任务：")
    for t in PRACTICE_TASKS:
        print(f"  {t['id']}  [{t['difficulty']}]  {t['title']}")

    # 断言
    print("\n--- 断言 ---")
    assert r1["total_score"] < 30, f"极差提示词分数应 <30，实际 {r1['total_score']}"
    assert r3["total_score"] >= 85, f"完整提示词分数应 >=85，实际 {r3['total_score']}"
    assert r4["total_score"] == 0, "空输入应为 0 分"
    assert len(SCORING_DIMENSIONS) == 9, "应有 9 个维度"
    assert len(PRACTICE_TASKS) >= 5, "至少 5 个练习任务"
    print("所有断言通过 ✓")
