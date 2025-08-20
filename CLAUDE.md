# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a production-ready Scrapy-based web crawler designed to extract articles from aisixiang.com, a Chinese academic website. The crawler extracts content using trafilatura and saves articles as Markdown files with YAML front matter. 

**Status: ✅ Production Ready** - All major bugs have been resolved and the crawler successfully extracts target articles without interference from navigation links.

## Key Commands

### Install Dependencies
```bash
# 基础爬虫依赖
pip install -r requirements.txt

# Web应用额外依赖
pip install fastapi uvicorn[standard] jinja2 python-multipart websockets pydantic pydantic-settings
```

### Run the Web Application (Recommended)
```bash
# 启动Web管理系统
python run_web_app.py

# 通过浏览器访问: http://localhost:8000
```

### Run the Crawler (Command Line)
```bash
# Detail-only crawling from author pages (recommended)
python debug/run_crawl.py --start "https://www.aisixiang.com/thinktank/ZhengZhenduo.html" --depth 1 --concurrency 1

# Single article crawling
python debug/run_crawl.py --start "https://www.aisixiang.com/data/165317.html" --depth 1

# Multiple starting URLs
python debug/run_crawl.py --start "https://www.aisixiang.com/data/21616.html,https://www.aisixiang.com/data/165317.html" --depth 1

# With detailed logging
python debug/run_crawl.py --start "URL" --depth 1 --log DEBUG --concurrency 1
```

**Important**: The crawler now operates in **detail-only mode** - it extracts detail page links from listing/author pages but does not follow navigation links to avoid crawling unrelated content.

### Run Tests
```bash
# Run all tests
pytest tests/

# Run specific test file
pytest tests/test_utils.py

# Run with verbose output
pytest -v tests/
```

### Run Scrapy Commands Directly
```bash
# From project root, set path and run spider
export PYTHONPATH="$PWD/src:$PYTHONPATH"
scrapy crawl aisixiang -s DOWNLOAD_DELAY=2.0

# Run with custom settings
scrapy crawl aisixiang -s CONCURRENT_REQUESTS=1 -s LOG_LEVEL=DEBUG
```

## Architecture

### Web Application (NEW)

**Status: ✅ Production Ready** - Full-featured web management system with real-time monitoring.

1. **FastAPI Backend** (`src/web_app/app.py`):
   - RESTful API for task management
   - WebSocket support for real-time updates
   - SQLite database for task persistence
   - Multi-threaded task execution

2. **Task Management** (`src/web_app/services/task_manager.py`):
   - Asynchronous task queue with SQLite persistence
   - Real-time status tracking and progress monitoring
   - Configurable concurrent task limits (default: 3)
   - Automatic task scheduling and execution

3. **Web Interface** (`src/web_app/templates/index.html`):
   - Modern responsive UI with Bootstrap 5
   - Real-time task progress and status updates
   - Batch URL input with validation
   - Live log streaming via WebSocket

4. **Configuration Management** (`src/web_app/config.py`):
   - Environment variable and JSON file based configuration
   - Runtime configuration updates via API
   - Task parameter validation and defaults

### Crawler Core Components

1. **Spider** (`src/aisixiang_crawler/spiders/aisixiang_spider.py`):
   - Extracts detail page URLs using regex pattern `/data/\d+\.html`
   - **Detail-only mode**: Only crawls article pages, ignores navigation links
   - Uses trafilatura to extract article content and metadata
   - Fixed depth handling logic for precise crawling control

2. **Pipeline** (`src/aisixiang_crawler/pipelines.py`):
   - `MarkdownPipeline`: Converts articles to Markdown with YAML front matter
   - Writes files as `{article_id}_{title_slug}.md` in output directory
   - Maintains index.jsonl and failed.jsonl for tracking

3. **Items** (`src/aisixiang_crawler/items.py`):
   - `ArticleItem`: Dataclass defining article structure (URL, ID, title, authors, content)

4. **Utils** (`src/aisixiang_crawler/utils.py`):
   - Article ID extraction from URLs
   - Title slugification for safe filenames  
   - YAML front matter generation
   - Text-to-Markdown conversion fallback

### Configuration

**Web Application Configuration:**
- `WEB_APP_HOST`: Server host (default: 0.0.0.0)
- `WEB_APP_PORT`: Server port (default: 8000)
- `MAX_CONCURRENT_TASKS`: Maximum concurrent crawl tasks (default: 3)
- `DEFAULT_OUTPUT_DIR`: Default output directory
- `DEFAULT_CONCURRENCY`: Default crawler concurrency (default: 2)
- `DEFAULT_DEPTH`: Default crawl depth (default: 1)

**Crawler Configuration:**
Settings in `src/aisixiang_crawler/settings.py` control:
- Crawl politeness (delays, throttling, retries)
- Output directory and file handling
- Request headers and user agent
- Environment variable overrides

Key environment variables:
- `CONCURRENT_REQUESTS`: Number of parallel requests
- `DOWNLOAD_DELAY`: Delay between requests  
- `AISIXIANG_OUTPUT_DIR`: Output directory (default: `output/aisixiang`)
- `AISIXIANG_OVERWRITE`: Whether to overwrite existing files

### Output Structure

```
output/aisixiang/
├── index.jsonl          # Index of successfully processed articles
├── failed.jsonl         # Log of failed extractions
└── {id}_{slug}.md       # Article files with YAML front matter
```

Each Markdown file contains:
- YAML front matter with title, author, date, source URL, etc.
- Article content extracted by trafilatura

## Debug Utilities

The project includes specialized debug scripts for development and troubleshooting:

```bash
# Test link extraction from any page
python debug_link_extraction.py

# Trace complete crawl path and depth logic
python debug_crawl_path.py  

# Test spider parsing logic directly
python test_spider_directly.py
```

These utilities help diagnose issues with link extraction, depth handling, and crawl behavior.

## Development Notes

- The crawler respects robots.txt and implements polite crawling with delays
- Uses trafilatura for robust content extraction from Chinese web pages
- Handles encoding issues and provides text-to-Markdown fallback
- Test fixtures in `tests/fixtures/` contain sample HTML pages
- **Fixed Issues**: Resolved depth logic bugs and navigation link interference

## Testing Strategy

- Unit tests for utilities (slugification, URL extraction, front matter)
- Integration tests for spider and pipeline components  
- Fixtures with real HTML samples for extraction testing
- Debug utilities for manual verification and troubleshooting
- **Status**: All 12 tests pass successfully

## Troubleshooting

### Common Issues

1. **Wrong articles being crawled**: 
   - This was caused by navigation link following, now fixed in detail-only mode
   - Use `--depth 1` for most use cases

2. **Empty output directory**:
   - Check if URLs match the detail page pattern `/data/\d+\.html`
   - Use debug utilities to verify link extraction

3. **Command line argument errors**:
   - Ensure URL is properly quoted: `"https://www.aisixiang.com/..."`
   - Write command on single line to avoid parsing issues

## Web Application Deployment

### Docker Deployment (Recommended)

```bash
# Build and run with docker-compose
docker-compose up -d

# Or build and run manually
docker build -t aisixiang-crawler .
docker run -d -p 8000:8000 -v $(pwd)/output:/app/output aisixiang-crawler
```

### System Service Deployment

```bash
# Run the deployment script (Ubuntu/Debian)
sudo bash deploy/install.sh

# Check service status
sudo systemctl status aisixiang-crawler

# View logs
sudo journalctl -u aisixiang-crawler -f
```

### Manual Deployment

```bash
# Install dependencies
pip install fastapi uvicorn[standard] jinja2 python-multipart websockets pydantic pydantic-settings

# Start the application
python run_web_app.py

# Access via browser: http://localhost:8000
```

### Environment Variables

```bash
# Server Configuration
export WEB_APP_HOST=0.0.0.0
export WEB_APP_PORT=8000

# Task Management
export MAX_CONCURRENT_TASKS=3
export DEFAULT_OUTPUT_DIR=output/aisixiang

# Crawler Settings
export DEFAULT_CONCURRENCY=2
export DEFAULT_DEPTH=1
```

## Web Application Features

### Task Management
- ✅ Create crawl tasks with batch URL input
- ✅ Real-time task progress monitoring  
- ✅ Task queue management with configurable concurrency
- ✅ Task history and status tracking
- ✅ Failed task retry and error handling

### User Interface
- ✅ Modern responsive web interface
- ✅ Real-time updates via WebSocket
- ✅ Task creation wizard with URL validation
- ✅ Live log streaming and filtering
- ✅ System configuration management

### API Endpoints
- `/api/v1/tasks/` - Task management
- `/api/v1/config/` - Configuration management  
- `/health` - Health check
- `/ws` - WebSocket for real-time updates

### Monitoring & Logging
- ✅ Real-time task status updates
- ✅ Comprehensive logging system
- ✅ Task execution metrics
- ✅ System health monitoring