import json
import os
import tempfile

from scrapy.http import HtmlResponse, Request

from aisixiang_crawler.spiders.aisixiang_spider import AisixiangSpider


def fake_response(url: str, body: str, status: int = 200) -> HtmlResponse:
	request = Request(url=url)
	response = HtmlResponse(url=url, request=request, body=body.encode("utf-8"), encoding="utf-8")
	response.status = status
	return response


def test_http_error_recorded(monkeypatch, tmp_path):
	# 重定向输出目录到临时目录
	monkeypatch.setenv("AISIXIANG_OUTPUT_DIR", str(tmp_path))
	spider = AisixiangSpider()
	# 404 页面
	resp = fake_response("https://www.aisixiang.com/data/999999999.html", "not found", status=404)
	list(spider.parse_detail(resp))
	failed = tmp_path / "failed.jsonl"
	assert failed.exists(), "failed.jsonl should be created"
	rows = [json.loads(x) for x in failed.read_text(encoding="utf-8").splitlines() if x.strip()]
	assert any(r.get("status") == 404 for r in rows)


def test_empty_content_recorded(monkeypatch, tmp_path):
	monkeypatch.setenv("AISIXIANG_OUTPUT_DIR", str(tmp_path))
	spider = AisixiangSpider()
	# 构造一个无法抽取正文的空页面
	resp = fake_response("https://www.aisixiang.com/data/21617.html", "<html><head><title>x</title></head><body></body></html>")
	list(spider.parse_detail(resp))
	failed = tmp_path / "failed.jsonl"
	assert failed.exists()
	rows = [json.loads(x) for x in failed.read_text(encoding="utf-8").splitlines() if x.strip()]
	assert any(r.get("reason") == "empty_content" for r in rows)

