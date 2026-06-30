"""
Streamlit UI 组件模块 — 现代专业设计
提供前端展示所需的所有 UI 组件：输入区、进度展示、报告渲染、历史侧边栏。
"""

import streamlit as st
from datetime import datetime

# ============================================================================
# 全局 CSS 主题
# ============================================================================

GLOBAL_CSS = """
<style>
/* ---- 导入字体 ---- */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* ---- CSS 变量 ---- */
:root {
    --primary: #2563eb;
    --primary-light: #3b82f6;
    --primary-dark: #1d4ed8;
    --success: #10b981;
    --success-bg: #ecfdf5;
    --danger: #ef4444;
    --danger-bg: #fef2f2;
    --warning: #f59e0b;
    --warning-bg: #fffbeb;
    --info: #6366f1;
    --info-bg: #eef2ff;
    --text: #1e293b;
    --text-secondary: #64748b;
    --text-muted: #94a3b8;
    --bg: #f1f5f9;
    --bg-card: #ffffff;
    --border: #e2e8f0;
    --radius: 12px;
    --radius-sm: 8px;
    --shadow: 0 1px 3px rgba(0,0,0,.06), 0 1px 2px rgba(0,0,0,.04);
    --shadow-md: 0 4px 12px rgba(0,0,0,.06), 0 2px 4px rgba(0,0,0,.04);
    --shadow-lg: 0 12px 32px rgba(0,0,0,.08), 0 4px 8px rgba(0,0,0,.04);
}

/* ---- 全局重置 ---- */
.stApp { background: var(--bg); }
.stApp > header { background: transparent !important; }
section[data-testid="stSidebar"] { background: var(--bg-card); border-right: 1px solid var(--border); }

/* ---- 标题隐藏（用自定义 Hero 替代） ---- */
h1 { display: none; }

/* ---- 卡片 ---- */
.card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 1.5rem;
    margin-bottom: 1.25rem;
    box-shadow: var(--shadow);
    transition: box-shadow .2s;
}
.card:hover { box-shadow: var(--shadow-md); }
.card-header {
    font-size: 1.1rem;
    font-weight: 600;
    color: var(--text);
    margin-bottom: .75rem;
    display: flex;
    align-items: center;
    gap: .5rem;
}
.card-header .icon { font-size: 1.3rem; }

/* ---- Hero 头部 ---- */
.hero {
    background: linear-gradient(135deg, #1e3a5f 0%, #2563eb 50%, #3b82f6 100%);
    border-radius: var(--radius);
    padding: 2rem 2.5rem;
    margin-bottom: 1.5rem;
    color: white;
    position: relative;
    overflow: hidden;
}
.hero::after {
    content: '';
    position: absolute;
    right: -40px; top: -40px;
    width: 200px; height: 200px;
    background: rgba(255,255,255,.06);
    border-radius: 50%;
}
.hero-title {
    font-size: 2rem;
    font-weight: 700;
    margin: 0 0 .35rem;
    letter-spacing: -.02em;
}
.hero-subtitle {
    font-size: .95rem;
    opacity: .85;
    margin: 0 0 1rem;
    line-height: 1.5;
}
.hero-tags { display: flex; gap: .5rem; flex-wrap: wrap; }
.hero-tag {
    background: rgba(255,255,255,.18);
    backdrop-filter: blur(4px);
    padding: .25rem .75rem;
    border-radius: 999px;
    font-size: .8rem;
    font-weight: 500;
}

/* ---- 输入卡片 ---- */
.input-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 1.5rem;
    box-shadow: var(--shadow);
}
.example-chips { display: flex; flex-wrap: wrap; gap: .5rem; margin-top: .75rem; }
.example-chip {
    display: inline-block;
    background: var(--info-bg);
    color: var(--info);
    padding: .35rem .85rem;
    border-radius: 999px;
    font-size: .8rem;
    cursor: pointer;
    border: 1px solid #c7d2fe;
    transition: all .15s;
}
.example-chip:hover { background: #dde4ff; border-color: var(--info); }

/* ---- 步骤指引卡片 ---- */
.step-cards { display: flex; gap: 1rem; margin: 1.5rem 0; }
.step-card {
    flex: 1;
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 1.25rem;
    text-align: center;
    box-shadow: var(--shadow);
    transition: transform .2s, box-shadow .2s;
}
.step-card:hover { transform: translateY(-2px); box-shadow: var(--shadow-md); }
.step-number {
    display: inline-flex;
    width: 40px; height: 40px;
    border-radius: 50%;
    background: var(--primary);
    color: white;
    font-weight: 700;
    font-size: 1.1rem;
    align-items: center;
    justify-content: center;
    margin-bottom: .75rem;
}
.step-card h4 { font-size: .95rem; font-weight: 600; color: var(--text); margin: 0 0 .35rem; }
.step-card p { font-size: .8rem; color: var(--text-secondary); margin: 0; line-height: 1.5; }

/* ---- 指标卡片 ---- */
.metrics-row { display: flex; gap: 1rem; margin: 1rem 0; }
.metric-card {
    flex: 1;
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 1rem 1.25rem;
    box-shadow: var(--shadow);
    text-align: center;
}
.metric-card .metric-value { font-size: 1.6rem; font-weight: 700; color: var(--primary); }
.metric-card .metric-label { font-size: .78rem; color: var(--text-secondary); margin-top: .2rem; }
.metric-card.success .metric-value { color: var(--success); }
.metric-card.danger .metric-value { color: var(--danger); }

/* ---- 进度条 ---- */
.progress-bar-wrapper {
    background: var(--border);
    border-radius: 999px;
    height: 8px;
    margin: .5rem 0;
    overflow: hidden;
}
.progress-bar-fill {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, var(--primary), var(--primary-light));
    transition: width .4s ease;
}

/* ---- 时间轴（任务拆解） ---- */
.timeline { position: relative; padding-left: 2rem; }
.timeline::before {
    content: '';
    position: absolute;
    left: 12px; top: 8px; bottom: 8px;
    width: 2px;
    background: var(--border);
}
.timeline-item {
    position: relative;
    margin-bottom: 1rem;
    padding: .75rem 1rem;
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    box-shadow: var(--shadow);
}
.timeline-item::before {
    content: '';
    position: absolute;
    left: -1.65rem; top: 1rem;
    width: 10px; height: 10px;
    border-radius: 50%;
    background: var(--primary);
    border: 2px solid white;
    box-shadow: 0 0 0 2px var(--primary);
}
.timeline-item.done::before { background: var(--success); box-shadow: 0 0 0 2px var(--success); }
.timeline-item.failed::before { background: var(--danger); box-shadow: 0 0 0 2px var(--danger); }
.timeline-item-header { display: flex; justify-content: space-between; align-items: center; }
.timeline-item-title { font-weight: 600; font-size: .9rem; color: var(--text); }
.timeline-item-tool {
    font-size: .75rem;
    background: var(--bg);
    padding: .15rem .6rem;
    border-radius: 999px;
    color: var(--text-secondary);
}

/* ---- 展开面板 ---- */
.result-accordion {
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    margin-bottom: .75rem;
    overflow: hidden;
}
.result-accordion.success { border-left: 4px solid var(--success); }
.result-accordion.failed { border-left: 4px solid var(--danger); }

/* ---- 反思评估 ---- */
.reflection-badge {
    display: inline-flex;
    align-items: center;
    gap: .35rem;
    padding: .4rem 1rem;
    border-radius: 999px;
    font-weight: 600;
    font-size: .85rem;
}
.reflection-badge.continue { background: var(--warning-bg); color: #b45309; }
.reflection-badge.finish { background: var(--success-bg); color: #065f46; }
.feedback-quote {
    background: var(--info-bg);
    border-left: 4px solid var(--info);
    padding: 1rem 1.25rem;
    border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
    font-size: .9rem;
    color: var(--text-secondary);
    line-height: 1.6;
}

/* ---- 最终报告卡片 ---- */
.report-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 2rem;
    box-shadow: var(--shadow-lg);
    margin-top: 1rem;
}

/* ---- 侧边栏 ---- */
.sidebar-logo {
    text-align: center;
    padding: 1rem 0;
    border-bottom: 1px solid var(--border);
    margin-bottom: 1rem;
}
.sidebar-logo .logo-icon { font-size: 2.5rem; display: block; }
.sidebar-logo .logo-text { font-weight: 700; font-size: 1rem; color: var(--text); margin-top: .25rem; }
.sidebar-stats {
    display: flex;
    gap: .5rem;
    margin-bottom: 1rem;
}
.sidebar-stat {
    flex: 1;
    text-align: center;
    background: var(--bg);
    border-radius: var(--radius-sm);
    padding: .6rem .3rem;
}
.sidebar-stat .stat-num { font-weight: 700; font-size: 1.2rem; color: var(--primary); display: block; }
.sidebar-stat .stat-label { font-size: .7rem; color: var(--text-muted); }
.history-item {
    display: flex;
    align-items: center;
    gap: .5rem;
    padding: .5rem .6rem;
    border-radius: var(--radius-sm);
    margin-bottom: .3rem;
    cursor: pointer;
    border: 1px solid transparent;
    transition: all .15s;
    font-size: .82rem;
}
.history-item:hover { background: var(--bg); border-color: var(--border); }
.history-item .hi-status { font-size: .85rem; }
.history-item .hi-text { flex: 1; color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.history-item .hi-time { font-size: .7rem; color: var(--text-muted); }

/* ---- 按钮增强 ---- */
.stButton > button {
    border-radius: var(--radius-sm) !important;
    font-weight: 500 !important;
    transition: all .2s !important;
}
.stButton > button:hover { transform: translateY(-1px); }

/* ---- 文本输入框 ---- */
textarea { border-radius: var(--radius-sm) !important; }

/* ---- 下载按钮 ---- */
.download-btn-wrapper { text-align: right; margin-top: .75rem; }

/* ---- 响应式 ---- */
@media (max-width: 768px) {
    .step-cards { flex-direction: column; }
    .metrics-row { flex-direction: column; }
    .hero { padding: 1.5rem; }
    .hero-title { font-size: 1.4rem; }
}
</style>
"""

# ============================================================================
# 头部
# ============================================================================

def render_header() -> None:
    """渲染页面全局样式和顶部 Hero 区域。"""
    st.set_page_config(
        page_title="自主任务规划 Agent 系统",
        page_icon="🤖",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(GLOBAL_CSS, unsafe_allow_html=True)

    st.markdown("""
    <div class="hero">
        <div class="hero-title">🤖 自主任务规划 Agent 系统</div>
        <div class="hero-subtitle">
            基于 LangGraph 的 4-Agent 流水线 — 输入复杂问题，自动拆解、执行、反思、生成结构化报告
        </div>
        <div class="hero-tags">
            <span class="hero-tag">🔍 智能搜索</span>
            <span class="hero-tag">🧮 数学计算</span>
            <span class="hero-tag">💻 代码执行</span>
            <span class="hero-tag">🔄 自我反思</span>
        </div>
    </div>
    """, unsafe_allow_html=True)


# ============================================================================
# 输入区域
# ============================================================================

_EXAMPLE_QUESTIONS = [
    "分析特斯拉(TSLA)最近一个月的股价表现并预测短期趋势",
    "对比 Python 和 Go 在 Web 开发中的性能差异",
    "计算每月定投5000元，年化收益8%，10年后能积累多少财富",
]


def render_input_area() -> tuple[str, int]:
    """渲染输入区域：大输入框 + 示例问题 + 配置侧栏。"""
    col_left, col_right = st.columns([3, 1])

    with col_left:
        st.markdown('<div class="input-card">', unsafe_allow_html=True)

        user_input = st.text_area(
            "✍️ 请输入你的问题或任务",
            placeholder="描述你想解决的问题，越具体效果越好...",
            height=110,
            key="user_input",
            label_visibility="collapsed",
        )

        # 示例问题 chips
        st.markdown(
            '<div class="example-chips">'
            + "".join(
                f'<span class="example-chip" onclick="'
                f"const ta=window.parent.document.querySelector('textarea');"
                f"if(ta){{ta.value={chr(34)}{q}{chr(34)};ta.dispatchEvent(new Event('input',{{bubbles:true}}));}}"
                f'">{q[:32]}...</span>'
                for q in _EXAMPLE_QUESTIONS
            )
            + '</div>',
            unsafe_allow_html=True,
        )

        st.markdown('</div>', unsafe_allow_html=True)

    with col_right:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown(
            '<div class="card-header"><span class="icon">⚙️</span> 执行配置</div>',
            unsafe_allow_html=True,
        )
        max_iterations = st.slider(
            "最大反思轮次",
            min_value=1, max_value=5, value=3,
            help="反思-重试的最大次数，防止无限循环",
        )
        st.caption(f"最多进行 {max_iterations} 轮反思迭代")

        st.markdown("---")
        st.markdown(
            '<div style="font-weight:600;font-size:.85rem;margin-bottom:.5rem;">🔧 工具状态</div>',
            unsafe_allow_html=True,
        )
        _render_tool_status()
        st.markdown('</div>', unsafe_allow_html=True)

    return user_input, max_iterations


def _render_tool_status() -> None:
    """渲染工具可用性指示器。"""
    from config.settings import settings

    def dot(ok: bool) -> str:
        color = "#10b981" if ok else "#f59e0b"
        return f'<span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:{color};margin-right:6px;"></span>'

    tools = [
        ("网络搜索", bool(settings.TAVILY_API_KEY)),
        ("数学计算器", True),
        ("代码执行器", True),
    ]
    for name, available in tools:
        status = "可用" if available else "未配置"
        st.markdown(
            f'<div style="font-size:.8rem;padding:.25rem 0;">{dot(available)} {name} · {status}</div>',
            unsafe_allow_html=True,
        )


# ============================================================================
# 初始使用说明
# ============================================================================

def render_guide() -> None:
    """渲染初始使用说明（运行前展示）。"""
    st.markdown('<div class="step-cards">', unsafe_allow_html=True)

    steps = [
        ("1", "📝", "输入问题", "在输入框中描述你要解决的复杂问题，提供越多细节效果越好"),
        ("2", "⚡", "自动执行", "Agent 自动拆解任务、调用工具执行、反思评估、迭代优化"),
        ("3", "📄", "获取报告", "生成结构化分析报告，包含关键发现、结论建议，支持下载"),
    ]
    for num, icon, title, desc in steps:
        st.markdown(f"""
        <div class="step-card">
            <div class="step-number">{num}</div>
            <h4>{icon} {title}</h4>
            <p>{desc}</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)

    # 示例问题快捷入口
    st.markdown("##### 💡 试试这些问题")
    cols = st.columns(len(_EXAMPLE_QUESTIONS))
    for i, (col, q) in enumerate(zip(cols, _EXAMPLE_QUESTIONS)):
        with col:
            if st.button(f"🔹 {q[:40]}...", key=f"example_{i}", use_container_width=True):
                st.session_state["user_input"] = q
                st.rerun()


# ============================================================================
# 任务拆解（时间轴样式）
# ============================================================================

def render_task_plan(task_plan: list[dict]) -> None:
    """以时间轴样式渲染任务拆解计划。"""
    st.markdown("### 📋 任务拆解计划")

    if not task_plan:
        st.info("尚未生成执行计划")
        return

    st.markdown('<div class="timeline">', unsafe_allow_html=True)

    for task in task_plan:
        tid = task.get("id", "?")
        desc = task.get("description", "")
        tool = task.get("tool_name", "无需工具")
        reasoning = task.get("reasoning", "")
        status = task.get("status", "pending")

        cls = ""
        if status == "done":
            cls = "done"
        elif status == "failed":
            cls = "failed"

        st.markdown(f"""
        <div class="timeline-item {cls}">
            <div class="timeline-item-header">
                <span class="timeline-item-title">步骤 {tid}：{desc}</span>
                <span class="timeline-item-tool">🔧 {tool}</span>
            </div>
            <div style="font-size:.8rem;color:var(--text-secondary);margin-top:.35rem;">{reasoning}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)


# ============================================================================
# 执行进度
# ============================================================================

def render_progress(current_step: int, total_steps: int, iteration: int, max_iter: int) -> None:
    """以指标卡片 + 进度条渲染执行进度。"""
    st.markdown("### 📊 执行进度")

    pct = min(current_step / total_steps, 1.0) if total_steps > 0 else 0

    st.markdown(f"""
    <div class="metrics-row">
        <div class="metric-card">
            <div class="metric-value">{min(current_step, total_steps)}<span style="font-size:.9rem;font-weight:400;color:var(--text-muted);">/{total_steps}</span></div>
            <div class="metric-label">已执行步骤</div>
        </div>
        <div class="metric-card">
            <div class="metric-value">{iteration}<span style="font-size:.9rem;font-weight:400;color:var(--text-muted);">/{max_iter}</span></div>
            <div class="metric-label">反思迭代轮次</div>
        </div>
        <div class="metric-card {'success' if pct >= 1 else ''}">
            <div class="metric-value">{pct:.0%}</div>
            <div class="metric-label">完成进度</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
    <div class="progress-bar-wrapper">
        <div class="progress-bar-fill" style="width:{pct * 100:.1f}%;"></div>
    </div>
    """, unsafe_allow_html=True)


# ============================================================================
# 执行结果
# ============================================================================

def render_execution_results(results: list[dict]) -> None:
    """以带状态边框的折叠面板渲染执行结果。"""
    st.markdown("### 🔍 执行详情")

    if not results:
        st.info("尚未有执行结果")
        return

    for r in results:
        step = r.get("step", "?")
        desc = r.get("description", "")
        result = r.get("result", "")
        error = r.get("error", "")
        tool = r.get("tool_used", "无")

        is_success = not error
        css_class = "success" if is_success else "failed"
        icon = "✅" if is_success else "❌"
        border_color = "var(--success)" if is_success else "var(--danger)"

        st.markdown(f"""
        <div class="result-accordion {css_class}" style="padding:.75rem 1rem;">
        """, unsafe_allow_html=True)

        with st.expander(f"{icon} 步骤 {step}：{desc[:80]}", expanded=False):
            st.markdown(f"**使用工具**：`{tool}`")
            if error:
                st.error(f"错误：{error}")
            if result:
                st.markdown(f"""
                <div style="background:var(--bg);padding:.75rem;border-radius:var(--radius-sm);font-size:.88rem;line-height:1.6;margin-top:.5rem;">
                {result}
                </div>
                """, unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)


# ============================================================================
# 反思评估
# ============================================================================

def render_reflection(feedback: str, decision: str) -> None:
    """以徽章 + 引用块样式渲染反思评估。"""
    st.markdown("### 🧠 反思评估")

    if decision == "continue":
        badge_html = '<span class="reflection-badge continue">🔄 需要重新执行</span>'
    else:
        badge_html = '<span class="reflection-badge finish">✅ 结果满意，进入整合</span>'

    st.markdown(badge_html, unsafe_allow_html=True)

    if feedback:
        st.markdown(f"""
        <div class="feedback-quote">{feedback}</div>
        """, unsafe_allow_html=True)


# ============================================================================
# 最终报告
# ============================================================================

def render_final_report(report: str) -> None:
    """在精美卡片中渲染最终报告。"""
    st.markdown("---")
    st.markdown("## 📄 最终报告")

    if not report:
        st.warning("暂无报告内容")
        return

    st.markdown('<div class="report-card">', unsafe_allow_html=True)
    st.markdown(report, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="download-btn-wrapper">', unsafe_allow_html=True)
    st.download_button(
        label="📥 下载报告（Markdown）",
        data=report,
        file_name=f"agent_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
        mime="text/markdown",
    )
    st.markdown('</div>', unsafe_allow_html=True)


# ============================================================================
# 错误显示
# ============================================================================

def render_error(error: str) -> None:
    """渲染全局错误信息。"""
    if error:
        st.error(f"⚠️ 系统错误：{error}")


# ============================================================================
# 侧边栏
# ============================================================================

def render_history_sidebar() -> None:
    """渲染侧边栏：Logo、统计数据、历史任务列表。"""
    with st.sidebar:
        # Logo
        st.markdown("""
        <div class="sidebar-logo">
            <span class="logo-icon">🤖</span>
            <div class="logo-text">Agent 工作台</div>
        </div>
        """, unsafe_allow_html=True)

        # 加载任务数据
        try:
            from storage.database import get_database
            db = get_database()
            tasks = db.get_recent_tasks(limit=50)
        except Exception:
            tasks = []

        # 统计摘要
        total = len(tasks)
        completed = sum(1 for t in tasks if t.get("status") == "completed")
        failed = sum(1 for t in tasks if t.get("status") == "failed")
        success_rate = f"{completed / total * 100:.0f}%" if total > 0 else "—"

        st.markdown(f"""
        <div class="sidebar-stats">
            <div class="sidebar-stat">
                <span class="stat-num">{total}</span>
                <span class="stat-label">总任务</span>
            </div>
            <div class="sidebar-stat">
                <span class="stat-num">{success_rate}</span>
                <span class="stat-label">成功率</span>
            </div>
            <div class="sidebar-stat">
                <span class="stat-num">{completed}</span>
                <span class="stat-label">已完成</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # 历史任务列表
        st.markdown("##### 📜 历史任务")

        if not tasks:
            st.caption("暂无历史记录")
            return

        for task in tasks[:20]:
            tid = task.get("id", "?")
            user_input = (task.get("user_input") or "")[:45]
            status = task.get("status", "unknown")
            created = task.get("created_at", "") or ""

            emoji = {"completed": "✅", "failed": "❌", "running": "🔄"}.get(status, "⏳")
            time_str = _format_relative_time(created)

            # 用 HTML 实现可点击的历史条目
            st.markdown(f"""
            <div class="history-item" onclick="console.log('task {tid}')">
                <span class="hi-status">{emoji}</span>
                <span class="hi-text" title="{user_input}">{user_input}</span>
                <span class="hi-time">{time_str}</span>
            </div>
            """, unsafe_allow_html=True)

            # 同时保留 Streamlit 按钮实现实际功能
            if st.button(
                f"{emoji} {user_input}...",
                key=f"task_{tid}",
                use_container_width=True,
                help=f"ID: {tid} · {time_str}",
            ):
                _load_history_task(tid)

        st.markdown("---")
        st.caption(f"共 {total} 条记录 · 数据库: agent_tasks.db")


def _format_relative_time(timestamp: str) -> str:
    """将 ISO 时间戳转换为相对时间描述。"""
    if not timestamp:
        return ""
    try:
        dt = datetime.fromisoformat(timestamp)
        now = datetime.now()
        diff = now - dt
        if diff.days > 7:
            return dt.strftime("%m/%d")
        elif diff.days >= 1:
            return f"{diff.days}天前"
        elif diff.seconds >= 3600:
            return f"{diff.seconds // 3600}小时前"
        elif diff.seconds >= 60:
            return f"{diff.seconds // 60}分钟前"
        else:
            return "刚刚"
    except Exception:
        return ""


def _load_history_task(task_id: int) -> None:
    """从数据库加载历史任务并展示在侧边栏中。"""
    try:
        from storage.database import get_database
        db = get_database()
        task = db.get_task(task_id)

        if task is None:
            st.error(f"任务 #{task_id} 不存在")
            return

        st.session_state["history_task"] = task

        st.markdown(f"#### 📋 任务 #{task_id}")
        st.markdown(f"**问题**：{task['user_input']}")
        st.markdown(f"**状态**：{task['status']}")
        st.markdown(f"**完成时间**：{task.get('completed_at') or 'N/A'}")

        if task.get("final_report"):
            with st.expander("📄 查看完整报告", expanded=True):
                st.markdown(task["final_report"])

    except Exception as e:
        st.error(f"加载失败：{str(e)}")
