import os
import tempfile

from aisixiang_crawler.items import ArticleItem
from aisixiang_crawler.pipelines import MarkdownPipeline


class DummyCrawler:
	class Settings(dict):
		def get(self, key, default=None):
			return super().get(key, default)

		def getbool(self, key, default=False):
			return bool(super().get(key, default))

	def __init__(self, output_dir):
		self.settings = self.Settings({
			"AISIXIANG_OUTPUT_DIR": output_dir,
			"AISIXIANG_OVERWRITE": True,
			"AISIXIANG_WRITE_INDEX": True,
		})


def test_markdown_pipeline_saves_file():
	with tempfile.TemporaryDirectory() as tmpdir:
		crawler = DummyCrawler(tmpdir)
		pipeline = MarkdownPipeline.from_crawler(crawler)
		pipeline.open_spider(spider=None)
		item = ArticleItem(
			url="https://www.aisixiang.com/data/21616.html",
			article_id="21616",
			title="标题",
			authors=["张五常"],
			date="2008-10-24",
			markdown="# 正文\n\n内容",
			metadata={},
		)
		pipeline.process_item(item, spider=None)

		files = os.listdir(tmpdir)
		assert any(f.endswith(".md") for f in files)
		assert "index.jsonl" in files
		pipeline.close_spider(spider=None)

