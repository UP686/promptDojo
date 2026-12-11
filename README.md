# PromptDojo · 提示词工程教学平台

> 面向编程学习者与 AI 初学者的提示词工程（Prompt Engineering）教学与练习平台。通过「提示词生成工具 + 评分练习场 + 恶意注入识别教学」三大模块，帮助用户系统掌握如何写出高质量的 AI 提示词，并建立提示词安全意识。

---

## 一、项目简介

PromptDojo 是一个基于 **Python + Streamlit** 的交互式教学软件，核心定位是**「提示词工程教学」**。它不只是给你一个"提示词生成器"，而是通过**「知识 → 工具 → 练习 → 安全」**的闭环，让学习者真正掌握提示词工程的方法论。

| 模块 | 功能 | 对应文件 |
|------|------|----------|
| 提示词生成工具 | 按需求自动生成 C / Python / Java / JavaScript 的小项目与大项目提示词 | `main.py` + 各 `*_prompt_template.py` |
| 项目分类与规划 | 对用户需求做项目分类、模块规划、四阶段拆解 | `project_classifier.py` |
| 提示词评分练习场 | 9 维度规则评分 + 教学讲解，动手练习写提示词 | `prompt_scorer.py` |
| 恶意提示词注入识别 | 注入类型词条库 + 识别测验 + 硬性隔离防护 | `injection_lexicon.py`、`injection_quiz.py`、`prompt_guard.py` |

---

## 二、核心特性

### 1. 提示词生成（Prompt Generation）
- 支持 **4 种编程语言**：C、Python、Java、JavaScript
- 区分**小项目**（单个程序）与**大项目**（四阶段：需求分析 → 设计 → 实现 → 测试优化）
- 通过插槽（Slot）机制引导用户结构化地填写需求，避免遗漏关键信息

### 2. 提示词评分引擎（Prompt Scoring）
- **9 个评分维度**：角色定义、任务描述、输入输出、约束条件、输出格式、示例（Few-shot）、上下文、负面约束、语气风格
- **规则评分 + AI 讲解分层**：规则评分零依赖、毫秒级、确定性强；AI 讲解提供深度改进建议
- 每个维度配有教学说明（为什么重要）、正例、反例

### 3. 恶意提示词注入识别教学（Prompt Injection）
- 词条库覆盖多种注入类型（角色越狱、数据泄露、指令覆盖等）
- 识别测验（分难度），训练用户的注入识别能力
- **硬性隔离防护**：对注入内容做隔离处理，防止恶意指令影响 AI 行为

### 4. DeepSeek 大模型接入（可选）
- 项目分类、插槽自动填充、评分 AI 讲解均可调用 DeepSeek
- **不配置 API Key 也能使用全部离线功能**（规则评分、词条库、模板生成）

---

## 三、快速开始

### 环境要求
- Python 3.8+
- 建议使用虚拟环境（conda 或 venv）

### 安装与启动

```bash
# 1. 克隆仓库
git clone https://github.com/UP686/promptDojo.git
cd promptDojo

# 2. 创建并激活虚拟环境（推荐）
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

# 3. 安装依赖
pip install streamlit openai

# 4.（可选）配置 DeepSeek API Key
# 复制 .streamlit/secrets.toml 模板，填入你的 Key
# 不配置也能使用全部离线功能

# 5. 启动
streamlit run main.py
```

启动后，浏览器会自动打开 `http://localhost:8501`。

> **提示**：`.streamlit/secrets.toml` 已被 `.gitignore` 忽略，每个人的 API Key 各自本地填写，不会上传到仓库。

---

## 四、项目结构

```
promptDojo/
├── main.py                    # Streamlit 主程序（UI 入口）
├── project_classifier.py      # 项目分类 + 模块规划 + AI 讲解
├── prompt_scorer.py           # 提示词评分引擎（9 维度规则打分）
├── prompt_guard.py            # 注入硬性隔离防护
├── injection_lexicon.py       # 注入类型词条库
├── injection_quiz.py          # 注入识别测验
├── c_prompt_template.py       # C 语言提示词模板
├── py_prompt_template.py      # Python 提示词模板
├── java_template_prompt.py    # Java 提示词模板
├── js_template_prompt.py      # JavaScript 提示词模板
├── large_prompt.py            # 大项目四阶段模板（C）
├── py_large_prompt.py         # 大项目四阶段模板（Python）
├── java_large_prompt.py       # 大项目四阶段模板（Java）
├── js_large_prompt.py         # 大项目四阶段模板（JavaScript）
├── .streamlit/secrets.toml    # API Key 配置（已忽略，本地填写）
└── README.md
```

---

## 五、如何贡献

本项目采用 **Fork + Pull Request** 协作模式，代码合并前由审核员（UP686）审核。详细流程请见：

- **[CONTRIBUTING.md](./CONTRIBUTING.md)** — 代码提交规范与 PR 规范
- **[CONTRIBUTOR_GUIDE.md](./CONTRIBUTOR_GUIDE.md)** — 组员从 0 到提交 PR 的操作指南

---

## 六、许可证

本项目采用 [MIT License](./LICENSE)。

---

## 七、团队

- **UP686**（代码审核员 / 开发者）
- 团队成员（协作者）——见 [CONTRIBUTORS](https://github.com/UP686/promptDojo/graphs/contributors)
