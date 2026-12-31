"""Retrain the classifier and print its real evaluation. Run: python scripts/train.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.core.config import get_settings  # noqa: E402
from app.ml.classifier import train  # noqa: E402

metrics = train(get_settings().model_dir)
print(json.dumps({k: metrics[k] for k in ("selected", "examples", "scores")}, indent=2))
