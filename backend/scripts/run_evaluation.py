"""Standalone CLI script to evaluate the intent model on the held-out test split and save metrics to MongoDB."""

import argparse
import asyncio
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.pipeline.evaluate import run_evaluation


def main() -> None:
    parser = argparse.ArgumentParser(description="Run held-out test set evaluation.")
    parser.add_argument(
        "--max-samples",
        type=int,
        default=None,
        help="Optional cap on held-out test rows (defaults to full 20 percent test split).",
    )
    args = parser.parse_args()

    try:
        result = asyncio.run(run_evaluation(max_samples=args.max_samples))
    except RuntimeError as exc:
        print(f"Evaluation aborted: {exc}", file=sys.stderr)
        sys.exit(1)

    printable = {
        "model_version": result["model_version"],
        "test_size": result["test_size"],
        "accuracy": result["accuracy"],
        "precision": result["precision"],
        "recall": result["recall"],
        "f1": result["f1"],
        "confusion_matrix": result["confusion_matrix"],
    }
    print(json.dumps(printable, indent=2))


if __name__ == "__main__":
    main()
