"""Tests never reach a real ai-worker or any keyed API: force the offline audit and an unusable worker address."""
import os

os.environ["WORKER_MODE"] = "mock"
os.environ["AI_WORKER_URL"] = "http://127.0.0.1:9"  # discard port; nothing listens there
