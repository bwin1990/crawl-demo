import datetime
import logging
import os
import re
from typing import List

try:
	from slugify import slugify as _slugify
except Exception:  # pragma: no cover - graceful fallback
	_slugify = None


LOGGER = logging.getLogger("aisixiang.utils")


DETAIL_RE = re.compile(r"/data/(\d+)\.html$")


def extract_article_id(url: str) -> str:
	match = DETAIL_RE.search(url)
	if not match:
		raise ValueError(f"Cannot extract article id from URL: {url}")
	return match.group(1)


def slugify_title(title: str, max_length: int = 80) -> str:
	text = (title or "").strip()
	if not text:
		return "untitled"
	if _slugify:
		value = _slugify(text, max_length=max_length)
	else:
		# basic fallback: keep CJK, letters, digits, hyphen and underscore
		value = re.sub(r"\s+", "-", text)
		value = re.sub(r"[^\w\-\u4e00-\u9fff]", "", value)
		value = value[:max_length]
	return value or "untitled"


def ensure_dir(path: str) -> None:
	if not os.path.exists(path):
		os.makedirs(path, exist_ok=True)
		LOGGER.debug("Created directory: %s", path)


def build_front_matter(
	*,
	title: str,
	authors: List[str],
	date: str,
	source_url: str,
	site: str,
	language: str,
	retrieved_at: str,
	article_id: str,
) -> str:
	def esc(s: str) -> str:
		return (s or "").replace("\"", "\\\"")

	lines = [
		"---",
		f'title: "{esc(title)}"',
		f'author: "{esc(", ".join(authors) if authors else "")}"',
		f'date: "{esc(date)}"',
		f'source_url: "{esc(source_url)}"',
		f'site: "{esc(site)}"',
		f'language: "{esc(language)}"',
		f'retrieved_at: "{esc(retrieved_at)}"',
		f'id: "{esc(article_id)}"',
		"---",
		"",
	]
	# 以两个换行结束，保证 Front Matter 与正文之间有一个空行
	return "\n".join(lines) + "\n"


def now_iso() -> str:
	return datetime.datetime.now().isoformat(timespec="seconds")


def text_to_markdown(text: str) -> str:
	"""将纯文本分段转换为简单 Markdown。

	- 连续空行视为段落分隔
	- 保留中文标点，不做额外格式化
	"""
	if not text:
		return ""
	# 标准化换行
	lines = [ln.rstrip() for ln in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
	blocks: List[str] = []
	buf: List[str] = []
	for ln in lines:
		if ln.strip():
			buf.append(ln)
		else:
			if buf:
				blocks.append(" ".join(buf).strip())
				buf = []
	if buf:
		blocks.append(" ".join(buf).strip())
	return "\n\n".join(blocks)

