"""测试导航页面的链接提取能力"""
import pytest
from pathlib import Path
from scrapy.http import HtmlResponse, Request
from scrapy.linkextractors import LinkExtractor

from aisixiang_crawler.spiders.aisixiang_spider import AisixiangSpider, DETAIL_RE


FIXTURES = Path(__file__).parent / "fixtures"


def fake_response(url: str, body: str, meta: dict = None) -> HtmlResponse:
	"""创建模拟的 Scrapy Response"""
	request = Request(url=url, meta=meta or {})
	response = HtmlResponse(url=url, request=request, body=body.encode("utf-8"), encoding="utf-8")
	return response


@pytest.fixture
def navigation_html() -> str:
	"""郑振铎专栏页 HTML 夹具"""
	path = FIXTURES / "navigation_zhengzhenduo.html"
	return path.read_text(encoding="utf-8")


def test_detail_regex_pattern():
	"""测试详情页正则是否正确匹配"""
	assert DETAIL_RE.match("https://www.aisixiang.com/data/123456.html")
	assert DETAIL_RE.match("https://www.aisixiang.com/data/21616.html")
	assert not DETAIL_RE.match("https://www.aisixiang.com/thinktank/ZhengZhenduo.html")
	assert not DETAIL_RE.match("https://www.aisixiang.com/login")


def test_link_extractor_detail_links(navigation_html):
	"""测试 LinkExtractor 能否从导航页正确提取详情页链接"""
	spider = AisixiangSpider()
	resp = fake_response("https://www.aisixiang.com/thinktank/ZhengZhenduo.html", navigation_html)
	
	# 使用 spider 的详情页链接提取器
	detail_links = spider.detail_extractor.extract_links(resp)
	detail_urls = [link.url for link in detail_links]
	
	# 验证提取到的详情页链接
	assert len(detail_urls) > 0, "应该提取到至少一个详情页链接"
	
	expected_detail_urls = [
		"https://www.aisixiang.com/data/123456.html",
		"https://www.aisixiang.com/data/123457.html", 
		"https://www.aisixiang.com/data/234567.html",
		"https://www.aisixiang.com/data/345678.html",
		"https://www.aisixiang.com/data/345686.html",
	]
	
	for expected_url in expected_detail_urls:
		assert expected_url in detail_urls, f"应该提取到链接: {expected_url}"
	
	print(f"✓ 成功提取到 {len(detail_urls)} 个详情页链接:")
	for url in detail_urls[:5]:  # 显示前5个
		print(f"  - {url}")


def test_link_extractor_excludes_navigation(navigation_html):
	"""测试 LinkExtractor 正确排除导航和非内容链接"""
	spider = AisixiangSpider()
	resp = fake_response("https://www.aisixiang.com/thinktank/ZhengZhenduo.html", navigation_html)
	
	# 使用 spider 的同域链接提取器（排除详情页）
	navigation_links = spider.same_domain_extractor.extract_links(resp)
	navigation_urls = [link.url for link in navigation_links]
	
	# 验证不包含详情页链接
	for url in navigation_urls:
		assert not DETAIL_RE.match(url), f"导航链接提取器不应包含详情页: {url}"
	
	# 验证包含导航链接
	expected_navigation_urls = [
		"https://www.aisixiang.com/thinktank/",
		"https://www.aisixiang.com/login",
		"https://www.aisixiang.com/about",
	]
	
	for expected_url in expected_navigation_urls:
		assert expected_url in navigation_urls, f"应该提取到导航链接: {expected_url}"
	
	print(f"✓ 导航链接提取器正确排除详情页，提取到 {len(navigation_urls)} 个导航链接")


def test_spider_parse_navigation_generates_requests(navigation_html):
	"""测试 spider.parse 对导航页能生成正确的请求"""
	spider = AisixiangSpider(allowed_depth=2)
	resp = fake_response("https://www.aisixiang.com/thinktank/ZhengZhenduo.html", navigation_html, meta={"depth": 0})
	
	# 调用 spider 的 parse 方法
	requests = list(spider.parse(resp))
	request_urls = [req.url for req in requests]
	
	# 验证生成的请求包含详情页
	detail_requests = [url for url in request_urls if DETAIL_RE.match(url)]
	navigation_requests = [url for url in request_urls if not DETAIL_RE.match(url)]
	
	assert len(detail_requests) > 0, "应该生成详情页请求"
	assert len(navigation_requests) > 0, "应该生成导航页请求"
	
	print(f"✓ 从导航页生成 {len(detail_requests)} 个详情页请求和 {len(navigation_requests)} 个导航页请求")
	print("详情页请求示例:")
	for url in detail_requests[:3]:
		print(f"  - {url}")


def test_edge_cases():
	"""测试边界情况"""
	# 空页面
	empty_html = "<html><body></body></html>"
	spider = AisixiangSpider()
	resp = fake_response("https://www.aisixiang.com/empty", empty_html)
	
	detail_links = spider.detail_extractor.extract_links(resp)
	assert len(detail_links) == 0, "空页面不应提取到任何链接"
	
	# 包含相对链接的页面
	relative_html = '''
	<html><body>
		<a href="/data/123.html">相对链接</a>
		<a href="https://external.com/data/456.html">外域链接</a>
		<a href="mailto:test@example.com">邮件链接</a>
	</body></html>
	'''
	resp = fake_response("https://www.aisixiang.com/test", relative_html)
	detail_links = spider.detail_extractor.extract_links(resp)
	
	# 应该只提取到域内的详情页链接
	detail_urls = [link.url for link in detail_links]
	assert "https://www.aisixiang.com/data/123.html" in detail_urls
	assert not any("external.com" in url for url in detail_urls)
	assert not any("mailto:" in url for url in detail_urls)
	
	print("✓ 边界情况测试通过")


if __name__ == "__main__":
	pytest.main([__file__, "-v"])
