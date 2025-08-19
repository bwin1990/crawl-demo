# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Scrapy-based web crawler designed to extract articles from aisixiang.com, a Chinese academic website. The crawler extracts content using trafilatura and saves articles as Markdown files with YAML front matter.

## Key Commands

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Run the Crawler
```bash
# Basic crawl with default settings
python debug/run_crawl.py

# Crawl with specific start URL and depth
python debug/run_crawl.py --start "https://www.aisixiang.com/data/21616.html" --depth 2

# Run with custom concurrency and logging
python debug/run_crawl.py --concurrency 1 --log DEBUG
```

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

### Core Components

1. **Spider** (`src/aisixiang_crawler/spiders/aisixiang_spider.py`):
   - Extracts detail page URLs using regex pattern `/data/\d+\.html`
   - Follows navigation links up to configurable depth
   - Uses trafilatura to extract article content and metadata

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

## Development Notes

- The crawler respects robots.txt and implements polite crawling with delays
- Uses trafilatura for robust content extraction from Chinese web pages
- Handles encoding issues and provides text-to-Markdown fallback
- Test fixtures in `tests/fixtures/` contain sample HTML pages
- Debug scripts in `debug/` folder for testing individual components

## Testing Strategy

- Unit tests for utilities (slugification, URL extraction, front matter)
- Integration tests for spider and pipeline components  
- Fixtures with real HTML samples for extraction testing
- End-to-end tests in debug folder for manual verification