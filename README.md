# 爱思想网站爬虫 Web 管理系统

一个基于 Scrapy 的生产级爬虫系统，专门用于爬取爱思想网站(aisixiang.com)的学术文章，现已扩展为具有 Web 管理界面的完整应用。

## ✨ 功能特性

### 🕷️ 核心爬虫功能
- ✅ 智能文章提取，使用 trafilatura 确保高质量内容
- ✅ Detail-only 模式，仅爬取文章页面，避免无关内容
- ✅ 支持作者页面、文章详情页等多种URL类型
- ✅ Markdown 格式输出，包含 YAML 元数据
- ✅ 完善的错误处理和重试机制

### 🌐 Web 管理系统  
- ✅ 现代化响应式Web界面
- ✅ 批量URL输入和任务创建
- ✅ 实时任务进度监控
- ✅ WebSocket 实时更新
- ✅ 任务队列管理和并发控制
- ✅ 详细的日志查看和过滤
- ✅ 系统配置管理

### 🚀 部署选项
- ✅ Docker 容器化部署
- ✅ Systemd 服务部署  
- ✅ 手动部署支持
- ✅ 反向代理配置示例

## 🚀 快速开始

### 安装依赖

```bash
# 安装基础爬虫依赖
pip install -r requirements.txt

# 安装Web应用依赖
pip install fastapi uvicorn[standard] jinja2 python-multipart websockets pydantic pydantic-settings
```

### 启动Web管理系统

```bash
python run_web_app.py
```

然后访问 http://localhost:8000 即可使用Web界面。

### 命令行使用

```bash
# 爬取作者页面的所有文章
python debug/run_crawl.py --start "https://www.aisixiang.com/thinktank/ZhengZhenduo.html" --depth 1 --concurrency 2

# 爬取单篇文章  
python debug/run_crawl.py --start "https://www.aisixiang.com/data/165317.html" --depth 1
```

## 🏗️ 架构设计

```
├── src/
│   ├── aisixiang_crawler/    # Scrapy爬虫核心
│   │   ├── spiders/          # 爬虫逻辑
│   │   ├── pipelines.py      # 数据处理管道
│   │   └── settings.py       # 爬虫配置
│   └── web_app/              # Web应用
│       ├── api/              # REST API
│       ├── services/         # 业务逻辑层
│       ├── models/           # 数据模型
│       ├── templates/        # 前端模板
│       └── static/           # 静态资源
├── deploy/                   # 部署配置
├── tests/                    # 测试用例
└── output/                   # 输出文件
```

## 🐳 Docker 部署

```bash
# 使用 docker-compose（推荐）
docker-compose up -d

# 手动构建和运行
docker build -t aisixiang-crawler .
docker run -d -p 8000:8000 -v $(pwd)/output:/app/output aisixiang-crawler
```

## 🔧 系统部署

```bash
# Ubuntu/Debian系统
sudo bash deploy/install.sh

# 查看服务状态
sudo systemctl status aisixiang-crawler

# 查看日志
sudo journalctl -u aisixiang-crawler -f
```

## ⚙️ 配置选项

### Web应用配置
- `WEB_APP_HOST`: 服务器主机地址 (默认: 0.0.0.0)
- `WEB_APP_PORT`: 服务器端口 (默认: 8000)
- `MAX_CONCURRENT_TASKS`: 最大并发任务数 (默认: 3)
- `DEFAULT_OUTPUT_DIR`: 默认输出目录

### 爬虫配置  
- `DEFAULT_CONCURRENCY`: 默认并发数 (默认: 2)
- `DEFAULT_DEPTH`: 默认爬取深度 (默认: 1)
- `DOWNLOAD_DELAY`: 请求间隔延迟

## 📊 监控和日志

### Web界面监控
- 实时任务状态和进度
- 任务执行统计
- 实时日志流
- 系统健康检查

### API端点
- `GET /health` - 健康检查
- `GET /api/v1/tasks/` - 任务列表
- `POST /api/v1/tasks/` - 创建任务
- `GET /api/v1/config/` - 获取配置
- `WebSocket /ws` - 实时更新

## 🧪 测试

```bash
# 运行所有测试
pytest tests/

# 运行特定测试
pytest tests/test_utils.py

# 详细输出
pytest -v tests/
```

## 📝 输出格式

每个爬取的文章保存为Markdown文件，包含：

```markdown
---
title: 文章标题
author: 作者名
date: 发布日期
url: 原文URL
article_id: 文章ID
tags: [标签1, 标签2]
---

# 文章标题

文章正文内容...
```

## 🔍 调试工具

```bash
# 链接提取测试
python debug_link_extraction.py

# 爬取路径跟踪
python debug_crawl_path.py

# 直接测试爬虫
python test_spider_directly.py
```

## 🤝 贡献指南

1. Fork 这个项目
2. 创建功能分支: `git checkout -b feature/新功能`
3. 提交更改: `git commit -am '添加新功能'`
4. 推送到分支: `git push origin feature/新功能`
5. 提交 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🆘 问题反馈

如果遇到问题，请通过 [Issues](../../issues) 反馈。

---

**状态**: ✅ 生产就绪 - 已解决所有主要bug，爬虫能成功提取目标文章且不受导航链接干扰。