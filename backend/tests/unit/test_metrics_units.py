"""Metrics are best effort: a failed write never reaches the caller."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.core import metrics


class _Broken:
    def labels(self, *_: object) -> _Broken:
        raise PermissionError(13, "Permission denied", "counter_17.db")


@pytest.mark.parametrize("name", ["AI_ATTEMPTS", "AI_LATENCY"])
def test_observe_ai_survives_unwritable_metrics(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    monkeypatch.setattr(metrics, name, _Broken())
    attempt = SimpleNamespace(provider="groq", outcome="ok", latency_ms=420)
    metrics.observe_ai([attempt])  # must not raise


@pytest.mark.parametrize("name", ["TASKS", "TASK_LATENCY"])
def test_observe_task_survives_unwritable_metrics(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    monkeypatch.setattr(metrics, name, _Broken())
    metrics.observe_task("app.workers.tasks.ai.ai_auto_reply", 1.5, "replied")  # must not raise
