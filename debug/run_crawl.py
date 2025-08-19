import os
import sys

# 允许从仓库根目录直接运行
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
SRC = os.path.join(ROOT, "src")
if SRC not in sys.path:
	sys.path.insert(0, SRC)

os.environ.setdefault("SCRAPY_SETTINGS_MODULE", "aisixiang_crawler.settings")

from scrapy.crawler import CrawlerProcess  # noqa: E402
from scrapy.utils.project import get_project_settings  # noqa: E402

from aisixiang_crawler.spiders.aisixiang_spider import AisixiangSpider  # noqa: E402


def main():
	import argparse

	parser = argparse.ArgumentParser(description="Run Aisixiang spider for debugging")
	parser.add_argument("--start", dest="start", default="https://www.aisixiang.com/", help="Start URL(s), comma-separated")
	parser.add_argument("--depth", dest="depth", type=int, default=2, help="Max depth for traversal")
	parser.add_argument("--concurrency", dest="concurrency", type=int, default=None, help="Concurrent requests")
	parser.add_argument("--log", dest="log", default="INFO", help="Log level")
	args = parser.parse_args()

	settings = get_project_settings()
	# 覆写并发与日志级别（可在 spider 中再次以 spider 优先级覆盖）
	if args.concurrency:
		settings.set("CONCURRENT_REQUESTS", int(args.concurrency))
	settings.set("LOG_LEVEL", args.log)

	process = CrawlerProcess(settings)
	process.crawl(
		AisixiangSpider,
		start_urls=args.start,
		allowed_depth=args.depth,
		concurrency=args.concurrency,
	)
	process.start()


if __name__ == "__main__":
	main()

