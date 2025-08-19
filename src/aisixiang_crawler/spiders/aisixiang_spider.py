import json
import os
import logging
import re
from typing import Iterable, Optional

import scrapy
import trafilatura
from scrapy.linkextractors import LinkExtractor

from ..items import ArticleItem
from ..pipelines import record_failure
from ..utils import extract_article_id, text_to_markdown


LOGGER = logging.getLogger("aisixiang.spider")


DETAIL_RE = re.compile(r"^https?://www\.aisixiang\.com/data/(\d+)\.html$")


class AisixiangSpider(scrapy.Spider):
	name = "aisixiang"
	allowed_domains = ["www.aisixiang.com"]

	def __init__(self, start_urls: Optional[str] = None, allowed_depth: int = 2, concurrency: Optional[int] = None, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.start_urls = []
		if start_urls:
			self.start_urls = [u.strip() for u in start_urls.split(",") if u.strip()]
		self.allowed_depth = int(allowed_depth)
		self.concurrency = int(concurrency) if concurrency is not None else None
		self.detail_extractor = LinkExtractor(allow=DETAIL_RE)
		self.same_domain_extractor = LinkExtractor(allow=r"^https?://www\.aisixiang\.com/", deny=(r"/data/\d+\.html",))

	def start_requests(self) -> Iterable[scrapy.Request]:
		# 在 spider 启动阶段尽早应用并发度（仅在 CLI 未提供 -s 时生效）
		try:
			if self.concurrency and getattr(self, "crawler", None) is not None:
				self.crawler.settings.set("CONCURRENT_REQUESTS", int(self.concurrency), priority="spider")
				LOGGER.info("Applied CONCURRENT_REQUESTS=%s via spider arg", self.concurrency)
		except Exception as e:  # 安全兜底，不影响启动
			LOGGER.debug("Failed to apply concurrency: %s", e)
		if not self.start_urls:
			yield scrapy.Request("https://www.aisixiang.com/", callback=self.parse, meta={"depth": 0})
		for url in self.start_urls:
			yield scrapy.Request(url, callback=self.parse, meta={"depth": 0})

	def parse(self, response: scrapy.http.Response, depth: int = 0):
		url = response.url
		depth = response.meta.get("depth", 0)
		LOGGER.debug("Parse URL: %s depth=%s", url, depth)

		if DETAIL_RE.match(url):
			yield from self.parse_detail(response)
			return

		# treat as listing page, always extract detail links first
		detail_links_found = 0
		for link in self.detail_extractor.extract_links(response):
			yield scrapy.Request(link.url, callback=self.parse, meta={"depth": depth + 1})
			detail_links_found += 1

		LOGGER.debug("Found %d detail links at depth %d: %s", detail_links_found, depth, url)

		# then check if we should continue following navigation links
		if depth >= self.allowed_depth:
			LOGGER.debug("Max depth reached, skipping navigation links at: %s", url)
			return

		nav_links_found = 0
		for link in self.same_domain_extractor.extract_links(response):
			yield scrapy.Request(link.url, callback=self.parse, meta={"depth": depth + 1})
			nav_links_found += 1

		LOGGER.debug("Found %d navigation links at depth %d: %s", nav_links_found, depth, url)

	def parse_detail(self, response: scrapy.http.Response):
		url = response.url
		status = getattr(response, "status", 200)
		# 兼容测试环境：self.crawler 可能不存在
		if getattr(self, "crawler", None) is not None:
			output_dir = self.crawler.settings.get("AISIXIANG_OUTPUT_DIR", "output/aisixiang")
		else:
			output_dir = os.getenv("AISIXIANG_OUTPUT_DIR", "output/aisixiang")
		if status >= 400:
			record_failure(output_dir, {"url": url, "status": status, "reason": "http_error"})
			LOGGER.warning("HTTP error at %s status=%s", url, status)
			return
		try:
			article_id = extract_article_id(url)
		except Exception as e:
			LOGGER.warning("Skip non-detail page: %s error=%s", url, e)
			return

		# Extract metadata and markdown via trafilatura
		meta_json = trafilatura.extract(response.text, url=url, output_format="json")
		meta = json.loads(meta_json) if meta_json else {}
		markdown = trafilatura.extract(response.text, url=url, output_format="markdown") or ""
		if not markdown:
			# 回退到纯文本再转 Markdown
			plain = trafilatura.extract(response.text, url=url, output_format="txt") or ""
			markdown = text_to_markdown(plain)
			if not markdown:
				record_failure(output_dir, {"url": url, "status": status, "reason": "empty_content"})
				LOGGER.warning("Empty content after extraction: %s", url)
				return

		title = meta.get("title") or response.css("title::text").get(default="").strip() or f"Article {article_id}"
		authors = meta.get("authors") or ([meta.get("author")] if meta.get("author") else [])
		date = meta.get("date") or ""

		yield ArticleItem(
			url=url,
			article_id=article_id,
			title=title,
			authors=authors,
			date=date,
			markdown=markdown,
			metadata=meta,
		)

