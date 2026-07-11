from __future__ import annotations

import subprocess

import httpx

from app.ai_bootstrap import bootstrap_local_ai
from app.config import Settings


def test_ai_bootstrap_checks_service_and_pulls_both_models(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr("app.ai_bootstrap.shutil.which", lambda _name: "/usr/local/bin/ollama")
    calls: list[tuple[list[str], str]] = []

    def runner(command, *, check, env, text):  # type: ignore[no-untyped-def]
        assert check is True
        assert text is True
        calls.append((command, env["OLLAMA_HOST"]))
        return subprocess.CompletedProcess(command, 0)

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == httpx.URL("http://ollama.test/api/version")
        return httpx.Response(200, json={"version": "0.31.1"})

    settings = Settings(
        auto_seed=False,
        ollama_base_url="http://ollama.test",
        ollama_model="gemma4:12b",
        ollama_embed_model="embeddinggemma",
    )
    models = bootstrap_local_ai(
        settings,
        transport=httpx.MockTransport(handler),
        runner=runner,
    )

    assert models == ["gemma4:12b", "embeddinggemma"]
    assert calls == [
        (["/usr/local/bin/ollama", "pull", "gemma4:12b"], "http://ollama.test"),
        (["/usr/local/bin/ollama", "pull", "embeddinggemma"], "http://ollama.test"),
    ]
