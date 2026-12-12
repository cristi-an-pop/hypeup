"""Calls to the ai-worker (port 8001). Only when WORKER_MODE=worker; callers fall back to offline results on any error."""
from __future__ import annotations

import logging
from typing import Any

import httpx

from .config import Settings

log = logging.getLogger("hypeup.worker")


class WorkerUnavailable(Exception):
    pass


def post(settings: Settings, path: str, body: dict[str, Any], timeout: float) -> Any:
    if settings.worker_mode != "worker":
        raise WorkerUnavailable("WORKER_MODE is not 'worker'")
    try:
        response = httpx.post(f"{settings.ai_worker_url.rstrip('/')}{path}", json=body, timeout=timeout)
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, ValueError) as error:
        log.warning("ai-worker %s failed: %s", path, error)
        raise WorkerUnavailable(str(error)) from error
