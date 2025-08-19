from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional


@dataclass
class ArticleItem:
	url: str
	article_id: str
	title: str
	authors: List[str] = field(default_factory=list)
	date: Optional[str] = None
	markdown: str = ""
	metadata: Dict[str, Any] = field(default_factory=dict)

