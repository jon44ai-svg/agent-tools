#!/usr/bin/env python3
"""Bayesian lognormal task-duration estimator. Stdlib only.

Model: for each task class, log(actual/predicted) ~ Normal(mu, sigma).
A weak prior (mu0=0, sigma0=0.7, pseudo-count n0) is updated with the
class history; predictions scale the raw median by exp(mu_posterior)
and report an 80% interval from the posterior predictive spread.

Usage:
    python3 scripts/estimate.py predict --median 60 --class coding \\
        --history history.json
    python3 scripts/estimate.py record --class coding --predicted 60 \\
        --actual 95 --history history.json
    python3 scripts/estimate.py stats --history history.json

History is a JSON list of {"class", "predicted", "actual", "ts"}.
A missing history file is treated as empty (predict uses the prior).
Durations are in whatever unit you use consistently (e.g. minutes).
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
import time
from pathlib import Path

MU0 = 0.0        # prior mean of log(actual/predicted): unbiased
SIGMA0 = 0.7     # prior sd of log-ratio (~2x typical error)
PSEUDO_COUNT = 2.0  # prior weight, in pseudo-observations
Z80 = 1.2815515655446004  # 90th percentile of standard normal


def load_history(path: str | Path) -> list[dict]:
    """Load history JSON; missing/empty file -> []. Raises on bad JSON."""
    p = Path(path)
    if not p.exists() or p.stat().st_size == 0:
        return []
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"history must be a JSON list: {p}")
    return data


def save_history(path: str | Path, history: list[dict]) -> None:
    Path(path).write_text(json.dumps(history, indent=2) + "\n",
                          encoding="utf-8")


def log_ratios(history: list[dict], task_class: str) -> list[float]:
    ratios = []
    for row in history:
        if row.get("class") != task_class:
            continue
        predicted, actual = row.get("predicted"), row.get("actual")
        if (isinstance(predicted, (int, float))
                and isinstance(actual, (int, float))
                and predicted > 0 and actual > 0):
            ratios.append(math.log(actual / predicted))
    return ratios


def posterior(ratios: list[float]) -> tuple[float, float]:
    """Posterior (mu, predictive sigma) for log-ratio given observations."""
    n = len(ratios)
    if n == 0:
        return MU0, SIGMA0
    sample_mean = statistics.fmean(ratios)
    mu = (PSEUDO_COUNT * MU0 + n * sample_mean) / (PSEUDO_COUNT + n)
    if n >= 2:
        sample_var = statistics.variance(ratios)
    else:
        sample_var = SIGMA0 ** 2
    # Shrink variance toward prior; add uncertainty in mu itself.
    var = ((PSEUDO_COUNT * SIGMA0 ** 2 + n * sample_var)
           / (PSEUDO_COUNT + n))
    predictive_var = var * (1.0 + 1.0 / (PSEUDO_COUNT + n))
    return mu, math.sqrt(predictive_var)


def predict(median: float, task_class: str, history: list[dict]) -> dict:
    """Adjusted median + 80% interval for a raw median estimate."""
    if median <= 0:
        raise ValueError("median must be positive")
    ratios = log_ratios(history, task_class)
    mu, sigma = posterior(ratios)
    adjusted = median * math.exp(mu)
    return {
        "class": task_class,
        "raw_median": median,
        "adjusted_median": round(adjusted, 2),
        "interval_80": [round(adjusted * math.exp(-Z80 * sigma), 2),
                        round(adjusted * math.exp(Z80 * sigma), 2)],
        "multiplier": round(math.exp(mu), 4),
        "sigma": round(sigma, 4),
        "n_history": len(ratios),
    }


def record(task_class: str, predicted: float, actual: float,
           history_path: str) -> dict:
    if predicted <= 0 or actual <= 0:
        raise ValueError("predicted and actual must be positive")
    history = load_history(history_path)
    entry = {"class": task_class, "predicted": predicted,
             "actual": actual, "ts": int(time.time())}
    history.append(entry)
    save_history(history_path, history)
    return entry


def stats(history: list[dict]) -> dict:
    by_class: dict[str, list[float]] = {}
    for row in history:
        cls = row.get("class")
        if isinstance(cls, str):
            by_class.setdefault(cls, [])
    result = {}
    for cls in sorted(by_class):
        ratios = log_ratios(history, cls)
        mu, sigma = posterior(ratios)
        result[cls] = {
            "n": len(ratios),
            "median_ratio": round(math.exp(statistics.median(ratios)), 4)
            if ratios else None,
            "posterior_multiplier": round(math.exp(mu), 4),
            "sigma": round(sigma, 4),
        }
    return {"total": len(history), "classes": result}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("predict", help="adjusted median + 80%% interval")
    p.add_argument("--median", type=float, required=True)
    p.add_argument("--class", dest="task_class", required=True)
    p.add_argument("--history", default="history.json")

    r = sub.add_parser("record", help="append an actual to history")
    r.add_argument("--class", dest="task_class", required=True)
    r.add_argument("--predicted", type=float, required=True)
    r.add_argument("--actual", type=float, required=True)
    r.add_argument("--history", default="history.json")

    s = sub.add_parser("stats", help="per-class calibration summary")
    s.add_argument("--history", default="history.json")

    args = parser.parse_args(argv)
    try:
        if args.command == "predict":
            out = predict(args.median, args.task_class,
                          load_history(args.history))
        elif args.command == "record":
            out = record(args.task_class, args.predicted, args.actual,
                         args.history)
        else:
            out = stats(load_history(args.history))
    except (ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
