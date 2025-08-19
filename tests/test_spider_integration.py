import json
from pathlib import Path

import pytest
from scrapy.http import HtmlResponse, Request

from aisixiang_crawler.spiders.aisixiang_spider import AisixiangSpider


FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def sample_detail_html() -> str:
	path = FIXTURES / "detail_21616.html"
	return path.read_text(encoding="utf-8")


def fake_response(url: str, body: str) -> HtmlResponse:
	request = Request(url=url)
	response = HtmlResponse(url=url, request=request, body=body.encode("utf-8"), encoding="utf-8")
	return response


def test_parse_detail(sample_detail_html):
	spider = AisixiangSpider()
	resp = fake_response("https://www.aisixiang.com/data/21616.html", sample_detail_html)
	items = list(spider.parse_detail(resp))
	assert len(items) == 1
	item = items[0]
	assert item.article_id == "21616"
	assert item.url.endswith("21616.html")
	assert item.title
	assert isinstance(item.metadata, dict)

