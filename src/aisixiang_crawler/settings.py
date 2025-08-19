import os


BOT_NAME = "aisixiang_crawler"

SPIDER_MODULES = [
	"aisixiang_crawler.spiders",
]
NEWSPIDER_MODULE = "aisixiang_crawler.spiders"

ROBOTSTXT_OBEY = True

CONCURRENT_REQUESTS = int(os.getenv("CONCURRENT_REQUESTS", "2"))
DOWNLOAD_DELAY = float(os.getenv("DOWNLOAD_DELAY", "2.0"))
RANDOMIZE_DOWNLOAD_DELAY = True

COOKIES_ENABLED = False

AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 1.0
AUTOTHROTTLE_MAX_DELAY = 10.0
AUTOTHROTTLE_TARGET_CONCURRENCY = 1.0

RETRY_TIMES = 3

DEFAULT_REQUEST_HEADERS = {
	"User-Agent": os.getenv(
		"USER_AGENT",
		"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
		"(KHTML, like Gecko) Chrome/126.0 Safari/537.36",
	),
	"Accept-Language": "zh-CN,zh;q=0.9",
}

ITEM_PIPELINES = {
	"aisixiang_crawler.pipelines.MarkdownPipeline": 300,
}

AISIXIANG_OUTPUT_DIR = os.getenv("AISIXIANG_OUTPUT_DIR", "output/aisixiang")
AISIXIANG_OVERWRITE = os.getenv("AISIXIANG_OVERWRITE", "true").lower() == "true"
AISIXIANG_WRITE_INDEX = os.getenv("AISIXIANG_WRITE_INDEX", "true").lower() == "true"

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

