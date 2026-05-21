# Claude Code Agent Workflow — TaskFloat AI

本文档记录了本项目中使用 **Claude Code Agent** 的完整开发工作流，包含从需求拆解到 GitHub 提交的每个环节。

---

## 工作流总览

```
[用户需求] → [需求拆解] → [代码生成] → [运行检查] → [文档生成] → [Git 提交]
```

Agent 在每个阶段扮演不同角色，保证输出质量和项目一致性。

---

## 1. 需求拆解 (Requirements Decomposition)

**输入**: 用户的自然语言描述（中文或英文）。

**Agent 职责**:

- 将模糊需求转化为结构化任务列表
- 识别技术约束（本项目约束：仅 Python 标准库，零第三方依赖）
- 划定项目边界（不读写项目外文件，不生成密钥）
- 产出物：功能清单 + 项目目录结构

**本项目示例**:

```
用户需求: "创建一个 Windows 桌面任务管理项目，支持添加/完成/删除/
          搜索任务，本地 JSON 保存，桌面置顶悬浮窗。"

Agent 拆解结果:
  1. 确定技术栈: Python + Tkinter (stdlib only)
  2. 规划模块:
     - CRUD 核心逻辑（添加 / 完成 / 删除）
     - JSON 持久化（load / save）
     - UI 主窗口（列表视图 + 搜索 + 按钮）
     - 悬浮小部件（置顶、无边框、拖拽、今日任务展示）
  3. 产出文件清单:
     src/taskfloat.py, data/tasks.json, README.md,
     docs/claude-code-workflow.md, requirements.txt, .gitignore
```

---

## 2. 代码生成 (Code Generation)

**策略**: 单轮生成完整功能代码，避免增量叠加导致结构碎片化。

**Agent 遵循的规则**:

| 规则 | 说明 |
|------|------|
| 标准库优先 | 绝不引入第三方包，即使 Tkinter 功能有限也通过组合实现 |
| 单一文件 | 当前阶段所有 UI + 数据逻辑集中在 `src/taskfloat.py` |
| 自包含路径 | 所有路径基于 `BASE_DIR = dirname(dirname(abspath(__file__)))` |
| 无硬编码 | 数据目录、窗口大小等均使用常量或配置文件 |
| 防御性读取 | `load_tasks()` 处理文件不存在 / 损坏的情况 |
| 最小悬浮面 | 悬浮窗 280×380，仅展示 8 条任务，超出显示 `... and N more` |

**代码结构**: (class 划分)

```python
TaskFloatApp          # 主窗口：布局、事件绑定、CRUD 操作
├── _build_ui()       # 构造界面组件
├── _add_task()       # 添加任务
├── _toggle_complete() # 切换完成状态
├── _delete_task()    # 删除任务
├── _refresh_list()   # 刷新列表（含搜索过滤）
└── _toggle_floating() # 开关悬浮窗

TaskFloatWidget       # 悬浮小部件
├── _build_ui()       # 构造自定义标题栏+内容区
├── _make_draggable() # 递归绑定拖拽事件
├── refresh()         # 接收全量任务，分今日/待办渲染
└── _draw_section()   # 渲染一个分栏
```

---

## 3. 运行检查 (Runtime Verification)

由于本项目的执行环境（AI sandbox）通常不包含 GUI 所需的显示器，运行检查分为两个层次：

### 3.1 静态检查（必做）

- **语法检查**: `python -c "import ast; ast.parse(open('src/taskfloat.py').read())"`
- **导入检查**: `python -c "import json, datetime, os, tkinter; print('ok')"`
- **结构检查**: 确认目录布局与预期一致

### 3.2 人工检查（开发者本地执行）

在 Windows 终端中执行:

```bash
python src/taskfloat.py
```

手动验证清单:

- [ ] 主窗口正确显示，标题为 "TaskFloat AI"
- [ ] 添加任务：输入文字后 Enter / 点击按钮，列表更新
- [ ] 完成任务：双击任务行，图标由 ○ 变为 ✔
- [ ] 删除任务：选中后按 Delete，弹出确认框，确定后消失
- [ ] 搜索任务：输入关键词，列表实时过滤
- [ ] 数据持久化：重启程序后任务仍在
- [ ] 悬浮窗：点击按钮打开，显示今日任务和待办任务
- [ ] 悬浮窗拖拽：按住任意位置拖动
- [ ] 悬浮窗关闭：点击 ✕ 关掉，再次点击按钮重新打开

---

## 4. 文档生成 (Documentation Generation)

**原则**: 文档与代码一起生成，保持同步，不事后补写。

### README.md

面向**使用者**，包含:

- 项目简介 + 解决什么痛点
- 功能列表（表格形式，一目了然）
- 运行方法（含环境要求、快捷键）
- 项目结构
- Claude Code 工作流简介
- 后续规划

### docs/claude-code-workflow.md

面向**维护者 & AI 开发者**，记录 Agent 工作流。

---

## 5. GitHub 提交流程 (Git Commit Workflow)

Agent 在提交阶段遵循以下步骤：

```
Step 1  — git status         检查工作区状态
Step 2  — git diff           审查所有变更
Step 3  — git log            参考历史提交风格
Step 4  — git add <files>    按文件名精确暂存（绝不用 git add -A）
Step 5  — git commit -m      撰写有意义的提交信息
Step 6  — git status         验证提交成功
```

### 提交信息规范

- 首行 50 字以内，用英文或中文
- 聚焦 "why" 而非 "what"

### 安全守则

- **不提交** `.env`、密码文件、大体积二进制文件
- **不跳过 hooks** (`--no-verify`)
- **不 force push** 到 `main` / `master`
- **不留存 API Key / Token**

---

## Agent 行为准则

1. **不生成假数据** — 不制造虚假 API Key、Token 或密码
2. **不越界访问** — 不读写项目目录之外的任何文件
3. **标准库优先** — Tkinter 能力不足时通过组合与 hack 解决，不引入第三方包
4. **保持悬浮窗精简** — 设计目标是低屏幕占用、高信息密度

---

## 本项目的完整 Agent 调用记录

| 阶段 | Agent 行为 | 产出物 |
|------|-----------|--------|
| 需求拆解 | 理解用户需求，规划目录结构 | 文件清单 |
| 代码生成 | 编写 `TaskFloatApp` + `TaskFloatWidget` | `src/taskfloat.py` |
| 数据层 | 实现 JSON 读写 + 防御性加载 | `data/tasks.json` |
| 配置层 | 创建 `.gitignore`、`requirements.txt` | 构建基础设施 |
| 文档生成 | 撰写中 / 英文文档 | `README.md`、`workflow.md` |
| 验证 | 检查文件结构、语法、导入路径 | 全部通过 |

---

*本文件由 Claude Code Agent 在项目初始化时自动生成，并随项目演进持续更新。*
