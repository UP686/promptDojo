# 组员协作操作指南（CONTRIBUTOR_GUIDE.md）

> 这份指南写给 PromptDojo 团队的组员：从 0 开始，一步步完成「安装环境 → Fork 仓库 → 改代码 → 提交 PR」。全程手动操作，照着做即可。

---

## 目录

1. [前置准备：装好工具](#一前置准备装好工具)
2. [第一次：Fork 仓库并克隆到本地](#二第一次fork-仓库并克隆到本地)
3. [启动这个软件](#三启动这个软件)
4. [开发与提交代码](#四开发与提交代码)
5. [提交 Pull Request（交给负责人审核）](#五提交-pull-request交给负责人审核)
6. [后续：同步主仓库最新代码](#六后续同步主仓库最新代码)
7. [常见问题](#七常见问题)

---

## 一、前置准备：装好工具

你需要两个工具：

### 1. Git
- 下载地址：https://git-scm.com/download/win
- 一路 Next 默认安装即可
- 装完验证：打开 PowerShell 敲 `git --version`，显示版本号即成功

### 2. Python（3.8 或以上）
- 下载地址：https://www.python.org/downloads/
- 安装时**勾选 "Add Python to PATH"**

### 3. 一个 GitHub 账号
- 去 https://github.com 注册，记住你的**用户名**

---

## 二、第一次：Fork 仓库并克隆到本地

### 第 1 步：Fork（复制主仓库到你自己的账号下）

1. 登录 GitHub，打开主仓库：`https://github.com/UP686/promptDojo`
2. 点右上角的 **Fork** 按钮
3. 确认后，你自己的账号下会多出一个 `你的用户名/promptDojo` 仓库

> **Fork 的意思**：把主仓库复制一份到你自己的账号下。你只在**自己这份**里改，改完再申请合并回主仓库。

### 第 2 步：克隆你自己的仓库到本地

打开 PowerShell（或 Git Bash），进入你想放项目的目录（比如 `D:\`），然后：

```powershell
git clone https://github.com/你的用户名/promptDojo.git
cd promptDojo
```

> 把 `你的用户名` 换成你的 GitHub 用户名。克隆完成后，本地就有了一个 `promptDojo` 文件夹。

### 第 3 步：配置你的 git 身份（第一次做一次即可）

```powershell
git config --global user.name "你的GitHub用户名"
git config --global user.email "你的GitHub邮箱"
```

> 邮箱建议用 GitHub 的 noreply 邮箱（去 GitHub → Settings → Emails 查看，形如 `12345678+用户名@users.noreply.github.com`），保护真实邮箱。

---

## 三、启动这个软件

进入项目文件夹后，按下面步骤启动（第一次要装依赖）：

```powershell
# 1. 创建虚拟环境（隔离依赖，避免污染系统）
python -m venv .venv

# 2. 激活虚拟环境
# Windows:
.venv\Scripts\activate
# （激活成功后，命令行前面会出现 (.venv) 字样）

# 3. 安装依赖
pip install streamlit openai

# 4. 启动
streamlit run main.py
```

启动后浏览器自动打开 `http://localhost:8501`，就能看到软件界面了。

> **关于 API Key**：不配置也能用（离线功能都正常）。如果要启用 AI 功能，复制 `.streamlit/secrets.toml` 模板填自己的 Key（此文件已被 gitignore，不会上传）。

---

## 四、开发与提交代码

### 每次开发的标准流程

```powershell
# 1. 开发前，先同步主仓库最新代码（见第六节）

# 2.（建议）新建一个功能分支
git checkout -b feature/你的功能名

# 3. 改代码……（用 PyCharm 或其他编辑器）

# 4. 查看改了什么
git status

# 5. 暂存改动
git add 文件名
# 或暂存全部： git add -A

# 6. 提交（按规范写提交信息，见 CONTRIBUTING.md）
git commit -m "feat: 新增XX功能"

# 7. 推送到你自己的 GitHub 仓库
git push origin 你的分支名
```

> 提交信息规范务必遵守，见 [CONTRIBUTING.md](./CONTRIBUTING.md) 第三节。

---

## 五、提交 Pull Request（交给负责人审核）

1. 推送成功后，打开**你自己的** GitHub 仓库页面（`你的用户名/promptDojo`）
2. 页面顶部通常会出现一个黄色提示条 **"Compare & pull request"**，点它
   - 如果没有，点 **Pull requests** → **New pull request**
3. 确认改动无误，填写：
   - **标题**：简洁说明改了什么
   - **描述**：解决了什么问题、改了哪些文件、如何测试
4. 点 **Create pull request**

> 提交后，负责人（UP686）会审核。通过就合并，有问题会在 PR 下留言让你改。

---

## 六、后续：同步主仓库最新代码

每次开发**新功能前**，先同步主仓库的最新代码，避免和别人冲突：

```powershell
# 1. 切回 main 分支
git checkout main

# 2. 关联主仓库（第一次做一次即可，给主仓库起个代号 upstream）
git remote add upstream https://github.com/UP686/promptDojo.git

# 3. 拉取主仓库最新代码
git pull upstream main

# 4. 推送到你自己的仓库（保持同步）
git push origin main
```

之后再从 `main` 新建功能分支开发。

---

## 七、常见问题

### Q1：`git` 命令找不到？
- 检查 Git 是否安装，或重新打开终端。Windows 下建议装 [Git for Windows](https://git-scm.com/download/win)，装完重开终端。

### Q2：push 时要求输入密码？
- GitHub 现在不能用账号密码 push，需要用 **Personal Access Token**。去 GitHub → Settings → Developer settings → Personal access tokens 生成，push 时密码处粘贴 token。

### Q3：遇到 `merge conflict`（合并冲突）？
- 说明你和别人改了同一处代码。不要慌，把报错发给负责人（UP686），由他指导解决。

### Q4：`streamlit` 装不上 / 启动报错？
- 确认已激活虚拟环境（命令行前面有 `(.venv)`）
- 确认网络正常，必要时换 pip 源：`pip install -i https://pypi.tuna.tsinghua.edu.cn/simple streamlit openai`

---

遇到任何卡住的地方，直接在群里问负责人，或把报错发到 Issue。祝协作顺利！🚀
