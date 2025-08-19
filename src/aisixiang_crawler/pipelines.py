import json
import logging
import os
from typing import Any, Dict

from .items import ArticleItem
from .utils import ensure_dir, build_front_matter, slugify_title, now_iso


LOGGER = logging.getLogger("aisixiang.pipeline")


class MarkdownPipeline:
	"""Pipeline：将 ArticleItem 渲染为 Markdown 文件并落盘。

	设置：
	- AISIXIANG_OUTPUT_DIR：输出目录（默认 "output/aisixiang"）
	- AISIXIANG_OVERWRITE: 是否覆盖同名文件（默认 True）
	- AISIXIANG_WRITE_INDEX: 是否写入 index.jsonl（默认 True）
	"""

	def __init__(self, output_dir: str, overwrite: bool, write_index: bool):
		self.output_dir = output_dir
		self.overwrite = overwrite
		self.write_index = write_index
		self._index_fp = None

	@classmethod
	def from_crawler(cls, crawler):
		settings = crawler.settings
		output_dir = settings.get("AISIXIANG_OUTPUT_DIR", "output/aisixiang")
		overwrite = settings.getbool("AISIXIANG_OVERWRITE", True)
		write_index = settings.getbool("AISIXIANG_WRITE_INDEX", True)
		return cls(output_dir, overwrite, write_index)

	def open_spider(self, spider):
		ensure_dir(self.output_dir)
		if self.write_index:
			index_path = os.path.join(self.output_dir, "index.jsonl")
			self._index_fp = open(index_path, "a", encoding="utf-8")
			LOGGER.info("Index file opened: %s", index_path)

		# 准备失败清单文件（按需写入）
		self._failed_path = os.path.join(self.output_dir, "failed.jsonl")

	def close_spider(self, spider):
		if self._index_fp:
			self._index_fp.close()
			LOGGER.info("Index file closed")

	def process_item(self, item: ArticleItem, spider):
		assert isinstance(item, ArticleItem)
		title_slug = slugify_title(item.title)
		filename = f"{item.article_id}_{title_slug}.md"
		filepath = os.path.join(self.output_dir, filename)

		if os.path.exists(filepath) and not self.overwrite:
			LOGGER.info("Skip existing file (overwrite disabled): %s", filepath)
			return item

		front_matter = build_front_matter(
			title=item.title,
			authors=item.authors,
			date=item.date or "",
			source_url=item.url,
			site="aisixiang.com",
			language="zh-CN",
			retrieved_at=now_iso(),
			article_id=item.article_id,
		)

		content = (item.markdown or "").strip()
		with open(filepath, "w", encoding="utf-8") as f:
			f.write(front_matter)
			f.write(content)

		LOGGER.info("Saved markdown: %s (%d bytes)", filepath, len(content))

		if self.write_index and self._index_fp:
			row: Dict[str, Any] = {
				"id": item.article_id,
				"url": item.url,
				"title": item.title,
				"authors": item.authors,
				"date": item.date,
				"path": filepath,
			}
			self._index_fp.write(json.dumps(row, ensure_ascii=False) + "\n")

		return item


def record_failure(output_dir: str, data: Dict[str, Any]) -> None:
	"""将失败记录附加写入 failed.jsonl。"""
	ensure_dir(output_dir)
	path = os.path.join(output_dir, "failed.jsonl")
	with open(path, "a", encoding="utf-8") as f:
		f.write(json.dumps(data, ensure_ascii=False) + "\n")

