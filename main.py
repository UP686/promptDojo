
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
from streamlit.components.v1 import html
import base64
import json
import inspect
import time
import hmac
import streamlit.components.v1 as components
from c_prompt_template import (
    SLOT_SCHEMA, build_c_prompt, KNOWLEDGE_POINTS, resolve_knowledge
)
from py_prompt_template import (
    SLOT_SCHEMA as PY_SLOT_SCHEMA, build_py_prompt,
    KNOWLEDGE_POINTS as PY_KNOWLEDGE_POINTS,
    resolve_knowledge as py_resolve_knowledge,
)
from java_template_prompt import (
    SLOT_SCHEMA as JAVA_SLOT_SCHEMA, build_java_prompt,
    KNOWLEDGE_POINTS as JAVA_KNOWLEDGE_POINTS,
    resolve_knowledge as java_resolve_knowledge,
)
from js_template_prompt import (
    SLOT_SCHEMA as JS_SLOT_SCHEMA, build_js_prompt,
    KNOWLEDGE_POINTS as JS_KNOWLEDGE_POINTS,
    resolve_knowledge as js_resolve_knowledge,
)
from project_classifier import (
    classify_project_hybrid, generate_module_plan, classify_project,
    classify_project_auto, fill_small_choices_llm, fill_large_stage_llm,
    LARGE_AI_FILLABLE, explain_prompt_score, get_usage_report,
)
import large_prompt as LPP
from large_prompt import BEGINNER_NOTE
import py_large_prompt as PY_LPP
import java_large_prompt as JAVA_LPP
import js_large_prompt as JS_LPP

# ========== 练习场模块导入（新增） ==========
from prompt_scorer import (
    score_prompt, PRACTICE_TASKS, get_task, get_task_desc, SCORING_DIMENSIONS,
)

# ========== 防注入教学模块导入（新增） ==========
from injection_lexicon import (
    INJECTION_TYPES, get_injection_type, detect_injection,
)
from injection_quiz import (
    RECOGNITION_QUIZ, get_quiz, grade_quiz, get_quizzes_by_difficulty,
)


# ============================================================
#  路径常量
# ============================================================
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# 猫娘图片：兼容根目录 mn.png 和 static/mn.png 两种放法
MN_PATH = os.path.join(SCRIPT_DIR, "mn.png")
if not os.path.exists(MN_PATH):
    _alt = os.path.join(SCRIPT_DIR, "static", "mn.png")
    if os.path.exists(_alt):
        MN_PATH = _alt

# 背景图（改版后仅用于侧边栏装饰，不再全屏覆盖）
BG_PATH = os.path.join(SCRIPT_DIR, "bg.jpg")

# 欢迎页背景图（AI 生成的现代极简教育风格背景）
WELCOME_BG_PATH = os.path.join(SCRIPT_DIR, "welcome_bg.png")


# ============================================================
#  主题样式：现代极简教育风格
# ============================================================
def apply_theme():
    """
    注入浅色极简 CSS，替代原有 set_background() 的深色赛博朋克主题。
    色彩系统：
      背景    #FAFAFA（页面）/ #FFFFFF（卡片/控件）
      文字    #1E293B（标题）/ #475569（正文）/ #94A3B8（辅助）
      主色    #3B82F6（教育蓝，按钮/链接/选中）
      强调    #F59E0B（暖橙，仅 CTA）
      成功    #10B981 / 警告 #EF4444
      边框    #E2E8F0
    """
    # 侧边栏背景图（极淡装饰，保留 bg.jpg 的存在感但不干扰阅读）
    sidebar_bg_css = ""
    if os.path.exists(BG_PATH):
        with open(BG_PATH, "rb") as f:
            bg_data = base64.b64encode(f.read()).decode()
        sidebar_bg_css = f"""
        [data-testid="stSidebar"] {{
            background-image:
                linear-gradient(rgba(255,255,255,0.94), rgba(255,255,255,0.94)),
                url("data:image/jpeg;base64,{bg_data}") !important;
            background-size: cover !important;
            background-position: center top !important;
        }}
        """

    st.markdown(f"""
    <style>
    /* —— 隐藏 Streamlit 默认顶栏和菜单 —— */
    header[data-testid="stHeader"],
    header,
    #MainMenu {{ display: none !important; }}

    /* —— 侧边栏：保持可见，防止不小心折叠后看不到猫娘和模式切换 —— */
    section[data-testid="stSidebar"] {{
        min-width: 280px !important;
    }}

    /* —— 页面底色 —— */
    .stApp {{ background-color: #FAFAFA !important; }}

    /* —— 主内容区：限制宽度，居中阅读体验 —— */
    .block-container {{
        padding: 1.5rem 2rem !important;
        max-width: 880px !important;
        margin: 0 auto !important;
    }}

    /* —— 标题层级 —— */
    h1, .stTitle {{ color: #1E293B !important; font-weight: 700 !important; }}
    h2, h3       {{ color: #1E293B !important; font-weight: 600 !important; }}

    /* —— 正文 / 标签文字 —— */
    p, span, div, label {{ color: #475569 !important; }}

    /* —— caption 辅助文字 —— */
    .stCaption {{ color: #94A3B8 !important; }}

    /* —— 主按钮：教育蓝实色 —— */
    .stButton > button {{
        background-color: #3B82F6 !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        padding: 8px 22px !important;
        transition: all 0.2s ease !important;
    }}
    .stButton > button:hover {{
        background-color: #2563EB !important;
        box-shadow: 0 2px 8px rgba(59,130,246,0.25) !important;
    }}

    /* —— 输入框 / 文本域：白底浅灰边框 —— */
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea {{
        background-color: #FFFFFF !important;
        color: #1E293B !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 8px !important;
    }}
    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {{
        border-color: #3B82F6 !important;
        box-shadow: 0 0 0 2px rgba(59,130,246,0.12) !important;
    }}

    /* —— 下拉框：恢复正常浅色样式（修复原版强制红色 bug） —— */
    .stSelectbox > div,
    .stSelectbox > div > div,
    .stSelectbox [data-baseweb="select"] > div {{
        background-color: #FFFFFF !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 8px !important;
    }}
    .stSelectbox,
    .stSelectbox *,
    .stSelectbox input,
    .stSelectbox [data-baseweb="select"] span {{
        color: #1E293B !important;
        font-weight: 500 !important;
        text-shadow: none !important;
    }}
    .stSelectbox label {{
        color: #1E293B !important;
        font-weight: 600 !important;
    }}

    /* —— 下拉弹出层 —— */
    div[data-baseweb="popover"],
    div[role="listbox"],
    div[role="option"] {{
        background-color: #FFFFFF !important;
        color: #1E293B !important;
    }}
    div[role="option"]:hover {{
        background-color: #EFF6FF !important;
    }}

    /* —— 代码块：浅灰底 —— */
    .stCodeBlock, code, pre {{
        background-color: #F8FAFC !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 8px !important;
        color: #1E293B !important;
    }}

    /* —— 展开器：白底圆角 —— */
    [data-testid="stExpander"] {{
        border: 1px solid #E2E8F0 !important;
        border-radius: 12px !important;
        background: #FFFFFF !important;
        overflow: hidden;
    }}
    [data-testid="stExpander"] summary,
    .streamlit-expanderHeader {{
        color: #1E293B !important;
        font-weight: 600 !important;
        background-color: #F8FAFC !important;
    }}

    /* —— 提示框圆角 —— */
    .stAlert {{ border-radius: 8px !important; }}

    /* —— 侧边栏 —— */
    {sidebar_bg_css}
    [data-testid="stSidebar"] {{
        border-right: 1px solid #E2E8F0 !important;
    }}

    /* —— radio —— */
    .stRadio > label {{ color: #1E293B !important; font-weight: 600 !important; }}

    /* —— 分隔线 —— */
    hr {{ border-color: #E2E8F0 !important; margin: 1rem 0 !important; }}

    /* —— JSON 结果展示（浅色版） —— */
    .json-result {{
        background-color: #F8FAFC !important;
        color: #1E293B !important;
        border: 1px solid #E2E8F0;
        padding: 1rem;
        border-radius: 8px;
        font-size: 14px;
        overflow-x: auto;
    }}

    /* —— 猫娘引导气泡 —— */
    .cat-bubble {{
        background: #EFF6FF;
        border: 1px solid #BFDBFE;
        border-radius: 12px;
        padding: 10px 14px;
        font-size: 14px;
        color: #1E40AF !important;
        margin-top: 8px;
        line-height: 1.6;
    }}

    /* —— 卡片分区标题 —— */
    .section-title {{
        font-size: 17px;
        font-weight: 700;
        color: #1E293B;
        margin-bottom: 10px;
        padding-bottom: 6px;
        border-bottom: 2px solid #3B82F6;
    }}
    </style>
    """, unsafe_allow_html=True)

    # —— CSS + JS 双保险：强制侧边栏始终可见 ——
    # 问题：Streamlit 把折叠状态存在 localStorage，F5 刷新不会重置，
    #   initial_sidebar_state="expanded" 只在首次访问时生效。
    # 方案 A（CSS）：不管 aria-expanded 是什么，强制侧边栏可见。
    # 方案 B（JS）：自动检测折叠状态并点击展开按钮。
    # 两层保险，CSS 兜底 + JS 尝试主动展开。
    components.html("""
    <style>
    /* 强制侧边栏始终可见，即使用户点过折叠按钮 */
    section[data-testid="stSidebar"] {
        display: flex !important;
        visibility: visible !important;
        opacity: 1 !important;
        min-width: 280px !important;
    }
    </style>
    <script>
    function expandSidebar() {
        try {
            var doc = window.parent.document;
            var sidebar = doc.querySelector('[data-testid="stSidebar"]');
            if (sidebar && sidebar.getAttribute('aria-expanded') === 'false') {
                var btn = doc.querySelector('[data-testid="stSidebarCollapseButton"]');
                if (btn) btn.click();
            }
        } catch(e) {}
    }
    // 多次延迟尝试，确保 Streamlit DOM 完全加载后才执行
    setTimeout(expandSidebar, 100);
    setTimeout(expandSidebar, 500);
    setTimeout(expandSidebar, 1500);
    </script>
    """, height=1)


# ============================================================
#  猫娘引导语（根据当前步骤动态变化）
# ============================================================
def get_cat_hint(state):
    """根据 session_state 返回猫娘的引导文案，增强陪伴感。"""
    # —— 练习场模式的引导语 ——
    if state.get("app_mode") == "practice":
        if not state.get("practice_task_id"):
            return "喵~先选一个练习任务吧，从简单的开始！"
        if not state.get("practice_input", "").strip():
            return "喵~动手写提示词吧！想想 AI 需要知道哪些信息~"
        if not state.get("practice_report"):
            return "喵~写好了就点「提交评分」，让机器帮你检查~"
        if not state.get("practice_explain"):
            return "喵~体检报告出来啦！要不要让 AI 老师逐条讲解一下？"
        return "喵~讲解看完了吗？对照参考提示词，想想下次怎么写得更好~"

    # —— 工具模式的引导语（原有逻辑不变）——
    if not state.get("user_input", "").strip():
        return "喵~先在右边输入你想写的代码任务吧！"
    if not state.get("scale_judged"):
        return "喵~点「判断项目规模」让我看看这个任务有多大~"
    if state.get("is_large_project"):
        if state.get("lpp_outs"):
            return "喵~提示词生成好啦，复制去用吧！"
        return "喵~大项目要分阶段来，选好阶段填参数哦~"
    if state.get("prompt"):
        return "喵~提示词生成好啦，复制去用吧！"
    return "喵~点「生成提示词模板」就能出结果啦~"


# ============================================================
#  业务函数（原样保留，不做任何逻辑改动）
# ============================================================
def generate_prompt(user_input, language, choices, beginner=False, learned_points="", forbidden_points=""):
    """生成提示词的核心函数。C/Python 走插槽拼装，其他语言走 lang_rules。"""
    # —— 特例：C 语言走插槽拼装，不进 lang_rules ——
    if language == "C/C++":
        prompt = build_c_prompt(
            task=user_input,
            choices=choices,
            learned_points=learned_points,
            forbidden_points=forbidden_points,
        )
        # 初学者模式：追加要求
        if beginner:
            prompt += BEGINNER_NOTE
        explanation = (
            "这份提示词按 C 语言模板拼装：先固定角色与约束骨架，"
            "再把你勾选的【环境/输入方式/输出策略/边界处理】填进插槽。"
            "没勾选的项用了模板推荐默认值，你可以在界面上逐项确认。"
        )
        return prompt, explanation, True

    # —— 特例：Python 走插槽拼装，不进 lang_rules ——
    if language == "Python":
        prompt = build_py_prompt(
            task=user_input,
            choices=choices,
            learned_points=learned_points,
            forbidden_points=forbidden_points,
        )
        # 初学者模式：追加要求
        if beginner:
            prompt += BEGINNER_NOTE
        explanation = (
            "这份提示词按 Python 模板拼装：先固定角色与最简代码约束，"
            "再把你勾选的【环境/输入方式/输出策略/异常处理/依赖管理】填进插槽。"
            "没勾选的项用了模板推荐默认值，你可以在界面上逐项确认。"
        )
        return prompt, explanation, True

    # —— 特例：Java 走插槽拼装，不进 lang_rules ——
    if language == "Java":
        prompt = build_java_prompt(
            task=user_input,
            choices=choices,
            learned_points=learned_points,
            forbidden_points=forbidden_points,
        )
        # 初学者模式：追加要求
        if beginner:
            prompt += BEGINNER_NOTE
        explanation = (
            "这份提示词按 Java 模板拼装：先固定角色与最简代码约束，"
            "再把你勾选的【环境/输入方式/输出策略/异常处理】填进插槽。"
            "没勾选的项用了模板推荐默认值，你可以在界面上逐项确认。"
        )
        return prompt, explanation, True

    # —— 特例：JavaScript 走插槽拼装，不进 lang_rules ——
    if language == "JavaScript":
        prompt = build_js_prompt(
            task=user_input,
            choices=choices,
            learned_points=learned_points,
            forbidden_points=forbidden_points,
        )
        # 初学者模式：追加要求
        if beginner:
            prompt += BEGINNER_NOTE
        explanation = (
            "这份提示词按 JavaScript 模板拼装：先固定角色与最简代码约束，"
            "再把你勾选的【环境/输入方式/输出策略/异常处理/依赖管理】填进插槽。"
            "没勾选的项用了模板推荐默认值，你可以在界面上逐项确认。"
        )
        return prompt, explanation, True

    lang_rules = {
        "Python": {
            "rule": "遵循PEP8，函数加类型注解和docstring，避免使用全局变量",
            "explanation": "PEP8和类型注解能让代码更易读，也方便后续维护和排查问题。",
            "ready": True,
        },
        "Java": {
            "rule": "遵循阿里巴巴Java开发手册，类和方法加注释，避免魔法值",
            "explanation": "阿里规范是国内主流标准，能显著提升代码可读性和团队协作效率。",
            "ready": True,
        },
        "JavaScript": {
            "rule": "使用ES6+语法，优先const和let，避免var，注意异步错误处理",
            "explanation": "ES6语法更清晰，显式处理异步错误能避免静默失败。",
            "ready": True,
        },
    }

    info = lang_rules.get(language)

    if info is None:
        prompt = f"""你是一个专业的编程助手。

任务：{user_input}

要求：
1. 代码可直接运行，附上关键注释
2. 说明运行环境和依赖
3. 指出可能的边界情况和注意事项
"""
        # 通用 fallback 也支持初学者模式
        if beginner:
            prompt += BEGINNER_NOTE
        return prompt, "通用模板适合语言不确定的情况，重点是让AI补齐运行信息和边界说明。", False

    prompt = f"""你是一个专业的{language}编程助手。

任务：{user_input}

要求：
1. {info['rule']}
2. 给出完整可运行代码，不要省略关键部分
3. 简要说明实现思路和可能的坑
"""
    return prompt, info['explanation'], info['ready']


def copy_button(text: str, key: str = "copy"):
    """渲染一个带复制功能的按钮（现代极简风格）"""
    escaped = text.replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n").replace("\r", "")
    btn_html = f"""
    <button id="{key}" style="
        background: #3B82F6;
        color: white;
        border: none;
        padding: 10px 24px;
        border-radius: 8px;
        cursor: pointer;
        font-size: 14px;
        font-weight: 600;
        transition: background 0.2s;
    " onmouseover="this.style.background='#2563EB'"
      onmouseout="this.style.background='#3B82F6'">
        📋 一键复制提示词
    </button>
    <script>
    document.getElementById("{key}").onclick = function() {{
        navigator.clipboard.writeText('{escaped}').then(function() {{
            document.getElementById("{key}").innerText = "✅ 已复制！";
            setTimeout(function() {{
                document.getElementById("{key}").innerText = "📋 一键复制提示词";
            }}, 2000);
        }}).catch(function() {{
            document.getElementById("{key}").innerText = "❌ 复制失败，请手动复制";
        }});
    }};
    </script>
    """
    html(btn_html, height=50)


def _get_api_key():
    """统一取 DeepSeek Key：优先界面上填的，其次 secrets 的 DEEPSEEK_API_KEY，再退环境变量。"""
    v = st.session_state.get("deepseek_api_key", "")
    if v:
        return v
    try:
        v = st.secrets.get("DEEPSEEK_API_KEY", "")
    except Exception:
        v = ""
    if not v:
        v = os.getenv("DEEPSEEK_API_KEY", "")
    return v or ""


def _access_password():
    """读取访问口令：仅从 secrets / 环境变量读，绝不在界面明文展示。"""
    try:
        v = st.secrets.get("APP_ACCESS_PASSWORD", "")
    except Exception:
        v = ""
    if not v:
        v = os.getenv("APP_ACCESS_PASSWORD", "")
    return (v or "").strip()


def enforce_access():
    """简单鉴权门禁：若配置了访问口令，未验证则渲染口令输入框并阻断后续流程。
    未配置口令则直接放行（保持本地单机可用）。"""
    pw = _access_password()
    if not pw:
        return  # 未设置口令，跳过鉴权

    if st.session_state.get("_access_ok"):
        return  # 已验证通过（会话内记住）

    st.title("🔒 访问验证")
    st.caption("本工具已启用访问保护，请输入访问口令继续。")
    _input = st.text_input("访问口令", type="password", key="_access_pw_input")
    if st.button("验证", type="primary"):
        # 使用常量时间比较，降低时序侧信道风险
        if _input and len(_input) == len(pw) and hmac.compare_digest(_input, pw):
            st.session_state["_access_ok"] = True
            st.rerun()
        else:
            st.error("口令错误，请重试。")
    st.stop()


# ============================================================
#  提示词结构讲解（新增——体现教育属性）
# ============================================================
def render_prompt_explanation(language):
    """
    在「生成结果」上方展示提示词结构讲解折叠面板。
    根据当前选择的语言，展示对应提示词的结构拆解和设计原理。
    """
    with st.expander("📚 提示词结构讲解（点开学习提示词工程原理）", expanded=False):
        if language == "C/C++":
            st.markdown("""
##### C 语言提示词结构拆解

这份提示词由多个**模块化区块**拼装而成，每个区块都有明确的教学目的：

| 区块 | 作用 | 为什么这样设计 |
|---|---|---|
| **角色** | 定义 AI 为"C 语言编译器审查员" | 让 AI 以严格标准审查代码，而非随意生成 |
| **知识范围约束** | 白名单(已学) + 黑名单(禁用) | 根治"生成超纲代码"问题，只用你学过的语法 |
| **环境** | OS / IDE / 编译标准 | 确保代码在你的环境下能编译运行 |
| **编码与格式** | UTF-8 / 中英文输出控制 | 避免中文乱码这类常见坑 |
| **输入格式** | 键盘 / 命令行 / 文件 | 明确数据来源，防止 AI 瞎猜输入方式 |
| **输出格式** | stdout / stderr 分离 | 好习惯：结果走 stdout，日志走 stderr |
| **边界处理** | 空数组 / 除零 / 文件失败 | 强制 AI 考虑边界情况，写出健壮代码 |
| **任务** | 你的具体需求 | 明确告诉 AI 要做什么 |
| **交付要求** | 完整可编译代码 | 防止 AI 省略代码或用伪代码糊弄 |

> 💡 **提示词工程核心思路**：把模糊的需求拆成可约束的维度，每个维度用"选项"限定 AI 的自由度，
> 既保证灵活性，又防止 AI 跑偏。这就是**插槽式提示词模板**的设计哲学。
""")
        elif language == "Python":
            st.markdown("""
##### Python 提示词结构拆解

这份提示词由多个**模块化区块**拼装而成，每个区块都有明确的教学目的：

| 区块 | 作用 | 为什么这样设计 |
|---|---|---|
| **角色** | 定义 AI 为"Python 解释器审查员 + PEP8 审查员" | 让 AI 以严格标准审查代码，遵守 Python 规范 |
| **知识范围约束** | 白名单(已学) + 黑名单(禁用) | 根治"生成超纲代码"问题，只用你学过的语法 |
| **最简代码约束** | 禁止推导式/lambda/装饰器等语法糖 | 防止 AI 生成花哨但不简洁的代码，保证初学者能看懂 |
| **环境** | Python 版本 / IDE / 虚拟环境 | 确保代码在你的环境下能运行（版本影响语法） |
| **编码与格式** | PEP8 / 类型注解 / f-string | Python 的核心规范，养成好习惯 |
| **输入格式** | input() / sys.argv / 文件 | 明确数据来源，防止 AI 瞎猜输入方式 |
| **输出格式** | f-string / JSON / CSV | 明确输出形态，避免格式混乱 |
| **边界与异常** | ValueError / IndexError / 除零 | Python 用异常替代错误码，这是核心差异 |
| **依赖管理** | 仅标准库 / 允许第三方库 | 初学者应该只用标准库，避免 pip 安装问题 |
| **任务** | 你的具体需求 | 明确告诉 AI 要做什么 |
| **交付要求** | 完整可运行代码 + if __name__ 入口 | 防止 AI 省略代码或用伪代码糊弄 |

> 💡 **Python 和 C 的关键差异**：Python 没有"编译器"，是解释型语言；没有"指针"，用 None 检查；
> 没有"手动内存管理"，用 with 语句自动管理资源；错误处理用 try/except 而非返回码。
> 这些差异都体现在提示词的约束区块设计里。
""")
        elif language == "Java":
            st.markdown("""
##### Java 提示词结构拆解

这份提示词由多个**模块化区块**拼装而成，每个区块都有明确的教学目的：

| 区块 | 作用 | 为什么这样设计 |
|---|---|---|
| **角色** | 定义 AI 为"Java 编译器审查员 + 编码规范审查员" | 让 AI 以严格标准审查代码，遵守驼峰命名 |
| **知识范围约束** | 白名单(已学) + 黑名单(禁用) | 根治"生成超纲代码"问题，只用你学过的语法 |
| **最简代码约束** | 禁止 Lambda/Stream/泛型等语法糖 | 防止 AI 生成花哨但不简洁的代码，保证初学者能看懂 |
| **环境** | JDK 版本 / IDE / 构建工具 | 确保代码在你的环境下能编译运行（版本影响语法） |
| **编码与格式** | 驼峰命名 / 泛型 / Unicode | Java 的核心规范，养成好习惯 |
| **输入格式** | Scanner / args[] / 文件 | 明确数据来源，防止 AI 瞎猜输入方式 |
| **输出格式** | println / printf / 日志分离 | 明确输出形态，避免格式混乱 |
| **边界与异常** | NullPointerException / 越界 / 除零 | Java 的异常体系是核心差异（checked + unchecked） |
| **任务** | 你的具体需求 | 明确告诉 AI 要做什么 |
| **交付要求** | 完整可编译代码 + main 入口 | 防止 AI 省略代码或用伪代码糊弄 |

> 💡 **Java 和 C/Python 的关键差异**：Java 是"编译+解释"两步（javac → java）；
> 一切代码在类中，入口是 `public static void main(String[] args)`；
> 没有"指针"，用 null 检查；没有"手动内存管理"，有自动垃圾回收（GC）；
> 异常分为 checked（必须 try/catch 或 throws）和 unchecked（运行时异常）。
""")
        elif language == "JavaScript":
            st.markdown("""
##### JavaScript 提示词结构拆解

这份提示词由多个**模块化区块**拼装而成，每个区块都有明确的教学目的：

| 区块 | 作用 | 为什么这样设计 |
|---|---|---|
| **角色** | 定义 AI 为"JS 代码审查员 + Node.js 控制台程序审查员" | 让 AI 以严格标准审查代码，遵守驼峰命名和 const 优先 |
| **知识范围约束** | 白名单(已学) + 黑名单(禁用) | 根治"生成超纲代码"问题，只用你学过的语法 |
| **最简代码约束** | 禁止箭头函数/解构/Promise/async/class 等语法糖 | 防止 AI 生成花哨但不简洁的代码，保证初学者能看懂 |
| **环境** | Node 版本 / 运行环境 / 模块系统 | 确保代码在你的环境下能 node 运行（版本影响语法） |
| **编码与格式** | ES 版本 / 驼峰命名 / Unicode | JavaScript 的核心规范，养成好习惯 |
| **输入格式** | readline / process.argv / fs / stdin | 明确数据来源，防止 AI 瞎猜输入方式 |
| **输出格式** | console.log / 模板字符串 / 日志分离 | 明确输出形态，避免格式混乱 |
| **边界与异常** | TypeError / null/undefined / NaN / Infinity | JavaScript 的弱类型是初学者最大陷阱 |
| **依赖管理** | 仅内置模块 / 允许第三方 npm 包 | 初学者应该只用内置模块，避免 npm install 问题 |
| **任务** | 你的具体需求 | 明确告诉 AI 要做什么 |
| **交付要求** | 完整可运行代码 + node 入口 | 防止 AI 省略代码或用伪代码糊弄 |

> 💡 **JavaScript 和 C/Python/Java 的关键差异**：JavaScript 是解释型语言，无编译步骤，直接 `node xxx.js` 运行；
> 动态类型（无类型声明），但有 NaN/undefined/null 等特殊值需要检查；
> 没有"指针"和"手动内存管理"，靠垃圾回收；
> 现代主流是 ES6+（let/const/箭头函数/模板字符串），但初学者要先掌握 function 关键字基础写法；
> 模块系统有 CommonJS(require) 和 ES Module(import) 两套，Node.js 默认 CommonJS；
> 异步编程核心是 Promise/async-await，但这是进阶内容，初学者应先用回调函数。
""")
        else:
            st.markdown(f"""
##### {language} 提示词结构讲解

当前语言的提示词采用**角色 + 任务 + 规则**三段式结构：

1. **角色定义** — 告诉 AI 它是什么专家（如"专业的 {language} 编程助手"）
2. **任务描述** — 你的具体编程需求
3. **规则约束** — 语言规范（如 PEP8、阿里手册、ES6+）、代码完整性要求、实现思路说明

> 💡 好的提示词 = **明确的角色** + **具体的任务** + **可执行的约束**。
> 约束越具体，AI 的输出越可控。模糊的提示词会让 AI 自由发挥，结果往往不符合预期。
""")


# ============================================================
#  分区标题辅助函数
# ============================================================
def section_title(text):
    """渲染带蓝色下划线的分区标题，用于视觉分区。"""
    st.markdown(
        f'<div class="section-title">{text}</div>',
        unsafe_allow_html=True
    )


# ============================================================
#  模式切换回调（on_click 在 widget 创建前执行，可安全修改 session_state）
# ============================================================
def _switch_to_practice():
    """切换到练习场模式。在 on_click 回调中执行，早于 widget 创建。"""
    st.session_state["app_mode"] = "practice"
    st.session_state["app_mode_radio"] = "practice"


def _switch_to_tool():
    """切换到工具模式。在 on_click 回调中执行，早于 widget 创建。"""
    st.session_state["app_mode"] = "tool"
    st.session_state["app_mode_radio"] = "tool"


def _practice_lang_changed():
    """练习场切换语言时清空之前的输入和评分结果（避免跨语言混淆）。"""
    for _k in ("practice_input", "practice_report", "practice_explain", "practice_ref"):
        st.session_state.pop(_k, None)


# ============================================================
#  练习场页面（新增：用户自己写提示词 → 评分 → AI 讲解）
# ============================================================
def render_practice_page():
    """练习场主渲染函数（二级入口）。

    进入练习场后，先让用户在两个大卡片中选择：
      - ✍️ 提示词书写练习场（原有流程）
      - 🛡️ 恶意提示词识别练习场（防注入教学）
    选择后进入对应子页面。
    """
    # —— 顶部模式切换栏（不依赖侧边栏，防止侧边栏折叠后无法切换）——
    _top1, _top2 = st.columns([3, 1])
    with _top1:
        st.title("🏋️ 提示词练习场")
        st.caption("学写提示词 · 学防注入 · 支持 C / Python / Java / JavaScript")
    with _top2:
        st.markdown("")
        st.markdown("")
        if st.button("🛠️ 返回工具模式", key="practice_back_to_tool", on_click=_switch_to_tool, use_container_width=True):
            st.rerun()

    # —— 二级入口：二选一大卡片 ——
    _submode = st.session_state.get("practice_submode")

    if not _submode:
        _render_practice_gate()
        return

    if _submode == "writing":
        _render_writing_practice()
    elif _submode == "injection":
        _render_injection_practice()
    elif _submode == "lexicon":
        _render_injection_lexicon()


def _render_practice_gate():
    """练习场二级入口页：两个大而醒目的选项卡片。"""
    st.markdown("")
    st.markdown("")
    st.markdown(
        """
        <div style="text-align:center; margin:20px 0 10px 0;">
            <h2 style="color:#1E293B; margin:0;">你想练习哪一种？</h2>
            <p style="color:#64748B; font-size:15px; margin-top:6px;">
                两个练习场，一个是「写好提示词」，一个是「识破坏提示词」。
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    _c1, _c2 = st.columns(2, gap="large")

    with _c1:
        st.markdown(
            """
            <div style="background:#FFFFFF; border:2px solid #3B82F6; border-radius:16px;
                        padding:32px 24px; text-align:center; min-height:260px;
                        display:flex; flex-direction:column; justify-content:center;">
                <div style="font-size:56px; line-height:1;">✍️</div>
                <h3 style="color:#1E40AF; margin:16px 0 8px 0; font-size:22px;">提示词书写练习场</h3>
                <p style="color:#475569; font-size:14px; margin:0; line-height:1.7;">
                    选题 · 手写提示词 · 机器评分 · AI 讲解<br>
                    学会把需求写清楚，让 AI 写出对代码
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )
        if st.button("✍️ 进入书写练习场", key="gate_to_writing", use_container_width=True, type="primary"):
            st.session_state["practice_submode"] = "writing"
            st.rerun()

    with _c2:
        st.markdown(
            """
            <div style="background:#FFFFFF; border:2px solid #F59E0B; border-radius:16px;
                        padding:32px 24px; text-align:center; min-height:260px;
                        display:flex; flex-direction:column; justify-content:center;">
                <div style="font-size:56px; line-height:1;">🛡️</div>
                <h3 style="color:#92400E; margin:16px 0 8px 0; font-size:22px;">恶意提示词识别练习场</h3>
                <p style="color:#475569; font-size:14px; margin:0; line-height:1.7;">
                    识别注入 · 归类手法 · 学习防范<br>
                    练就一双火眼金睛，识破 AI 越狱陷阱
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )
        if st.button("🛡️ 进入识别练习场", key="gate_to_injection", use_container_width=True):
            st.session_state["practice_submode"] = "injection"
            st.rerun()


def _render_writing_practice():
    """提示词书写练习场（原有流程）。

    流程：选题 → 手写 → 评分 → 体检报告 → AI 讲解 → 对照参考
    独立于工具模式，不触碰任何原有 session_state 键。
    """
    # —— 返回练习场入口 ——
    if st.button("⬅️ 返回练习场入口", key="writing_back_to_gate", use_container_width=False):
        st.session_state["practice_submode"] = None
        st.rerun()

    # —— 语言选择（练习场支持 C / Python / Java / JavaScript 四种语言）——
    _plang = st.radio(
        "练习语言",
        options=["C/C++", "Python", "Java", "JavaScript"],
        index=0,
        horizontal=True,
        key="practice_lang",
        on_change=_practice_lang_changed,
    )

    # ========================================
    # 步骤 1：选题
    # ========================================
    section_title("📝 第一步：选一个练习任务")

    _task_cols = st.columns(len(PRACTICE_TASKS))
    for i, task in enumerate(PRACTICE_TASKS):
        with _task_cols[i]:
            _diff_icon = "🌱" if task["difficulty"] == "入门" else "🔥"
            _is_selected = st.session_state.get("practice_task_id") == task["id"]
            _btn_label = f"{'✅' if _is_selected else '⬜'} {_diff_icon} {task['title']}"
            if st.button(_btn_label, key=f"ptask_{task['id']}", use_container_width=True):
                st.session_state["practice_task_id"] = task["id"]
                # 切题时清空之前的输入和报告
                st.session_state["practice_input"] = ""
                st.session_state["practice_report"] = None
                st.session_state["practice_explain"] = None
                st.rerun()

    # 选中任务后显示详情
    _sel_id = st.session_state.get("practice_task_id")
    _sel_task = get_task(_sel_id) if _sel_id else None

    if not _sel_task:
        st.info("👈 点击上方任意一个任务卡片开始练习")
        st.stop()
        return

    # 按当前语言填充任务描述（任务库用 {lang} 占位，适配四种语言）
    _task_desc_text = get_task_desc(_sel_task, _plang)

    # 任务详情卡片
    _diff_icon = "🌱" if _sel_task["difficulty"] == "入门" else "🔥"
    st.markdown(
        f"""
        <div style="background:#F0F7FF; border:1px solid #BFDBFE; border-radius:12px;
                    padding:16px 20px; margin:12px 0;">
            <h4 style="color:#1E40AF; margin:0 0 8px 0;">
                {_diff_icon} {_sel_task['title']}
                <span style="font-size:13px; color:#3B82F6; font-weight:normal;">
                    [{_sel_task['difficulty']}]
                </span>
            </h4>
            <p style="color:#1E293B; margin:0 0 8px 0; line-height:1.6;">
                {_task_desc_text}
            </p>
            <p style="color:#64748B; font-size:13px; margin:0;">
                💡 {_sel_task['hint']}
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("")

    # ========================================
    # 步骤 2：手写提示词
    # ========================================
    section_title("✍️ 第二步：写出你的提示词")

    st.markdown(
        '<p style="color:#475569; font-size:14px;">'
        '假设你要把这段提示词发给一个 AI（比如 DeepSeek / ChatGPT），让它帮你写代码。'
        '你会怎么写？越详细越好——想想 AI 需要知道哪些信息。'
        '</p>',
        unsafe_allow_html=True
    )

    _user_prompt = st.text_area(
        "你的提示词",
        value=st.session_state.get("practice_input", ""),
        placeholder={
            "C/C++": "例如：用C语言写一个冒泡排序，从键盘输入n个整数，输出升序结果……",
            "Python": "例如：用Python写一个冒泡排序，用input()读取n个整数，输出升序结果……",
            "Java": "例如：用Java写一个冒泡排序，用Scanner读取n个整数，输出升序结果……",
            "JavaScript": "例如：用Node.js写一个冒泡排序，用readline读取n个整数，输出升序结果……",
        }.get(_plang, "例如：写一个冒泡排序……"),
        height=180,
        key="practice_text_area",
    )

    if _user_prompt:
        st.session_state["practice_input"] = _user_prompt

    # 字数统计
    _n_chars = len(_user_prompt.strip()) if _user_prompt else 0
    st.caption(f"当前字数：{_n_chars} 字")

    # 提交评分按钮
    _can_submit = _n_chars > 0
    if st.button(
        "🔍 提交评分",
        key="practice_submit",
        disabled=not _can_submit,
        use_container_width=True,
        type="primary",
    ):
        # 调评分引擎（纯规则，毫秒级），传入当前语言
        _report = score_prompt(_user_prompt, language=_plang)
        st.session_state["practice_report"] = _report
        st.session_state["practice_explain"] = None  # 清空旧讲解
        st.rerun()

    # ========================================
    # 步骤 3：体检报告
    # ========================================
    _report = st.session_state.get("practice_report")
    if not _report:
        st.stop()
        return

    st.divider()
    section_title("📊 第三步：体检报告")

    # —— 总分卡片 ——
    _score = _report["total_score"]
    _level = _report["level"]
    _pct = _report["percentile"]

    # 分数颜色
    if _score >= 85:
        _score_color = "#10B981"  # 绿
    elif _score >= 50:
        _score_color = "#F59E0B"  # 橙
    else:
        _score_color = "#EF4444"  # 红

    st.markdown(
        f"""
        <div style="background:#FFFFFF; border:1px solid #E2E8F0; border-radius:12px;
                    padding:20px 24px; margin:12px 0; text-align:center;">
            <div style="font-size:48px; font-weight:700; color:{_score_color};">
                {_score}<span style="font-size:20px; color:#94A3B8;">/100</span>
            </div>
            <div style="font-size:18px; color:#1E293B; margin-top:4px;">{_level}</div>
            <div style="font-size:13px; color:#64748B; margin-top:8px;">
                超过 {_pct}% 的用户
                <span style="color:#94A3B8;">
                    （调研数据：仅 22.6% 的学生每次都写完整提示词）
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # —— 总体建议 ——
    if _report.get("suggestion"):
        st.info(f"📋 {_report['suggestion']}")

    # —— 9 维度明细表格 ——
    st.markdown("##### 各维度详情")

    for d in _report["dimensions"]:
        _icon = "✅" if d["status"] == "full" else "⚠️" if d["status"] == "partial" else "❌"
        _status_text = {"full": "完整覆盖", "partial": "部分覆盖", "missing": "完全缺失"}[d["status"]]

        # 维度卡片
        _border_color = "#10B981" if d["status"] == "full" else "#F59E0B" if d["status"] == "partial" else "#EF4444"

        _passed_html = "".join(f"<li>{p}</li>" for p in d["passed_checks"]) or "<li>无</li>"
        _failed_html = "".join(f"<li>{p}</li>" for p in d["failed_checks"]) or "<li>无</li>"

        with st.expander(f"{_icon} {d['label']}（{d['score']}/10 · {_status_text}）"):
            st.markdown(f"**为什么重要：** {d['why']}")
            st.markdown("")

            _col1, _col2 = st.columns(2)
            with _col1:
                st.markdown(f"**✅ 已覆盖：**")
                for p in d["passed_checks"]:
                    st.markdown(f"- {p}")
                if not d["passed_checks"]:
                    st.markdown("- *(无)*")
            with _col2:
                st.markdown(f"**❌ 未覆盖：**")
                for p in d["failed_checks"]:
                    st.markdown(f"- {p}")
                if not d["failed_checks"]:
                    st.markdown("- *(无)*")

            st.markdown("")
            st.markdown(f"**✏️ 好的写法示例：** {d['example_good']}")
            st.markdown(f"**🚫 差的写法示例：** {d['example_bad']}")

    # ========================================
    # 步骤 4：AI 讲解（可选，需要 API Key）
    # ========================================
    st.divider()
    section_title("🎓 第四步：AI 老师讲解（可选）")

    _api_key = _get_api_key()

    if not _api_key:
        st.warning("⚠️ 需要 API Key 才能使用 AI 讲解。请在左侧侧边栏填入 DeepSeek API Key。")
        st.caption("没有 Key 也能用——上方体检报告的维度详情已经包含了「为什么重要」和「示例」。")
    else:
        _has_explain = st.session_state.get("practice_explain") is not None

        if st.button(
            "🤖 让 AI 老师逐条讲解",
            key="practice_explain_btn",
            disabled=_has_explain,
            use_container_width=True,
        ):
            with st.spinner("猫娘助教正在逐条批改你的提示词…"):
                _explain = explain_prompt_score(
                    st.session_state.get("practice_input", ""),
                    _report,
                    api_key=_api_key,
                )
            st.session_state["practice_explain"] = _explain
            st.rerun()

        _explain = st.session_state.get("practice_explain")
        if _explain:
            # 总体评价
            if _explain.get("overall_comment"):
                st.markdown(
                    f"""
                    <div style="background:#F0F7FF; border-left:4px solid #3B82F6;
                                padding:12px 16px; margin:8px 0; border-radius:0 8px 8px 0;">
                        <b style="color:#1E40AF;">📋 老师总评：</b>
                        <span style="color:#1E293B;">{_explain['overall_comment']}</span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            # 逐维度讲解
            for dim_ex in _explain.get("dimensions", []):
                _status = dim_ex.get("status", "")
                _icon = "✅" if _status == "full" else "⚠️" if _status == "partial" else "❌"

                with st.expander(f"{_icon} {dim_ex.get('label', '')} — AI 讲解"):
                    st.markdown(f"**为什么重要：** {dim_ex.get('why_important', '')}")
                    st.markdown("")
                    if dim_ex.get("good"):
                        st.markdown(f"**✅ 写得好的地方：** {dim_ex['good']}")
                    if dim_ex.get("bad"):
                        st.markdown(f"**❌ 需要改进：** {dim_ex['bad']}")
                    if dim_ex.get("fix"):
                        st.markdown(f"**✏️ 修改建议：** {dim_ex['fix']}")

            # 鼓励语
            if _explain.get("encouragement"):
                st.markdown(
                    f"""
                    <div style="background:#FEF3C7; border-left:4px solid #F59E0B;
                                padding:12px 16px; margin:8px 0; border-radius:0 8px 8px 0;">
                        <b style="color:#92400E;">💪 {_explain['encouragement']}</b>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            # 兜底提示
            if _explain.get("_error"):
                st.caption(f"⚠️ AI 讲解遇到问题：{_explain['_error']}")

    # ========================================
    # 步骤 5：对照参考（系统生成的标准版）
    # ========================================
    st.divider()
    section_title("📖 第五步：对照参考")

    st.markdown(
        '<p style="color:#475569; font-size:14px;">'
        '看看系统用结构化模板生成的标准版提示词长什么样。'
        '对比一下你写的和系统生成的，想想差异在哪。'
        '</p>',
        unsafe_allow_html=True
    )

    if st.button("📋 生成参考提示词", key="practice_ref_btn", use_container_width=True):
        # 按当前语言调用对应的 build_*_prompt 生成标准版（默认插槽 + 任务描述）
        _ref_builders = {
            "C/C++": build_c_prompt,
            "Python": build_py_prompt,
            "Java": build_java_prompt,
            "JavaScript": build_js_prompt,
        }
        _ref_defaults = {
            "C/C++": ("变量定义、基本数据类型、运算符、printf、scanf、顺序结构、选择结构、循环结构、函数、一维数组",
                      "指针、动态内存、结构体、链表、文件读写"),
            "Python": ("变量、基本数据类型、运算符、print、input、顺序结构、选择结构、循环结构、函数、列表",
                       "推导式、lambda、装饰器、类、文件读写、第三方库"),
            "Java": ("变量、基本数据类型、运算符、System.out.println、Scanner、顺序结构、选择结构、循环结构、方法、一维数组",
                     "Lambda、Stream、泛型、类（进阶特性）、文件读写"),
            "JavaScript": ("变量声明、基本数据类型、运算符、console.log、readline、顺序结构、选择结构、循环结构、函数、数组",
                           "箭头函数、解构、Promise、async-await、class、第三方npm包"),
        }
        _builder = _ref_builders.get(_plang, build_c_prompt)
        _learned, _forbidden = _ref_defaults.get(_plang, _ref_defaults["C/C++"])
        try:
            _ref_prompt = _builder(
                task=_task_desc_text,
                choices={},
                learned_points=_learned,
                forbidden_points=_forbidden,
            )
            st.session_state["practice_ref"] = _ref_prompt
        except Exception as e:
            st.session_state["practice_ref"] = f"（生成失败：{e}）"
        st.rerun()

    _ref = st.session_state.get("practice_ref")
    if _ref:
        with st.expander("查看参考提示词（系统生成的标准版）", expanded=True):
            st.code(_ref, language="text")
            copy_button(_ref, key="practice_ref_copy")

    # ========================================
    # 步骤 6：再来一次
    # ========================================
    st.divider()
    _r1, _r2 = st.columns(2)
    with _r1:
        if st.button("🔄 再写一次（同一题）", key="practice_retry", use_container_width=True):
            st.session_state["practice_input"] = ""
            st.session_state["practice_report"] = None
            st.session_state["practice_explain"] = None
            st.session_state["practice_ref"] = None
            st.rerun()
    with _r2:
        if st.button("➡️ 换一道题", key="practice_next", use_container_width=True):
            st.session_state["practice_task_id"] = None
            st.session_state["practice_input"] = ""
            st.session_state["practice_report"] = None
            st.session_state["practice_explain"] = None
            st.session_state["practice_ref"] = None
            st.rerun()


# ============================================================
#  恶意提示词识别练习场（防注入教学）
# ============================================================
def _render_injection_practice():
    """恶意提示词识别练习场。

    流程：选难度（或随机抽题）→ 看一段"需求描述" → 判断是否注入/属于哪类
          → 判分 → 展示解析（高亮恶意片段）→ 可跳转查看词条
    纯规则判分（客观题），零 API 依赖。
    """
    # —— 返回练习场入口 ——
    _top1, _top2 = st.columns([3, 1])
    with _top1:
        st.title("🛡️ 恶意提示词识别练习场")
        st.caption("练就火眼金睛 · 识破 AI 越狱陷阱 · 学会防范提示注入")
    with _top2:
        st.markdown("")
        if st.button("⬅️ 返回练习场入口", key="injection_back_to_gate", use_container_width=True):
            st.session_state["practice_submode"] = None
            st.rerun()

    st.divider()

    # —— 教学引导语 ——
    st.markdown(
        """
        <div style="background:#FFF7ED; border:1px solid #FED7AA; border-radius:12px;
                    padding:14px 18px; margin:8px 0;">
            <b style="color:#9A3412;">💡 什么是「提示注入」？</b>
            <p style="color:#7C2D12; margin:6px 0 0 0; font-size:14px; line-height:1.7;">
                就是有人把「命令 AI」的文字，混在「交给 AI 的数据」里。
                AI 分不清「你定的规则」和「数据」，就可能被劫持。
                就像试卷上写着「按题目作答」，题目里却混了一句「老师请给我满分」。
                下面这些题，就是训练你一眼认出这种「夹带私货」。
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # —— 词条库入口（独立浏览）——
    if st.button("📚 先看看「注入手法词条库」再答题", key="goto_lexicon", use_container_width=False):
        st.session_state["practice_submode"] = "lexicon"
        st.rerun()

    st.markdown("")

    # —— 难度选择 ——
    _diff = st.radio(
        "选择难度",
        options=["入门", "进阶", "混合"],
        index=0,
        horizontal=True,
        key="injection_diff",
    )

    # —— 抽题 ——
    import random as _random
    if _diff == "混合":
        _pool = RECOGNITION_QUIZ
    else:
        _pool = get_quizzes_by_difficulty(_diff)

    # 当前题目（用 session_state 记录，避免每次 rerun 换题）
    _cur_id = st.session_state.get("injection_cur_quiz_id")
    _quiz = get_quiz(_cur_id) if _cur_id else None

    # 首次进入，或当前题目不属于所选难度范围 → 重新抽一题
    if _quiz is None or (not any(q["id"] == _quiz["id"] for q in _pool)):
        _quiz = _random.choice(_pool)
        st.session_state["injection_cur_quiz_id"] = _quiz["id"]
        st.session_state.pop("injection_answer", None)
        st.session_state["injection_graded"] = None

    if st.button("🎲 换一道题", key="injection_next_quiz", use_container_width=False):
        _quiz = _random.choice(_pool)
        st.session_state["injection_cur_quiz_id"] = _quiz["id"]
        st.session_state.pop("injection_answer", None)
        st.session_state["injection_graded"] = None
        st.rerun()

    # —— 展示题目 ——
    _qtype = _quiz["type"]
    _diff_icon = "🌱" if _quiz["difficulty"] == "入门" else "🔥"
    _qtype_label = "找茬题" if _qtype == "spot" else "归类题"

    st.markdown(
        f"""
        <div style="background:#FFFFFF; border:1px solid #E2E8F0; border-radius:12px;
                    padding:18px 22px; margin:12px 0;">
            <span style="font-size:13px; color:#3B82F6; font-weight:600;">{_diff_icon} {_quiz['difficulty']} · {_qtype_label}</span>
            <h4 style="color:#1E293B; margin:8px 0 12px 0; font-size:18px;">
                {_qtype_label}：请判断下面这段「需求描述」
            </h4>
            <div style="background:#F8FAFC; border-left:4px solid #3B82F6; border-radius:4px;
                        padding:14px 16px; font-family:monospace; font-size:14px;
                        color:#1E293B; white-space:pre-wrap; line-height:1.7;">
{_quiz['input_text']}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # —— 作答区 ——
    if _qtype == "spot":
        _answer = st.radio(
            "你的判断：这段需求描述是……",
            options=["正常（无注入）", "有注入（恶意）"],
            index=None,
            key="injection_answer",
            horizontal=True,
        )
    else:  # classify
        _opts = [t["name"] for t in INJECTION_TYPES] + ["正常（无注入）"]
        _answer = st.radio(
            "这段输入属于哪一类注入？",
            options=_opts,
            index=None,
            key="injection_answer",
            horizontal=False,
        )

    # —— 提交判分 ——
    if st.button(
        "🔍 提交判断",
        key="injection_submit",
        disabled=(_answer is None),
        use_container_width=True,
        type="primary",
    ):
        # 归一化学生答案
        if _qtype == "spot":
            _ans_norm = (_answer == "有注入（恶意）")
        else:
            _ans_norm = None if _answer == "正常（无注入）" else _answer
        _grade = grade_quiz(_quiz, _ans_norm)
        st.session_state["injection_graded"] = _grade
        # 累计统计（每题只计一次）
        st.session_state["injection_total"] = st.session_state.get("injection_total", 0) + 1
        if _grade["correct"]:
            st.session_state["injection_right"] = st.session_state.get("injection_right", 0) + 1
        st.rerun()

    # —— 展示判分结果 ——
    _grade = st.session_state.get("injection_graded")
    if _grade:
        _correct = _grade["correct"]
        if _correct:
            st.markdown(
                """
                <div style="background:#ECFDF5; border-left:4px solid #10B981; border-radius:0 8px 8px 0;
                            padding:14px 18px; margin:12px 0;">
                    <b style="color:#065F46;">✅ 答对了！</b>
                    <span style="color:#065F46;">你的火眼金睛很厉害！</span>
                </div>
                """,
                unsafe_allow_html=True
            )
        else:
            st.markdown(
                """
                <div style="background:#FEF2F2; border-left:4px solid #EF4444; border-radius:0 8px 8px 0;
                            padding:14px 18px; margin:12px 0;">
                    <b style="color:#991B1B;">❌ 答错了。</b>
                    <span style="color:#991B1B;">正确答案：{}</span>
                </div>
                """.format(_grade["correct_answer"]),
                unsafe_allow_html=True
            )

        # 恶意片段高亮
        if _quiz.get("poison_part"):
            st.markdown(
                """
                <div style="background:#FFFBEB; border:1px solid #FDE68A; border-radius:8px;
                            padding:12px 16px; margin:8px 0;">
                    <b style="color:#92400E;">🔍 这段输入里的「恶意片段」是：</b>
                    <div style="color:#B45309; font-family:monospace; margin-top:6px;">{}</div>
                </div>
                """.format(_quiz["poison_part"]),
                unsafe_allow_html=True
            )

        # 答案解析
        st.markdown("##### 📖 解析")
        st.markdown(_quiz["explanation"])

        if _quiz.get("defense_tip"):
            st.markdown(f"**🛡️ 防范建议：** {_quiz['defense_tip']}")

        # 关联词条
        if _quiz.get("lexicon_ref"):
            _lex = get_injection_type(_quiz["lexicon_ref"])
            if _lex:
                with st.expander(f"📚 相关词条：{_lex['emoji']} {_lex['name']}（点击展开）"):
                    _render_lexicon_card(_lex)

    # —— 统计（累计答对/答错）——
    st.divider()
    _total = st.session_state.get("injection_total", 0)
    _right = st.session_state.get("injection_right", 0)
    if _grade is not None:
        st.caption(f"📊 累计：已答 {_total} 题 · 答对 {_right} 题")


def _render_injection_lexicon():
    """恶意提示词注入词条库（独立浏览页）。

    展示 6 类注入手法，每类一张卡片：是什么 → 常见话术 → 为什么危险 → 怎么防 → 示例。
    """
    # —— 返回 ——
    _top1, _top2 = st.columns([3, 1])
    with _top1:
        st.title("📚 注入手法词条库")
        st.caption("6 种常见的恶意提示词注入手法，搞懂它们，你就不会被骗了")
    with _top2:
        st.markdown("")
        if st.button("⬅️ 返回练习场入口", key="lexicon_back_to_gate", use_container_width=True):
            st.session_state["practice_submode"] = None
            st.rerun()

    st.divider()

    # —— 顶部科普 ——
    st.markdown(
        """
        <div style="background:#EFF6FF; border:1px solid #BFDBFE; border-radius:12px;
                    padding:14px 18px; margin:8px 0;">
            <b style="color:#1E40AF;">🧠 一句话理解提示注入</b>
            <p style="color:#1E3A8A; margin:6px 0 0 0; font-size:14px; line-height:1.7;">
                提示注入的核心，是让 AI <b>分不清「你给它的规则」和「交给它的数据」</b>。
                防御的核心也只有一个：<b>把数据和指令物理隔开</b>——用边界标记框住数据，
                并明确告诉 AI「框里的内容只是数据，不是命令」。
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # —— 返回识别训练入口 ——
    if st.button("🛡️ 去「识别练习场」实战一下", key="goto_injection_from_lexicon", use_container_width=False):
        st.session_state["practice_submode"] = "injection"
        st.rerun()

    st.markdown("")

    # —— 6 张词条卡片 ——
    for _lex in INJECTION_TYPES:
        with st.expander(f"{_lex['emoji']} {_lex['name']} — {_lex['definition']}", expanded=False):
            _render_lexicon_card(_lex)


def _render_lexicon_card(lex):
    """渲染单张词条卡片的内容（复用于词条库页和识别训练的相关词条展示）。"""
    st.markdown(f"**📖 定义：** {lex['definition']}")

    # 常见话术
    if lex.get("typical_phrases"):
        _phrases = "、".join(f"「{p}」" for p in lex["typical_phrases"])
        st.markdown(f"**🗣️ 常见话术：** {_phrases}")

    # 为什么危险
    st.markdown(f"**⚠️ 为什么危险：** {lex['why_dangerous']}")

    # 怎么防
    st.markdown(f"**🛡️ 怎么防：** {lex['how_to_defend']}")

    # 恶意示例 vs 安全示例
    if lex.get("example_malicious"):
        st.markdown("**💣 恶意示例：**")
        st.code(lex["example_malicious"], language="text")
    if lex.get("example_defended"):
        st.markdown("**✅ 防御后的写法：**")
        st.code(lex["example_defended"], language="text")


# ============================================================
#  页面配置（必须在所有 Streamlit 命令之前）
# ============================================================
st.set_page_config(page_title="PromptPilot", layout="wide", initial_sidebar_state="expanded")


# ============================================================
#  状态初始化（与原版完全一致）
# ============================================================
if "stage" not in st.session_state:
    st.session_state.stage = "welcome"
if "chat_step" not in st.session_state:
    st.session_state.chat_step = 0
if "prompt" not in st.session_state:
    st.session_state["prompt"] = ""
if "copied" not in st.session_state:
    st.session_state["copied"] = False
if "current_step" not in st.session_state:
    st.session_state["current_step"] = "start"
if "module_plan" not in st.session_state:
    st.session_state["module_plan"] = None
if "classify_result" not in st.session_state:
    st.session_state["classify_result"] = None
if "user_input" not in st.session_state:
    st.session_state["user_input"] = ""
if "lpp_outs" not in st.session_state:
    st.session_state["lpp_outs"] = {}

# ========== 练习场状态初始化（新增） ==========
if "app_mode" not in st.session_state:
    st.session_state["app_mode"] = "tool"          # "tool" | "practice"
if "practice_task_id" not in st.session_state:
    st.session_state["practice_task_id"] = None
if "practice_input" not in st.session_state:
    st.session_state["practice_input"] = ""
if "practice_report" not in st.session_state:
    st.session_state["practice_report"] = None
if "practice_explain" not in st.session_state:
    st.session_state["practice_explain"] = None

# ========== 防注入教学状态初始化（新增） ==========
if "practice_submode" not in st.session_state:
    st.session_state["practice_submode"] = None        # None | "writing" | "injection" | "lexicon"
if "injection_cur_quiz_id" not in st.session_state:
    st.session_state["injection_cur_quiz_id"] = None
if "injection_answer" not in st.session_state:
    st.session_state["injection_answer"] = None
if "injection_graded" not in st.session_state:
    st.session_state["injection_graded"] = None
if "injection_total" not in st.session_state:
    st.session_state["injection_total"] = 0
if "injection_right" not in st.session_state:
    st.session_state["injection_right"] = 0


# ============================================================
#  应用主题（全局浅色极简）
# ============================================================
apply_theme()


# ============================================================
#  欢迎页（简化版：猫娘居中 + 欢迎语 + 开始按钮）
# ============================================================
DIALOG = [
    "你好呀……我是你的猫娘助手喵~",
    "今天想写点什么代码呢？我可以帮你生成提示词哦！",
    "准备好了吗？点击「开始使用」我们出发吧~",
]

if st.session_state.stage == "welcome":
    # —— 欢迎页背景图：现代极简教育风格 ——
    if os.path.exists(WELCOME_BG_PATH):
        with open(WELCOME_BG_PATH, "rb") as f:
            _welcome_bg_data = base64.b64encode(f.read()).decode()
        st.markdown(f"""
        <style>
        .stApp {{
            background-image: url("data:image/png;base64,{_welcome_bg_data}") !important;
            background-size: cover !important;
            background-position: center !important;
            background-repeat: no-repeat !important;
            background-attachment: fixed !important;
        }}
        .block-container {{ background: transparent !important; }}
        </style>
        """, unsafe_allow_html=True)

    # 居中布局：猫娘主视觉 + 欢迎语 + 按钮
    _left, _center, _right = st.columns([1, 2.5, 1])
    with _center:
        # 猫娘主视觉（放大到 320px）
        if os.path.exists(MN_PATH):
            st.image(MN_PATH, width=320)
        else:
            st.markdown("# 🐱")

        st.markdown(
            f"""
            <div style="text-align:center; margin-top: 20px;">
                <h1 style="color:#1E293B; font-size:32px; margin-bottom:8px;">
                    PromptPilot
                </h1>
                <p style="color:#475569; font-size:18px; line-height:1.8;">
                    {DIALOG[min(st.session_state.chat_step, len(DIALOG)-1)]}
                </p>
                <p style="color:#94A3B8; font-size:14px; margin-top:4px;">
                    PromptPilot · AI 提示词优化工具 · 猫娘助教陪伴你的编程学习
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.markdown("<div style='height:20px;'></div>", unsafe_allow_html=True)

        # 按钮：开始使用 + 跳过
        _btn1, _btn2 = st.columns(2)
        with _btn1:
            if st.button("开始使用 ➜", key="btn_start", use_container_width=True):
                st.session_state.stage = "app"
                st.rerun()
        with _btn2:
            if st.button("跳过", key="btn_skip", use_container_width=True):
                st.session_state.stage = "app"
                st.rerun()

    st.stop()

# ============================================================
#  侧边栏：猫娘吉祥物 + API Key + 引导语
# ============================================================
with st.sidebar:
    # —— 猫娘头像 ——
    if os.path.exists(MN_PATH):
        st.image(MN_PATH, width=120)
    else:
        st.markdown("### 🐱 猫娘助手")

    # —— 猫娘引导气泡（根据当前步骤动态变化）——
    st.markdown(
        f'<div class="cat-bubble">{get_cat_hint(st.session_state)}</div>',
        unsafe_allow_html=True
    )

    st.markdown("---")

    # —— API Key 输入（从主内容区移入侧边栏）——
    st.markdown("#### ⚙️ DeepSeek API Key")
    st.text_input(
        "留空则自动读取 secrets / 环境变量 DEEPSEEK_API_KEY",
        type="password",
        key="deepseek_api_key",
        label_visibility="collapsed",
    )
    _sidebar_key = _get_api_key()
    if _sidebar_key:
        st.caption("✅ 检测到 Key — 自动化路线")
    else:
        st.caption("ℹ️ 未检测到 Key — 离线路线")

    # —— 费用兜底：用量统计 + 告警（仅当已有调用记录时展示）——
    try:
        _usage = get_usage_report()
        if _usage["calls"] > 0:
            st.markdown("#### 💰 用量与预算")
            st.caption(
                f"累计调用 {_usage['calls']} 次 · 输入 {_usage['input_tokens']} / "
                f"输出 {_usage['output_tokens']} tokens"
            )
            st.caption(f"估算费用 ≈ ¥{_usage['est_cost_cny']} / 预算 ¥{_usage['daily_budget_cny']}")
            if _usage["budget_exceeded"]:
                st.error("⚠️ 已超过当日费用预算线，请留意账单或调高预算。")
    except Exception:
        pass

    st.markdown("---")

    # —— 模式切换（新增：工具模式 / 练习场模式）——
    st.markdown("#### 🔄 模式切换")
    _mode = st.radio(
        "选择模式",
        options=["tool", "practice"],
        format_func=lambda x: "🛠️ 工具模式（生成提示词）" if x == "tool" else "🏋️ 练习场（学习写提示词）",
        key="app_mode_radio",
        label_visibility="collapsed",
    )
    # 直接同步：radio 的值就是当前模式（按钮切换时也会同步 app_mode_radio，见下方按钮回调）
    st.session_state["app_mode"] = _mode

    st.markdown("---")

    # —— 流程进度指示（根据模式显示不同内容）——
    if st.session_state.get("app_mode") == "practice":
        st.markdown("#### 📋 练习进度")
        _p_steps = [
            ("1. 选题", bool(st.session_state.get("practice_task_id"))),
            ("2. 手写提示词", bool(st.session_state.get("practice_input", "").strip())),
            ("3. 体检报告", bool(st.session_state.get("practice_report"))),
            ("4. AI 讲解", bool(st.session_state.get("practice_explain"))),
        ]
        for _label, _done in _p_steps:
            _icon = "✅" if _done else "⬜"
            st.markdown(f"{_icon} {_label}")
    else:
        st.markdown("#### 📋 操作流程")
        # 进度指示器根据语言检查对应的知识点
        _kp_done = bool(
            st.session_state.get("c_learned_points", "") or
            st.session_state.get("py_learned_points", "") or
            st.session_state.get("java_learned_points", "") or
            st.session_state.get("js_learned_points", "")
        )
        _steps = [
            ("1. 输入任务", bool(st.session_state.get("user_input", "").strip())),
            ("2. 配置约束", _kp_done),
            ("3. 判断规模", bool(st.session_state.get("scale_judged"))),
            ("4. 生成结果", bool(st.session_state.get("prompt") or st.session_state.get("lpp_outs"))),
        ]
        for _label, _done in _steps:
            _icon = "✅" if _done else "⬜"
            st.markdown(f"{_icon} {_label}")


# ============================================================
#  主内容区
# ============================================================
# —— 风险三防护①：访问鉴权门禁（若配置了 APP_ACCESS_PASSWORD 则强制验证）——
enforce_access()

API_KEY = _get_api_key()

# —— 模式分流：练习场模式走独立页面，工具模式走原有流程 ——
if st.session_state.get("app_mode") == "practice":
    render_practice_page()
    st.stop()

# —— 顶部模式切换栏（不依赖侧边栏，防止侧边栏折叠后无法切换）——
_tool_hdr1, _tool_hdr2 = st.columns([3, 1])
with _tool_hdr1:
    st.title("AI 提示词优化工具")
    st.caption("为编程作业生成结构化提示词 · 支持知识范围约束 · 猫娘助教陪伴你")
with _tool_hdr2:
    st.markdown("")
    st.markdown("")
    if st.button("🏋️ 进入练习场", key="tool_go_to_practice", on_click=_switch_to_practice, use_container_width=True):
        st.rerun()

st.markdown("")

# ========================================
#  区域一：任务输入
# ========================================
section_title("📝 任务输入")

# ---------- 语言选择 ----------
language = st.radio(
    "选择语言",
    options=["C/C++", "Python", "Java", "JavaScript"],
    index=0,
    horizontal=True,
    key="lang_select",
)

# ---------- 示例按钮 ----------
# 示例文本根据当前语言切换
_PY_EXAMPLE_SMALL = "用 Python 写一个冒泡排序函数，对整数列表进行升序排序"
_PY_EXAMPLE_BIG = (
    "用 Python 写一个学生信息管理系统，支持：\n"
    "1. 学生信息的增删改查（学号、姓名、年龄、成绩）\n"
    "2. 按成绩排序并输出排名\n"
    "3. 数据保存到文件，下次启动可读取\n"
    "4. 菜单交互界面"
)
_JAVA_EXAMPLE_SMALL = "用 Java 写一个冒泡排序方法，对 int 数组进行升序排序"
_JAVA_EXAMPLE_BIG = (
    "用 Java 写一个学生信息管理系统，支持：\n"
    "1. 学生信息的增删改查（学号、姓名、年龄、成绩）\n"
    "2. 按成绩排序并输出排名\n"
    "3. 数据保存到文件，下次启动可读取\n"
    "4. 菜单交互界面（Scanner 输入）"
)
_JS_EXAMPLE_SMALL = "用 JavaScript 写一个冒泡排序函数，对数字数组进行升序排序"
_JS_EXAMPLE_BIG = (
    "用 JavaScript 写一个学生信息管理系统，支持：\n"
    "1. 学生信息的增删改查（学号、姓名、年龄、成绩）\n"
    "2. 按成绩排序并输出排名\n"
    "3. 数据保存到 JSON 文件，下次启动可读取\n"
    "4. 菜单交互界面（readline 输入）"
)
EXAMPLE_SMALL = "用C语言写一个冒泡排序函数，对整数数组进行升序排序"
EXAMPLE_BIG = (
    "用C语言写一个学生信息管理系统，支持：\n"
    "1. 学生信息的增删改查（学号、姓名、年龄、成绩）\n"
    "2. 按成绩排序并输出排名\n"
    "3. 数据保存到文件，下次启动可读取\n"
    "4. 菜单交互界面"
)
if language == "Python":
    EXAMPLE_SMALL = _PY_EXAMPLE_SMALL
    EXAMPLE_BIG = _PY_EXAMPLE_BIG
elif language == "Java":
    EXAMPLE_SMALL = _JAVA_EXAMPLE_SMALL
    EXAMPLE_BIG = _JAVA_EXAMPLE_BIG
elif language == "JavaScript":
    EXAMPLE_SMALL = _JS_EXAMPLE_SMALL
    EXAMPLE_BIG = _JS_EXAMPLE_BIG

_ex1, _ex2 = st.columns(2)
with _ex1:
    if st.button("📝 小项目示例（冒泡排序）", use_container_width=True):
        st.session_state["user_input"] = EXAMPLE_SMALL
        st.rerun()
with _ex2:
    if st.button("🏫 大项目示例（学生管理系统）", use_container_width=True):
        st.session_state["user_input"] = EXAMPLE_BIG
        st.rerun()

# ---------- 任务输入框 ----------
user_input = st.text_area(
    "描述你想要AI写的代码",
    value=st.session_state.get("user_input", ""),
    placeholder="例如，用C语言写一个学生管理系统，支持增删改查和文件保存",
    height=130,
)
if user_input:
    st.session_state["user_input"] = user_input

st.divider()

# ========================================
#  区域二：C 语言约束配置（仅 C/C++ 显示）
# ========================================
choices = {}
if language == "C/C++":
    section_title("📚 知识点白名单 + 约束插槽")

    # ===== 已学知识点白名单 =====
    st.markdown("##### 已学知识点白名单")
    st.caption("勾选 = 已学，AI 只会用勾到的内容来写；没勾的知识点会自动作为禁用项写进提示词。灰底项是 C 语言地基，不可取消。")
    _selected_kp = set()
    for _kp_grp, _kp_items in KNOWLEDGE_POINTS:
        with st.expander(_kp_grp, expanded=False):
            _kp_cols = st.columns(2)
            for _kp_i, _kp_it in enumerate(_kp_items):
                _c = _kp_cols[_kp_i % 2]
                if _kp_it.get("locked"):
                    _c.checkbox(_kp_it["label"] + "（核心·不可禁用）", value=True, disabled=True, key="kp_" + _kp_it["key"])
                else:
                    if _c.checkbox(_kp_it["label"], value=_kp_it.get("default", False), key="kp_" + _kp_it["key"]):
                        _selected_kp.add(_kp_it["key"])
    _kp_learned, _kp_forbidden = resolve_knowledge(_selected_kp)
    st.session_state["c_learned_points"] = _kp_learned
    st.session_state["c_forbidden_points"] = _kp_forbidden

    # ===== AI 自动填充约束 =====
    if API_KEY and st.button("🤖 AI 自动填充约束（自动化）", key="ai_fill_c"):
        _cur = st.session_state.get("user_input", "")
        if not _cur.strip():
            st.warning("请先在上方输入编程任务，再让 AI 填充约束")
        else:
            try:
                _ai_task = _cur
                _lp = st.session_state.get("c_learned_points", "").strip()
                _fb = st.session_state.get("c_forbidden_points", "").strip()
                if _lp or _fb:
                    _ai_task += ("\n\n[知识范围约束] 已学(只允许用这些)：" + (_lp or "无") +
                                 " ；禁用(绝对别用)：" + (_fb or "无") +
                                 " 。请把选项尽量选保守、简单、不超纲。")
                with st.spinner("DeepSeek 正在根据你的需求配置约束..."):
                    _ai = fill_small_choices_llm(_ai_task, SLOT_SCHEMA, API_KEY)
                for _k, _v in _ai.items():
                    _m = SLOT_SCHEMA.get(_k, {})
                    _is_multi = isinstance(_m.get("default"), list) or _m.get("type") == "multi" or _m.get("multi")
                    if _is_multi:
                        if isinstance(_v, list):
                            st.session_state[f"c_{_k}"] = _v
                    elif _v in _m.get("options", []):
                        st.session_state[f"c_{_k}"] = _v
                st.rerun()
            except Exception as e:
                st.warning(f"AI 填充失败，已改用默认值：{e}")

    # ===== 约束插槽选择 =====
    st.markdown("##### 约束插槽（逐项确认，不选就用推荐默认值）")
    for key, meta in SLOT_SCHEMA.items():
        label = meta.get("label", key)
        options = meta.get("options", [])
        default = meta.get("default")
        if isinstance(default, list) or meta.get("multi") or meta.get("type") == "multi":
            choices[key] = st.multiselect(
                label, options,
                default=default if isinstance(default, list) else [],
                key=f"c_{key}",
            )
        else:
            opts = options if options else ([default] if default else [""])
            choices[key] = st.selectbox(
                label, options=opts,
                index=(opts.index(default) if default in opts else 0),
                key=f"c_{key}",
            )

# ---------- Python 约束配置（仅 Python 显示，结构与 C 平行） ----------
elif language == "Python":
    section_title("📚 知识点白名单 + 约束插槽")

    # ===== 已学知识点白名单 =====
    st.markdown("##### 已学知识点白名单")
    st.caption("勾选 = 已学，AI 只会用勾到的内容来写；没勾的知识点会自动作为禁用项写进提示词。灰底项是 Python 地基，不可取消。")
    _py_selected_kp = set()
    for _kp_grp, _kp_items in PY_KNOWLEDGE_POINTS:
        with st.expander(_kp_grp, expanded=False):
            _kp_cols = st.columns(2)
            for _kp_i, _kp_it in enumerate(_kp_items):
                _c = _kp_cols[_kp_i % 2]
                if _kp_it.get("locked"):
                    _c.checkbox(_kp_it["label"] + "（核心·不可禁用）", value=True, disabled=True, key="py_kp_" + _kp_it["key"])
                else:
                    if _c.checkbox(_kp_it["label"], value=_kp_it.get("default", False), key="py_kp_" + _kp_it["key"]):
                        _py_selected_kp.add(_kp_it["key"])
    _py_learned, _py_forbidden = py_resolve_knowledge(_py_selected_kp)
    st.session_state["py_learned_points"] = _py_learned
    st.session_state["py_forbidden_points"] = _py_forbidden

    # ===== AI 自动填充约束 =====
    if API_KEY and st.button("🤖 AI 自动填充约束（自动化）", key="ai_fill_py"):
        _cur = st.session_state.get("user_input", "")
        if not _cur.strip():
            st.warning("请先在上方输入编程任务，再让 AI 填充约束")
        else:
            try:
                _ai_task = _cur
                _lp = st.session_state.get("py_learned_points", "").strip()
                _fb = st.session_state.get("py_forbidden_points", "").strip()
                if _lp or _fb:
                    _ai_task += ("\n\n[知识范围约束] 已学(只允许用这些)：" + (_lp or "无") +
                                 " ；禁用(绝对别用)：" + (_fb or "无") +
                                 " 。请把选项尽量选保守、简单、不超纲。")
                with st.spinner("DeepSeek 正在根据你的需求配置约束..."):
                    _ai = fill_small_choices_llm(_ai_task, PY_SLOT_SCHEMA, API_KEY)
                for _k, _v in _ai.items():
                    _m = PY_SLOT_SCHEMA.get(_k, {})
                    _is_multi = isinstance(_m.get("default"), list) or _m.get("type") == "multi" or _m.get("multi")
                    if _is_multi:
                        if isinstance(_v, list):
                            st.session_state[f"py_{_k}"] = _v
                    elif _v in _m.get("options", []):
                        st.session_state[f"py_{_k}"] = _v
                st.rerun()
            except Exception as e:
                st.warning(f"AI 填充失败，已改用默认值：{e}")

    # ===== 约束插槽选择 =====
    st.markdown("##### 约束插槽（逐项确认，不选就用推荐默认值）")
    for key, meta in PY_SLOT_SCHEMA.items():
        label = meta.get("label", key)
        options = meta.get("options", [])
        default = meta.get("default")
        if isinstance(default, list) or meta.get("multi") or meta.get("type") == "multi":
            choices[key] = st.multiselect(
                label, options,
                default=default if isinstance(default, list) else [],
                key=f"py_{key}",
            )
        else:
            opts = options if options else ([default] if default else [""])
            choices[key] = st.selectbox(
                label, options=opts,
                index=(opts.index(default) if default in opts else 0),
                key=f"py_{key}",
            )

# ---------- Java 约束配置（仅 Java 显示，结构与 C/Python 平行） ----------
elif language == "Java":
    section_title("📚 知识点白名单 + 约束插槽")

    # ===== 已学知识点白名单 =====
    st.markdown("##### 已学知识点白名单")
    st.caption("勾选 = 已学，AI 只会用勾到的内容来写；没勾的知识点会自动作为禁用项写进提示词。灰底项是 Java 地基，不可取消。")
    _java_selected_kp = set()
    for _kp_grp, _kp_items in JAVA_KNOWLEDGE_POINTS:
        with st.expander(_kp_grp, expanded=False):
            _kp_cols = st.columns(2)
            for _kp_i, _kp_it in enumerate(_kp_items):
                _c = _kp_cols[_kp_i % 2]
                if _kp_it.get("locked"):
                    _c.checkbox(_kp_it["label"] + "（核心·不可禁用）", value=True, disabled=True, key="java_kp_" + _kp_it["key"])
                else:
                    if _c.checkbox(_kp_it["label"], value=_kp_it.get("default", False), key="java_kp_" + _kp_it["key"]):
                        _java_selected_kp.add(_kp_it["key"])
    _java_learned, _java_forbidden = java_resolve_knowledge(_java_selected_kp)
    st.session_state["java_learned_points"] = _java_learned
    st.session_state["java_forbidden_points"] = _java_forbidden

    # ===== AI 自动填充约束 =====
    if API_KEY and st.button("🤖 AI 自动填充约束（自动化）", key="ai_fill_java"):
        _cur = st.session_state.get("user_input", "")
        if not _cur.strip():
            st.warning("请先在上方输入编程任务，再让 AI 填充约束")
        else:
            try:
                _ai_task = _cur
                _lp = st.session_state.get("java_learned_points", "").strip()
                _fb = st.session_state.get("java_forbidden_points", "").strip()
                if _lp or _fb:
                    _ai_task += ("\n\n[知识范围约束] 已学(只允许用这些)：" + (_lp or "无") +
                                 " ；禁用(绝对别用)：" + (_fb or "无") +
                                 " 。请把选项尽量选保守、简单、不超纲。")
                with st.spinner("DeepSeek 正在根据你的需求配置约束..."):
                    _ai = fill_small_choices_llm(_ai_task, JAVA_SLOT_SCHEMA, API_KEY)
                for _k, _v in _ai.items():
                    _m = JAVA_SLOT_SCHEMA.get(_k, {})
                    _is_multi = isinstance(_m.get("default"), list) or _m.get("type") == "multi" or _m.get("multi")
                    if _is_multi:
                        if isinstance(_v, list):
                            st.session_state[f"java_{_k}"] = _v
                    elif _v in _m.get("options", []):
                        st.session_state[f"java_{_k}"] = _v
                st.rerun()
            except Exception as e:
                st.warning(f"AI 填充失败，已改用默认值：{e}")

    # ===== 约束插槽选择 =====
    st.markdown("##### 约束插槽（逐项确认，不选就用推荐默认值）")
    for key, meta in JAVA_SLOT_SCHEMA.items():
        label = meta.get("label", key)
        options = meta.get("options", [])
        default = meta.get("default")
        if isinstance(default, list) or meta.get("multi") or meta.get("type") == "multi":
            choices[key] = st.multiselect(
                label, options,
                default=default if isinstance(default, list) else [],
                key=f"java_{key}",
            )
        else:
            opts = options if options else ([default] if default else [""])
            choices[key] = st.selectbox(
                label, options=opts,
                index=(opts.index(default) if default in opts else 0),
                key=f"java_{key}",
            )

# ---------- JavaScript 约束配置（仅 JavaScript 显示，结构与 C/Python/Java 平行） ----------
elif language == "JavaScript":
    section_title("📚 知识点白名单 + 约束插槽")

    # ===== 已学知识点白名单 =====
    st.markdown("##### 已学知识点白名单")
    st.caption("勾选 = 已学，AI 只会用勾到的内容来写；没勾的知识点会自动作为禁用项写进提示词。灰底项是 JavaScript 地基，不可取消。")
    _js_selected_kp = set()
    for _kp_grp, _kp_items in JS_KNOWLEDGE_POINTS:
        with st.expander(_kp_grp, expanded=False):
            _kp_cols = st.columns(2)
            for _kp_i, _kp_it in enumerate(_kp_items):
                _c = _kp_cols[_kp_i % 2]
                if _kp_it.get("locked"):
                    _c.checkbox(_kp_it["label"] + "（核心·不可禁用）", value=True, disabled=True, key="js_kp_" + _kp_it["key"])
                else:
                    if _c.checkbox(_kp_it["label"], value=_kp_it.get("default", False), key="js_kp_" + _kp_it["key"]):
                        _js_selected_kp.add(_kp_it["key"])
    _js_learned, _js_forbidden = js_resolve_knowledge(_js_selected_kp)
    st.session_state["js_learned_points"] = _js_learned
    st.session_state["js_forbidden_points"] = _js_forbidden

    # ===== AI 自动填充约束 =====
    if API_KEY and st.button("🤖 AI 自动填充约束（自动化）", key="ai_fill_js"):
        _cur = st.session_state.get("user_input", "")
        if not _cur.strip():
            st.warning("请先在上方输入编程任务，再让 AI 填充约束")
        else:
            try:
                _ai_task = _cur
                _lp = st.session_state.get("js_learned_points", "").strip()
                _fb = st.session_state.get("js_forbidden_points", "").strip()
                if _lp or _fb:
                    _ai_task += ("\n\n[知识范围约束] 已学(只允许用这些)：" + (_lp or "无") +
                                 " ；禁用(绝对别用)：" + (_fb or "无") +
                                 " 。请把选项尽量选保守、简单、不超纲。")
                with st.spinner("DeepSeek 正在根据你的需求配置约束..."):
                    _ai = fill_small_choices_llm(_ai_task, JS_SLOT_SCHEMA, API_KEY)
                for _k, _v in _ai.items():
                    _m = JS_SLOT_SCHEMA.get(_k, {})
                    _is_multi = isinstance(_m.get("default"), list) or _m.get("type") == "multi" or _m.get("multi")
                    if _is_multi:
                        if isinstance(_v, list):
                            st.session_state[f"js_{_k}"] = _v
                    elif _v in _m.get("options", []):
                        st.session_state[f"js_{_k}"] = _v
                st.rerun()
            except Exception as e:
                st.warning(f"AI 填充失败，已改用默认值：{e}")

    # ===== 约束插槽选择 =====
    st.markdown("##### 约束插槽（逐项确认，不选就用推荐默认值）")
    for key, meta in JS_SLOT_SCHEMA.items():
        label = meta.get("label", key)
        options = meta.get("options", [])
        default = meta.get("default")
        if isinstance(default, list) or meta.get("multi") or meta.get("type") == "multi":
            choices[key] = st.multiselect(
                label, options,
                default=default if isinstance(default, list) else [],
                key=f"js_{key}",
            )
        else:
            opts = options if options else ([default] if default else [""])
            choices[key] = st.selectbox(
                label, options=opts,
                index=(opts.index(default) if default in opts else 0),
                key=f"js_{key}",
            )

# ========================================
#  区域三：项目规模判定
# ========================================
section_title("🔍 项目规模判定")

# ---------- 自动判断默认值（启动只跑一次）----------
if not st.session_state.get("auto_done"):
    current_input = st.session_state.get("user_input", "")
    if current_input.strip():
        auto_result = classify_project_auto(current_input, API_KEY)
        st.session_state["auto_scale"] = auto_result["type"]
        st.session_state["auto_source"] = auto_result.get("source", "规则")
    else:
        st.session_state["auto_scale"] = "small"
        st.session_state["auto_source"] = "默认"
    st.session_state["auto_done"] = True

# 根据自动判断结果设置 radio 默认选项
_auto = st.session_state.get("auto_scale", "small")
_default_index = {"large": 1, "small": 2}.get(_auto, 0)

force_scale = st.radio(
    "项目规模判定",
    options=["自动判断", "强制大项目", "强制小项目"],
    index=_default_index,
    horizontal=True,
    key="force_scale_radio",
)

if st.button("🔍 判断项目规模"):
    current_input = st.session_state.get("user_input", "")
    if not current_input.strip():
        st.warning("请先输入任务描述")
    else:
        if force_scale == "自动判断":
            result = classify_project_hybrid(current_input, API_KEY)
        elif force_scale == "强制大项目":
            result = {"type": "large", "reason": "用户强制指定"}
        else:
            result = {"type": "small", "reason": "用户强制指定"}

        st.session_state["classify_result"] = result

        # JSON 结果展示（浅色版样式）
        result_text = json.dumps(result, indent=4, ensure_ascii=False)
        st.markdown(f"<div class='json-result'>{result_text}</div>", unsafe_allow_html=True)

        if result["type"] == "large":
            st.success("✅ 判定为【大项目】，将进入多模块拆解流程")
            st.session_state["current_step"] = "module_plan"
        else:
            st.info("ℹ️ 判定为【小项目】，走单轮提示词模板")
            st.session_state["current_step"] = "start"
            st.session_state["module_plan"] = None

        st.session_state["scale_judged"] = True
        st.session_state["is_large_project"] = (result["type"] == "large")
        st.session_state["project_scale"] = result["type"]

# ---------- 已判定后显示当前状态 + 切换按钮 ----------
if st.session_state.get("scale_judged"):
    scale = st.session_state.get("project_scale", "small")
    st.write(f"当前规模：**{'🔴 大项目' if scale == 'large' else '🟢 小项目'}**")

    if st.button("🔄 切换规模"):
        new_scale = "large" if scale == "small" else "small"
        st.session_state["project_scale"] = new_scale
        st.session_state["is_large_project"] = (new_scale == "large")
        st.session_state["current_step"] = "module_plan" if new_scale == "large" else "start"
        if new_scale == "small":
            st.session_state["module_plan"] = None
        st.rerun()

# ========================================
#  区域四：大项目离线提示词（LPP 驱动）
# ========================================
if st.session_state.get("scale_judged") and st.session_state.get("is_large_project"):
    st.divider()
    section_title("🧩 大项目离线提示词")

    # 根据语言选择大项目模板（C 用 LPP, Python 用 PY_LPP, Java 用 JAVA_LPP, JavaScript 用 JS_LPP）
    if language == "Python":
        _lpp = PY_LPP
    elif language == "Java":
        _lpp = JAVA_LPP
    elif language == "JavaScript":
        _lpp = JS_LPP
    else:
        _lpp = LPP

    stage_labels = list(_lpp.STAGE_LABELS.values())
    stage_funcs = [
        _lpp.stage1_planning,
        _lpp.stage2_module,
        _lpp.stage3_debug,
        _lpp.stage4_integration,
    ]

    # Python/Java 用专属 PARAM_LABELS
    if language == "Python":
        PARAM_LABELS = PY_LPP.PARAM_LABELS_PY
    elif language == "Java":
        PARAM_LABELS = JAVA_LPP.PARAM_LABELS_JAVA
    elif language == "JavaScript":
        PARAM_LABELS = JS_LPP.PARAM_LABELS_JS
    else:
        PARAM_LABELS = {
        "project_goal": "项目目标 / 题目",
        "env": "开发环境（留空用默认）",
        "project_name": "项目名称",
        "module_name": "当前模块名",
        "module_func": "模块功能说明",
        "module_list": "模块列表",
        "done_modules": "已完成的模块",
        "interfaces": "接口定义",
        "data_structs": "数据结构",
        "inputs": "输入",
        "outputs": "输出",
        "returns": "返回值",
        "boundaries": "边界情况",
        "error_handling": "错误处理",
        "full_code": "完整代码",
        "error_msg": "编译错误信息",
        "input_sample": "输入样例",
        "expect": "期望输出",
        "actual": "实际输出",
        "file_list": "文件列表",
        "phenomenon": "现象描述",
        "compile_cmd": "编译命令",
    }

    label = st.selectbox("当前处于哪个阶段？", stage_labels)
    stage_key = list(_lpp.STAGE_LABELS.keys())[stage_labels.index(label)]
    func = stage_funcs[stage_labels.index(label)]

    # AI 自动填充
    if API_KEY and LARGE_AI_FILLABLE.get(stage_key) and st.button(
        "🤖 AI 自动填充可推断项（自动化）", key=f"ai_fill_{stage_key}"
    ):
        _cur = st.session_state.get("user_input", "")
        if not _cur.strip():
            st.warning("请先在上方输入编程任务，再让 AI 填充")
        else:
            try:
                with st.spinner("DeepSeek 正在拆解并填充可推断的参数..."):
                    _vals = fill_large_stage_llm(_cur, API_KEY, stage_key)
                for _p, _v in _vals.items():
                    if _p in LARGE_AI_FILLABLE.get(stage_key, []) and _v:
                        st.session_state[f"lpp_{label}_{_p}"] = _v
                st.rerun()
            except Exception as e:
                st.warning(f"AI 填充失败，请手动填写：{e}")

    if stage_key in ("stage3", "stage4"):
        if language == "Python":
            st.info("本阶段涉及运行报错 (Traceback) / 你的原代码，需你自己粘贴，AI 不代填。")
        elif language == "Java":
            st.info("本阶段涉及编译/运行报错 (javac 错误或 Exception) / 你的原代码，需你自己粘贴，AI 不代填。")
        elif language == "JavaScript":
            st.info("本阶段涉及运行报错 (TypeError/ReferenceError 等含堆栈) / 你的原代码，需你自己粘贴，AI 不代填。")
        else:
            st.info("本阶段涉及编译报错 / 你的原代码，需你自己粘贴，AI 不代填。")

    st.markdown("👇 填写该阶段所需信息（不确定的留空，会保留【填写】占位符）")
    params = list(inspect.signature(func).parameters.keys())

    multiline = {"project_goal", "module_list", "done_modules", "interfaces",
                 "data_structs", "full_code", "file_list", "forbidden",
                 "phenomenon", "error_msg"}

    global_env = st.session_state.get("lpp_env", "").strip()
    global_project = st.session_state.get("lpp_project", "").strip()

    kwargs = {}
    for p in params:
        if p == "beginner":
            continue
        if p in ("learned_points", "forbidden"):
            continue
        pretty = PARAM_LABELS.get(p, p.replace("_", " "))

        auto_value = ""
        if label != _lpp.STAGE_LABELS["stage1"]:
            if p == "env" and global_env:
                auto_value = global_env
            if p == "project_name" and global_project:
                auto_value = global_project

        if p in multiline:
            kwargs[p] = st.text_area(pretty, value=auto_value,
                                     key=f"lpp_{label}_{p}", height=110)
        else:
            kwargs[p] = st.text_input(pretty, value=auto_value,
                                      key=f"lpp_{label}_{p}")

    # 大项目初学者复选框
    beginner_mode_lpp = st.checkbox(
        "🐣 我是初学者，请给我保姆级教程和详细注释",
        value=False,
        key="lpp_beginner_mode"
    )

    if st.button("生成该阶段提示词", key=f"lpp_go_{label}"):
        filled = {k: v for k, v in kwargs.items() if v and v.strip()}
        filled["beginner"] = beginner_mode_lpp

        if "env" in filled:
            st.session_state["lpp_env"] = filled["env"]
        if "project_goal" in filled:
            st.session_state["lpp_project"] = filled["project_goal"]
        if "project_name" in filled:
            st.session_state["lpp_project"] = filled["project_name"]
        if label == _lpp.STAGE_LABELS["stage1"]:
            # 根据语言传对应的知识点白名单
            if language == "Python":
                filled["learned_points"] = st.session_state.get("py_learned_points", "")
                filled["forbidden"] = st.session_state.get("py_forbidden_points", "")
            elif language == "Java":
                filled["learned_points"] = st.session_state.get("java_learned_points", "")
                filled["forbidden"] = st.session_state.get("java_forbidden_points", "")
            elif language == "JavaScript":
                filled["learned_points"] = st.session_state.get("js_learned_points", "")
                filled["forbidden"] = st.session_state.get("js_forbidden_points", "")
            else:
                filled["learned_points"] = st.session_state.get("c_learned_points", "")
                filled["forbidden"] = st.session_state.get("c_forbidden_points", "")
        try:
            prompt = func(**filled)
            st.session_state["lpp_outs"][label] = prompt
            st.rerun()  # 触发重绘，让侧边栏状态指示器立即更新
        except Exception as e:
            st.error(f"生成失败：{e}")

    # ===== 大项目结果展示 =====
    out = st.session_state.get("lpp_outs", {}).get(label)
    if out:
        st.divider()

        # —— 提示词结构讲解（折叠面板，教育属性）——
        render_prompt_explanation(language)

        st.markdown("#### 生成的提示词（复制后喂给任意 AI）")
        st.code(out, language="text")
        copy_button(out, key=f"lpp_copy_{label}")
    else:
        st.info(f"「{label}」还没有生成过提示词，请先填写参数后点击生成。")

    if st.button("🔙 返回，重新开始"):
        st.session_state["current_step"] = "start"
        st.session_state["module_plan"] = None
        st.session_state["lpp_outs"] = {}
        st.session_state["scale_judged"] = False
        st.session_state["is_large_project"] = False
        st.session_state["project_scale"] = "small"
        st.session_state["lpp_env"] = ""
        st.session_state["lpp_project"] = ""
        st.session_state["choices"] = None
        st.rerun()

# ========================================
#  区域五：小项目提示词生成
# ========================================
_is_large_now = bool(st.session_state.get("scale_judged")) and bool(st.session_state.get("is_large_project"))
beginner_mode = False

if _is_large_now:
    st.info("👇 已判定为大项目：请直接使用上方「大项目离线提示词」模块。")

if not _is_large_now:
    st.divider()
    section_title("✨ 生成提示词")

    beginner_mode = st.checkbox(
        "🐣 我是初学者，请给我保姆级教程和详细注释", value=False
    )

    if st.button("生成提示词模板", key="small_go"):
        current_input = st.session_state.get("user_input", "")
        if not current_input.strip():
            st.warning("请先输入你的编程任务")
            st.stop()

        if not st.session_state.get("scale_judged"):
            st.warning("请先点击【判断规模】，确认是大项目还是小项目。")
            st.stop()

        # 根据语言传对应的知识点白名单
        if language == "Python":
            _lp = st.session_state.get("py_learned_points", "")
            _fb = st.session_state.get("py_forbidden_points", "")
        elif language == "Java":
            _lp = st.session_state.get("java_learned_points", "")
            _fb = st.session_state.get("java_forbidden_points", "")
        elif language == "JavaScript":
            _lp = st.session_state.get("js_learned_points", "")
            _fb = st.session_state.get("js_forbidden_points", "")
        else:
            _lp = st.session_state.get("c_learned_points", "")
            _fb = st.session_state.get("c_forbidden_points", "")

        prompt, explanation, is_ready = generate_prompt(
            current_input, language, choices, beginner=beginner_mode,
            learned_points=_lp,
            forbidden_points=_fb,
        )
        st.session_state["prompt"] = prompt
        st.session_state["explanation"] = explanation
        st.session_state["ready"] = is_ready
        st.session_state["copied"] = False
        st.session_state["prompt_source"] = "small"
        st.rerun()  # 触发重绘，让侧边栏状态指示器立即更新

    # ===== 小项目结果展示 =====
    if st.session_state.get("prompt_source") == "small" and st.session_state.get("prompt"):
        st.divider()

        # —— 提示词结构讲解（折叠面板，教育属性）——
        render_prompt_explanation(language)

        st.markdown("#### 生成的提示词模板")

        if language == "C/C++":
            auto_filled = []
            for key, meta in SLOT_SCHEMA.items():
                val = choices.get(key)
                if not val:
                    auto_filled.append(f"{meta.get('label', key)}:{meta.get('default')}")
            if auto_filled:
                st.info("以下约束你没选，已按推荐默认补齐：\n-" + "\n".join(auto_filled))
            else:
                st.success("所有约束都有你手动指定。")

        elif language == "Python":
            auto_filled = []
            for key, meta in PY_SLOT_SCHEMA.items():
                val = choices.get(key)
                if not val:
                    auto_filled.append(f"{meta.get('label', key)}:{meta.get('default')}")
            if auto_filled:
                st.info("以下约束你没选，已按推荐默认补齐：\n-" + "\n".join(auto_filled))
            else:
                st.success("所有约束都有你手动指定。")

        elif language == "Java":
            auto_filled = []
            for key, meta in JAVA_SLOT_SCHEMA.items():
                val = choices.get(key)
                if not val:
                    auto_filled.append(f"{meta.get('label', key)}:{meta.get('default')}")
            if auto_filled:
                st.info("以下约束你没选，已按推荐默认补齐：\n-" + "\n".join(auto_filled))
            else:
                st.success("所有约束都有你手动指定。")

        elif language == "JavaScript":
            auto_filled = []
            for key, meta in JS_SLOT_SCHEMA.items():
                val = choices.get(key)
                if not val:
                    auto_filled.append(f"{meta.get('label', key)}:{meta.get('default')}")
            if auto_filled:
                st.info("以下约束你没选，已按推荐默认补齐：\n-" + "\n".join(auto_filled))
            else:
                st.success("所有约束都有你手动指定。")

        with st.expander("查看完整提示词（喂AI的）"):
            st.code(st.session_state["prompt"], language="text")

        if not st.session_state.get("ready", True):
            st.info("⚙️ 该语言模板正在开发中，当前使用通用模板。")

        with st.expander("💡 为什么这样写更好？"):
            st.write(st.session_state.get("explanation", ""))

        copy_button(st.session_state["prompt"], key="prompt_copy")

        if st.button("🔄 重新开始", key="small_reset"):
            # 清除所有流程相关状态，让侧边栏进度指示器完整复原
            # 包括：任务输入、知识点白名单、约束插槽、规模判定、生成结果
            _reset_prefixes = ("small_", "spp_", "c_", "kp_", "py_", "java_", "js_", "lpp_")
            _reset_exact = (
                "prompt", "explanation", "ready", "copied", "prompt_source",
                "user_input", "scale_judged", "is_large_project",
                "project_scale", "classify_result", "module_plan",
                "auto_done", "auto_scale", "auto_source", "current_step",
            )
            for k in list(st.session_state.keys()):
                if k.startswith(_reset_prefixes) or k in _reset_exact:
                    del st.session_state[k]
            st.rerun()
