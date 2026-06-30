# 🤖 自主任务规划 Agent 系统

> **Autonomous Task-Planning Agent System** — 基于 LangGraph 的 4-Agent 自反思流水线

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2+-green.svg)](https://langchain-ai.github.io/langgraph/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.30+-red.svg)](https://streamlit.io/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

输入复杂问题 → 自动拆解 → 工具执行 → **自我反思** → 迭代修正 → 生成结构化报告。一个完整的 Agent 系统，适合作为 Agent 开发岗位的简历项目。

---

## 🎯 核心能力

| 能力 | Agent | 说明 |
|------|-------|------|
| 📋 **任务规划** | Planner | LLM 将复杂问题拆解为 3-7 个逻辑递进的子任务，自动匹配合适工具 |
| 🔧 **工具执行** | Executor | ReAct 模式调用 Web 搜索 / 数学计算 / Python 代码执行 |
| 🧠 **自我反思** | Reflection | 4 维度评估（完整性/准确性/充分性/一致性），自动决定继续或结束 |
| 📄 **结果整合** | Synthesizer | 汇总所有步骤结果，生成含图表建议的结构化 Markdown 报告 |

---

## 🏗️ 架构

```
        ┌──────────┐     ┌──────────┐     ┌──────────┐
START →│ Planner  │───→│ Executor │───→│Reflection│
        └──────────┘     └──────────┘     └──────────┘
                               ↑                 │
                               │    ┌────────────┘
                               │    ▼ (continue)
                               └────┤
                                    │ (finish)
                                    ▼
                               ┌──────────────┐
                               │ Synthesizer  │──→ END
                               └──────────────┘
```

**4-Agent 流水线 + 反思循环**：Reflection 决定结果是否满意，不满意则回到 Executor 重新执行（最多 N 轮），满意则进入 Synthesizer 生成最终报告。

### Agent 详解

| Agent | 职责 | 关键设计 |
|-------|------|----------|
| **Planner** | 理解意图 → 拆解子任务 | 自动匹配工具、降级计划容错 |
| **Executor** | 逐步骤调用工具执行 | ReAct 模式、上下文传递、**支持并行执行** |
| **Reflection** | 评估执行质量，控制迭代 | 4 维评估、强制终止保护、置信度评分 |
| **Synthesizer** | 汇总结果，生成报告 | 5 段式结构、降级报告容错、Markdown 导出 |

---

## ✨ 项目亮点

### 🏭 工程化实践
- **Docker 容器化** — `Dockerfile` + `docker-compose.yml`，一键部署
- **CI/CD** — GitHub Actions 自动 Lint + 多版本 Python 测试矩阵
- **40+ 单元测试** — `pytest` 覆盖所有 Agent、工具、图路由、数据库
- **依赖注入** — LLM 实例通过 `RunnableConfig` 注入，消除节点内重复创建
- **评测体系** — `eval.py` 提供 5 个标准用例 × 4 维度的量化评分

### 🔍 可观测性
- 自动检测 **LangSmith** / **LangFuse** 配置，零侵入接入 tracing
- 结构化日志记录每个 Agent 节点的输入/输出/耗时

### ⚡ 性能优化
- **流式进度推送** — 使用 `astream_events` 实时展示执行进度
- **并行工具执行** — `ThreadPoolExecutor` 并行执行独立子任务
- **工具注册中心** — 单例模式管理工具，即插即用

### 🛡️ 安全设计
- 计算器：白名单 + 字符过滤 + 命名空间隔离
- 代码执行器：子进程隔离 + 超时限制 + 临时文件清理
- 反射循环：最大迭代次数硬限制 + 全失败强制终止

---

## 🚀 快速开始

### 方式一：Docker（推荐）

```bash
# 1. 配置环境变量
cp .env.example .env
# 编辑 .env，填入 API Key

# 2. 启动
docker-compose up -d

# 3. 访问
open http://localhost:8501
```

### 方式二：本地运行

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置 API Key
cp .env.example .env
# 编辑 .env:
#   DASHSCOPE_API_KEY=你的通义千问API密钥
#   TAVILY_API_KEY=你的Tavily搜索API密钥

# 3. 启动
streamlit run app.py
```

### 运行测试

```bash
pytest tests/ -v --tb=short --cov=. --cov-report=term-missing
```

### 运行评测

```bash
python eval.py              # 完整评测（5 个用例）
python eval.py --quick      # 快速评测（3 个用例）
python eval.py --output report.json  # 导出 JSON 报告
```

---

## 📂 项目结构

```
ATP_Agent_System/
├── app.py                       # 🚀 Streamlit 启动入口
├── eval.py                      # 🧪 评测脚本
├── Dockerfile                   # 🐳 Docker 镜像
├── docker-compose.yml           # 🐳 Docker Compose 配置
├── requirements.txt             # 📦 Python 依赖
│
├── agents/                      # 🤖 Agent 层
│   ├── base.py                  #   Agent 基类（LLM 调用、JSON 提取、重试）
│   ├── planner.py               #   任务规划器
│   ├── executor.py              #   工具执行器（含并行执行）
│   ├── reflection.py            #   反思评估器
│   └── synthesizer.py           #   结果整合器
│
├── graph/workflow.py            # 🔀 LangGraph 编排（条件路由 + 循环）
├── state/agent_state.py         # 📦 AgentState 类型定义
├── config/settings.py           # ⚙️ 全局配置
│
├── tools/                       # 🔧 工具层
│   ├── registry.py              #   工具注册中心（单例）
│   ├── web_search.py            #   Tavily 网络搜索
│   ├── calculator.py            #   安全数学计算器
│   └── code_executor.py         #   沙箱代码执行器
│
├── storage/database.py          # 💾 SQLite 持久化 + JSON 导出
├── ui/components.py             # 🖥️ Streamlit UI 组件
│
├── utils/                       # 🛠️ 工具函数
│   ├── llm.py                   #   LLM 工厂（通义千问 / OpenAI 兼容）
│   ├── logger.py                #   结构化日志配置
│   ├── tracing.py               #   🔍 LangSmith/LangFuse 可观测性
│   └── parallel.py              #   ⚡ 并行工具执行
│
├── tests/                       # ✅ 单元测试（40+ 用例）
│   ├── conftest.py              #   共享 fixtures + mock
│   ├── test_agent_base.py       #   AgentBase 测试
│   ├── test_planner.py          #   Planner 测试
│   ├── test_executor.py         #   Executor 测试
│   ├── test_reflection.py       #   Reflection 测试
│   ├── test_synthesizer.py      #   Synthesizer 测试
│   ├── test_tool_registry.py    #   工具注册中心测试
│   ├── test_calculator.py       #   计算器安全测试
│   ├── test_workflow.py         #   图路由逻辑测试
│   ├── test_agent_state.py      #   状态创建测试
│   └── test_database.py         #   数据库 CRUD 测试
│
├── .github/workflows/ci.yml     # 🔄 GitHub Actions CI
├── .env.example                 # 🔐 环境变量模板
├── .gitignore
└── .dockerignore
```

---

## 🔧 技术栈

| 分类 | 技术 | 用途 |
|------|------|------|
| Agent 框架 | **LangGraph** | 有向图状态机 + 条件路由 + 循环 |
| LLM | **通义千问** (qwen-plus) | 通过 OpenAI 兼容接口调用，可替换为 GPT-4/Claude |
| 工具 | Tavily Search / Calculator / Code Executor | 3 种工具覆盖搜索、计算、代码执行 |
| 前端 | **Streamlit** | 现代化 Web UI，支持流式进度 |
| 存储 | SQLite + JSON | 任务历史持久化，支持导出 |
| 可观测性 | LangSmith / LangFuse | 自动检测配置，零侵入 tracing |
| 测试 | pytest + pytest-mock | 40+ 单元测试，mock 隔离 LLM |
| 容器化 | Docker + Docker Compose | 一键部署 |
| CI/CD | GitHub Actions | Lint + 多版本 Python 测试 |

---

## 📝 示例问题

- "分析特斯拉(TSLA)最近一个月的股价表现并预测短期趋势"
- "对比 Python 和 Go 在 Web 开发中的性能差异"
- "计算如果每月定投5000元，年化收益8%，10年后能积累多少财富"
- "调研2024年AI Agent领域的最新技术进展"
- "生成斐波那契数列的前20项，并计算相邻两项的比值趋近于多少"

---

## 🎤 面试讲解要点

如果你把这个项目放在简历上，以下是建议的讲解框架：

### 1. 为什么做这个项目？
> Agent 的核心难题不是「调用工具」，而是「执行结果对不对、全不全」。我设计了 **Reflection 反思循环**来让 Agent 自我评估、自我修正，这是一个完整的 Agentic Workflow。

### 2. 为什么用 LangGraph？
> 简单的顺序调用无法实现「反思 → 重新执行」的循环。LangGraph 的 StateGraph + 条件路由天然适合这种有向图工作流，每个节点是纯函数，状态通过 TypedDict 共享。

### 3. Reflection 怎么设计？
> 4 维评估（完整性/准确性/充分性/一致性），JSON 结构化输出 decision + confidence。安全措施包括最大迭代硬限制和全失败强制终止。

### 4. 安全怎么保证？
> 计算器：白名单 + 正则过滤 + `__builtins__={}` 命名空间隔离。代码执行器：子进程 + 超时 kill + 临时文件清理。

### 5. 工程化做了什么？
> Docker 一键部署、GitHub Actions CI（Lint + 多版本测试）、40+ pytest 单元测试、流式进度推送、并行工具执行、可观测性集成、评测脚本量化效果。

---

## 📄 License

MIT License — 自由使用、修改和分发。
