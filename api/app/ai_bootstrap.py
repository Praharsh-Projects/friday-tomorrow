from __future__ import annotations

import os
import shutil
import subprocess
from collections.abc import Callable

import httpx

from app.config import Settings

Runner = Callable[..., subprocess.CompletedProcess[str]]


def bootstrap_local_ai(
    settings: Settings,
    *,
    transport: httpx.BaseTransport | None = None,
    runner: Runner = subprocess.run,
) -> list[str]:
    executable = shutil.which("ollama")
    if not executable:
        raise RuntimeError("Ollama is not installed. Install it from https://ollama.com/download")

    with httpx.Client(timeout=3, transport=transport) as client:
        response = client.get(f"{settings.ollama_base_url.rstrip('/')}/api/version")
        response.raise_for_status()
        version = response.json().get("version")
        if not isinstance(version, str) or not version:
            raise RuntimeError("Ollama returned an invalid version response")

    environment = {**os.environ, "OLLAMA_HOST": settings.ollama_base_url}
    pulled: list[str] = []
    for model in (settings.ollama_model, settings.ollama_embed_model):
        runner(
            [executable, "pull", model],
            check=True,
            env=environment,
            text=True,
        )
        pulled.append(model)
    return pulled


def main() -> int:
    settings = Settings()
    try:
        models = bootstrap_local_ai(settings)
    except (RuntimeError, httpx.HTTPError, subprocess.CalledProcessError) as exc:
        print(f"Local AI setup failed: {exc}")
        return 1
    print(f"Local AI ready: {', '.join(models)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
