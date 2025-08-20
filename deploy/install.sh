#!/bin/bash
set -e

# 爱思想爬虫Web应用部署脚本

echo "开始部署爱思想爬虫Web管理系统..."

# 配置变量
APP_NAME="aisixiang-crawler"
APP_DIR="/opt/$APP_NAME"
USER="crawler"
GROUP="crawler"
PYTHON_VERSION="python3.9"

# 检查权限
if [ "$EUID" -ne 0 ]; then
    echo "请使用root权限运行此脚本"
    exit 1
fi

# 创建用户
if ! id "$USER" &>/dev/null; then
    echo "创建用户: $USER"
    useradd -r -s /bin/false -m -d "$APP_DIR" "$USER"
fi

# 安装系统依赖
echo "安装系统依赖..."
apt-get update
apt-get install -y $PYTHON_VERSION $PYTHON_VERSION-venv $PYTHON_VERSION-dev \
                   gcc g++ curl sqlite3 supervisor

# 创建应用目录
echo "设置应用目录: $APP_DIR"
mkdir -p "$APP_DIR"
mkdir -p "$APP_DIR/logs"
mkdir -p "$APP_DIR/output/aisixiang"

# 复制应用文件
echo "复制应用文件..."
cp -r . "$APP_DIR/" || true
chown -R "$USER:$GROUP" "$APP_DIR"

# 创建Python虚拟环境
echo "创建Python虚拟环境..."
sudo -u "$USER" $PYTHON_VERSION -m venv "$APP_DIR/venv"

# 激活虚拟环境并安装依赖
echo "安装Python依赖..."
sudo -u "$USER" bash -c "
    source $APP_DIR/venv/bin/activate
    pip install --upgrade pip
    pip install -r $APP_DIR/requirements.txt
    pip install fastapi uvicorn[standard] jinja2 python-multipart websockets pydantic pydantic-settings
"

# 设置权限
chmod +x "$APP_DIR/run_web_app.py"
chmod +x "$APP_DIR/src/web_app/scripts/run_spider.py"

# 安装systemd服务
echo "安装systemd服务..."
cp "$APP_DIR/deploy/systemd/$APP_NAME.service" "/etc/systemd/system/"
systemctl daemon-reload
systemctl enable "$APP_NAME"

# 创建nginx配置（可选）
if command -v nginx &>/dev/null; then
    echo "创建nginx反向代理配置..."
    cat > "/etc/nginx/sites-available/$APP_NAME" << EOF
server {
    listen 80;
    server_name localhost;
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
    
    location /ws {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
    }
    
    location /static {
        alias $APP_DIR/src/web_app/static;
        expires 30d;
    }
}
EOF
    
    ln -sf "/etc/nginx/sites-available/$APP_NAME" "/etc/nginx/sites-enabled/"
    nginx -t && systemctl reload nginx
fi

# 启动服务
echo "启动服务..."
systemctl start "$APP_NAME"
systemctl status "$APP_NAME"

echo ""
echo "部署完成！"
echo "服务状态: systemctl status $APP_NAME"
echo "查看日志: journalctl -u $APP_NAME -f"
echo "Web访问: http://localhost:8000"
echo ""