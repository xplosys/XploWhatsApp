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


class _Graph:
    """Answers 36008 (code tied to another address) unless the exchange names no address."""

    def __init__(self) -> None:
        self.calls: list[str | None] = []

    async def exchange_code(self, code: str, redirect_uri: str | None = None) -> str:
        from app.modules.whatsapp.graph import REDIRECT_MISMATCH_SUBCODE, GraphError

        self.calls.append(redirect_uri)
        if redirect_uri is not None:
            raise GraphError("redirect_uri mismatch", code=100, subcode=REDIRECT_MISMATCH_SUBCODE)
        return "EAAG-token"


async def test_popup_code_falls_back_to_no_address(own_site: None) -> None:
    from app.modules.whatsapp.service import exchange_signup_code

    graph = _Graph()
    token = await exchange_signup_code(graph, "code", "https://chat.xplosys.tech/whatsapp")  # type: ignore[arg-type]
    assert token == "EAAG-token"
    assert graph.calls == ["https://chat.xplosys.tech/whatsapp", None]
