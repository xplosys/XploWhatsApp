"""Embedded Signup code exchange: which redirect_uri values we retry with."""

from __future__ import annotations

import pytest

from app.core.config import get_settings
from app.modules.whatsapp.service import redirect_uri_candidates


@pytest.fixture
def own_site(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FRONTEND_BASE_URL", "https://chat.xplosys.tech")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_candidates_cover_page_with_and_without_slash(own_site: None) -> None:
    assert redirect_uri_candidates("https://chat.xplosys.tech/whatsapp") == [
        "https://chat.xplosys.tech/whatsapp",
        "https://chat.xplosys.tech/whatsapp/",
        "https://chat.xplosys.tech/",
    ]


def test_root_page_has_no_duplicates(own_site: None) -> None:
    assert redirect_uri_candidates("https://chat.xplosys.tech/") == ["https://chat.xplosys.tech/"]


def test_query_and_fragment_are_dropped(own_site: None) -> None:
    got = redirect_uri_candidates("https://chat.xplosys.tech/whatsapp?code=abc#x")
    assert all("?" not in c and "#" not in c and "code=" not in c for c in got)


@pytest.mark.parametrize(
    "url",
    [
        None,
        "",
        "https://evil.example/whatsapp",
        "https://chat.xplosys.tech.evil.example/",
        "javascript:alert(1)",
    ],
)
def test_foreign_or_missing_pages_are_never_tried(own_site: None, url: str | None) -> None:
    assert redirect_uri_candidates(url) == []
