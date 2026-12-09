#!/usr/bin/env python3
"""Long-budget local baseline runner for the Rapfi experiment.

This intentionally lives under experiments/: it changes only the local
referee constants in memory and never changes the competition gate.
"""
from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

# Allow direct execution from this experiment directory.
REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

import arena.referee as referee
from arena.referee import play_series, summarise
from arena.sandbox import PlayerSource, Sandbox
from arena.variants import VARIANTS


def load(path: Path) -> PlayerSource:
    return PlayerSource(path.parent.name or path.stem, path.read_text("utf-8"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("first", type=Path)
    ap.add_argument("second", type=Path)
    ap.add_argument("--games", type=int, default=2)
    ap.add_argument("--seed", type=int, default=20280215)
    ap.add_argument("--turn-ms", type=int, default=10000)
    ap.add_argument("--bank-ms", type=int, default=600000)
    ap.add_argument("--variant", choices=tuple(VARIANTS), default="main")
    args = ap.parse_args()

    # referee.py imports these as module globals; patch only this process.
    referee.STEP_TIMEOUT_MS = args.turn_ms
    referee.STARTUP_TIMEOUT_MS = max(args.turn_ms, 15000)
    referee.PLAYER_TIME_MS = args.bank_ms

    first, second = load(args.first), load(args.second)
    with Sandbox(mode="local") as sandbox:
        results = play_series(
            first, second, sandbox, max(1, args.games),
            random.Random(args.seed), VARIANTS[args.variant]
        )
    score, wins, losses = summarise(results)
    draws = len(results) - wins - losses
    print(f"{len(results)} games, challenger = {first.label}")
    for r in results:
        opening = " ".join(f"{m.x},{m.y}" for m in r.opening) or "none"
        print(f"{r.black} (B) vs {r.white} (W) -> {r.winner or 'draw'} "
              f"[{r.reason}] {len(r.opening)+len(r.moves)} stones, "
              f"{r.duration_ms} ms, opening {opening}")
    print(f"score {score:.1f}/{len(results)} (W {wins} / D {draws} / L {losses})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
