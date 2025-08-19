import re

from aisixiang_crawler.utils import extract_article_id, slugify_title, build_front_matter


def test_extract_article_id():
	assert extract_article_id("https://www.aisixiang.com/data/21616.html") == "21616"


def test_slugify_title_basic():
	s = slugify_title("张五常：中国的经济制度（上）")
	assert s  # non-empty
	assert len(s) <= 80


def test_build_front_matter():
	fm = build_front_matter(
		title="标题",
		authors=["张五常"],
		date="2008-10-24",
		source_url="https://www.aisixiang.com/data/21616.html",
		site="aisixiang.com",
		language="zh-CN",
		retrieved_at="2025-01-01T00:00:00",
		article_id="21616",
	)
	assert fm.startswith("---\n") and fm.endswith("\n\n")
	assert "title:" in fm and "source_url:" in fm and "id:" in fm

