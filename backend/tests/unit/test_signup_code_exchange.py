"""Embedded Signup: which redirect address the code exchange may name."""

from __future__ import annotations

import pytest

from app.core.config import get_settings
from app.modules.whatsapp.service import signup_redirect_uri_allowed


@pytest.fixture
def own_site(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FRONTEND_BASE_URL", "https://chat.xplosys.tech")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_sign_up_page_is_allowed(own_site: None) -> None:
    assert signup_redirect_uri_allowed("https://chat.xplosys.tech/whatsapp")


@pytest.mark.parametrize(
    "uri",
    [
        "https://chat.xplosys.tech/",
        "https://chat.xplosys.tech/whatsapp/",
        "https://chat.xplosys.tech/whatsapp?code=abc",
        "https://chat.xplosys.tech/whatsapp#x",
        "https://evil.example/whatsapp",
        "https://chat.xplosys.tech.evil.example/whatsapp",
        "javascript:alert(1)",
        "",
    ],
)
def test_other_addresses_are_refused(own_site: None, uri: str) -> None:
    assert not signup_redirect_uri_allowed(uri)
