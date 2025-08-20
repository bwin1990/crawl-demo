FROM python:3.9-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# 复制requirements文件
COPY requirements.txt .

# 创建web应用专用的requirements文件
RUN cat > requirements-web.txt << EOF
fastapi==0.104.1
uvicorn[standard]==0.24.0
jinja2==3.1.2
python-multipart==0.0.6
websockets==12.0
pydantic==2.5.0
pydantic-settings==2.1.0
sqlite3
EOF

# 安装依赖
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir -r requirements-web.txt

# 复制项目文件
COPY . .

# 创建必要的目录
RUN mkdir -p output/aisixiang
RUN mkdir -p logs

# 设置环境变量
ENV PYTHONPATH=/app/src
ENV WEB_APP_HOST=0.0.0.0
ENV WEB_APP_PORT=8000
ENV DEFAULT_OUTPUT_DIR=/app/output/aisixiang
ENV LOG_FILE=/app/logs/web_app.log

# 暴露端口
EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# 启动命令
CMD ["python", "run_web_app.py"]