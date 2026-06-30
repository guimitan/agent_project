# ── 自主任务规划 Agent 系统 Docker 镜像 ──
FROM python:3.11-slim

LABEL org.opencontainers.image.title="ATP Agent System"
LABEL org.opencontainers.image.description="LangGraph-based 4-Agent pipeline with self-reflection"
LABEL org.opencontainers.image.authors="agent-dev"

# 系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 复制依赖描述文件（利用 Docker 层缓存）
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目代码
COPY . .

# 创建数据目录（运行时挂载卷）
RUN mkdir -p /app/data /app/logs

# Streamlit 配置
ENV STREAMLIT_SERVER_PORT=8501
ENV STREAMLIT_SERVER_ADDRESS=0.0.0.0
ENV STREAMLIT_SERVER_HEADLESS=true
ENV STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

EXPOSE 8501

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

# 默认启动命令
ENTRYPOINT ["streamlit", "run", "app.py"]
