from dataclasses import dataclass
from typing import Any
from typing import Callable
from typing import Optional

from django.urls import reverse


@dataclass
class Tab:
    name: str
    label: str
    url_name: str
    order: int
    condition: Optional[Callable] = None

    def get_url(self):
        try:
            return reverse(self.url_name)
        except Exception:
            return "#"

    def is_visible(self, request):
        if self.condition:
            return self.condition(request)
        return True


class TabRegistry:
    _tabs: list[Tab] = []

    @classmethod
    def register(cls, tab: Tab):
        cls._tabs.append(tab)
        cls._tabs.sort(key=lambda x: x.order)

    @classmethod
    def get_tabs(cls, request):
        return [t for t in cls._tabs if t.is_visible(request)]


class UrlRegistry:
    _patterns: list[Any] = []

    @classmethod
    def register(cls, pattern):
        cls._patterns.append(pattern)

    @classmethod
    def get_patterns(cls):
        return cls._patterns
