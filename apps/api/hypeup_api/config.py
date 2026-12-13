"""Settings from the environment and the repo-root .env. Only the variables the api needs are read."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
FIXTURES_DIR = REPO_ROOT / "contracts" / "fixtures"


def _dotenv(name: str) -> str | None:
    env_file = REPO_ROOT / ".env"
    if not env_file.is_file():
        return None
    match = re.search(rf"^{re.escape(name)}=(.*)$", env_file.read_text(encoding="utf-8"), re.MULTILINE)
    return match.group(1).strip() if match else None


def env(name: str, default: str) -> str:
    value = os.getenv(name) or _dotenv(name)
    return value if value else default


def _sqlite_path(url: str) -> Path:
    if not url.startswith("sqlite:///"):
        raise ValueError("DATABASE_URL must be sqlite:///<path> for the hackathon build")
    path = Path(url.removeprefix("sqlite:///"))
    return path if path.is_absolute() else REPO_ROOT / path


def _uploads_path(raw: str) -> Path:
    path = Path(raw.strip())
    return path if path.is_absolute() else REPO_ROOT / path


@dataclass
class Settings:
    database_path: Path = field(default_factory=lambda: _sqlite_path(env("DATABASE_URL", "sqlite:///./hypeup.db")))
    uploads_dir: Path = field(default_factory=lambda: _uploads_path(env("UPLOADS_DIR", "uploads")))
    ai_worker_url: str = field(default_factory=lambda: env("AI_WORKER_URL", "http://localhost:8001"))
    # worker: call the ai-worker (audit, clips, tag suggestions), falling back to offline results if it fails;
    # mock: never call it.
    worker_mode: str = field(default_factory=lambda: env("WORKER_MODE", "worker"))
    audit_timeout_sec: float = field(default_factory=lambda: float(env("AUDIT_TIMEOUT_SEC", "180")))
    clips_timeout_sec: float = field(default_factory=lambda: float(env("CLIPS_TIMEOUT_SEC", "300")))
    platform_fee_pct: Decimal = field(default_factory=lambda: Decimal(env("PLATFORM_FEE_PCT", "10")))
    # cache: cached demo numbers (contracts/fixtures/post-metrics.json). Scraping real posts is not built yet.
    metrics_source: str = field(default_factory=lambda: env("METRICS_SOURCE", "cache"))
    # Platform benchmarks show a segment's numbers only with at least this many creators in it (never below 2).
    synthetic_demo: bool = field(default_factory=lambda: env("SYNTHETIC_DEMO", "false").lower() in ("1", "true", "yes"))
    benchmark_min_creators: int = field(default_factory=lambda: max(2, int(env("BENCHMARK_MIN_CREATORS", "5"))))
    metrics_recheck_max_days: int = field(default_factory=lambda: int(env("METRICS_RECHECK_MAX_DAYS", "5")))
    metrics_recheck_interval_hours: int = field(default_factory=lambda: int(env("METRICS_RECHECK_INTERVAL_HOURS", "24")))
    # Signs demo login tokens. The default is fine for a local demo; set API_TOKEN_SECRET anywhere shared.
    token_secret: str = field(default_factory=lambda: env("API_TOKEN_SECRET", "hypeup-local-demo-only"))
    cors_origins: list[str] = field(default_factory=lambda: [o.strip() for o in env(
        "API_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",") if o.strip()])

    def __post_init__(self) -> None:
        if not Decimal(0) <= self.platform_fee_pct <= Decimal(100):
            raise ValueError("PLATFORM_FEE_PCT must be between 0 and 100")
        if self.worker_mode not in ("worker", "mock"):
            raise ValueError("WORKER_MODE must be 'worker' or 'mock'")
