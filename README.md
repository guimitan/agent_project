# 🤖 自主任务规划 Agent 系统

基于 **LangGraph** 的 4-Agent 流水线系统，输入复杂问题 → 自动拆解 → 工具执行 → 反思修正 → 生成完整报告。

## 🎯 核心能力

| 能力 | 说明 |
|------|------|
| **任务规划** (Planning) | LLM 将复杂问题拆解为逻辑递进的子任务序列 |
| **工具使用** (Tool Use) | 支持 Web 搜索、数学计算、Python 代码执行 |
| **自我反思** (Reflection) | 评估执行结果，自动决定是否重新执行或改进 |
| **结果整合** (Synthesis) | 汇总所有步骤结果，生成结构化 Markdown 报告 |

## 🏗️ 架构

```
START → Planner → Executor → Reflection → 条件判断
                          ↑                    │
                          │     ┌──────────────┘
                          │     ▼ (continue)
                          └─────┤
                                │ (finish)
                                ▼
                           Synthesizer → END
```

**4 个 Agent**：
- **Planner** — 任务规划器，拆解用户意图
- **Executor** — 工具执行器，ReAct 模式调用工具
- **Reflection** — 反思器，质量评估与迭代控制
- **Synthesizer** — 整合器，生成最终报告

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

```bash
cp .env.example .env
# 编辑 .env，填入你的 API Key:
#   DASHSCOPE_API_KEY=你的通义千问API密钥
#   TAVILY_API_KEY=你的Tavily搜索API密钥
```

### 3. 启动应用

```bash
streamlit run app.py
```

浏览器访问 `http://localhost:8501`，输入问题即可使用。

## 📂 项目结构

```
ATP_Agent_System/
├── app.py                    # 🚀 启动入口
├── config/settings.py        # ⚙️ 全局配置
├── state/agent_state.py      # 📦 LangGraph 状态定义
├── agents/                   # 🤖 Agent 层
│   ├── base.py               #   Agent 基类
│   ├── planner.py            #   任务规划器
│   ├── executor.py           #   工具执行器
│   ├── reflection.py         #   反思器
│   └── synthesizer.py        #   结果整合器
├── tools/                    # 🔧 工具层
│   ├── registry.py           #   工具注册中心
│   ├── web_search.py         #   网络搜索
│   ├── calculator.py         #   数学计算器
│   └── code_executor.py      #   代码执行器
├── graph/workflow.py         # 🔀 LangGraph 编排
├── storage/database.py       # 💾 SQLite 持久化
├── ui/components.py          # 🖥️ Streamlit UI
├── utils/                    # 🛠️ 工具函数
│   ├── llm.py                #   LLM 工厂
│   └── logger.py             #   日志配置
└── 项目架构规划.md            # 📋 详细架构文档
```

## 🔧 技术栈

- **Agent 框架**: LangGraph（有向图状态机 + 条件路由）
- **LLM**: 通义千问 qwen-plus（OpenAI 兼容模式）
- **工具**: Tavily Search / Python Calculator / Code Executor
- **前端**: Streamlit
- **存储**: SQLite + JSON 导出

## 📝 示例问题

- "分析特斯拉(TSLA)最近一个月的股价表现并预测短期趋势"
- "对比 Python 和 Go 在 Web 开发中的性能差异"
- "计算如果每月定投5000元，年化收益8%，10年后能积累多少财富"
- "调研2024年AI Agent领域的最新技术进展"
