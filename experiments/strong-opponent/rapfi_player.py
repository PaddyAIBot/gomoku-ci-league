#!/usr/bin/env python3
"""Bridge arena's line protocol to Rapfi's Gomocup protocol.

The adapter is intentionally kept under experiments/ and never modifies the
competition entries. Rapfi is launched once per game and receives the complete
opening position before thinking.
"""
from __future__ import annotations
import os
import re
import subprocess
import sys
import threading
import traceback

DEBUG_LOG = os.environ.get("RAPFI_DEBUG_LOG", "/tmp/rapfi_adapter.log")

def debug(message: str) -> None:
    try:
        with open(DEBUG_LOG, "a", encoding="utf-8") as fh:
            fh.write(message + "\n")
    except OSError:
        pass

# arena.local copies this source into a temporary directory before execution,
# so __file__ is not a stable location for the separately built engine.
ENGINE = os.environ.get(
    "RAPFI_ENGINE",
    "/workspace/gomoku-ci-league/experiments/strong-opponent/rapfi-src/Rapfi/build/pbrain-rapfi",
)
# This is a local baseline, not the competition's 1-second gate.
TURN_MS = os.environ.get("RAPFI_TURN_MS", "5000")

class Rapfi:
    def __init__(self, size: int, rule: str):
        if not os.path.isfile(ENGINE):
            raise RuntimeError("Rapfi executable not found: " + ENGINE)
        self.p = subprocess.Popen(
            [ENGINE], cwd=os.path.dirname(ENGINE),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, bufsize=1,
        )
        self.size = size
        self.rule = rule
        self.send("INFO RULE " + ("4" if rule == "renju" else "0"))
        self.send("INFO TIMEOUT_TURN " + TURN_MS)
        self.send("INFO MAX_MEMORY 1073741824")
        self.send("START " + str(size))

    def send(self, line: str) -> None:
        debug(f"SEND {line}")
        assert self.p.stdin is not None
        self.p.stdin.write(line + "\n")
        self.p.stdin.flush()

    def read_move(self) -> tuple[int, int]:
        assert self.p.stdout is not None
        while True:
            line = self.p.stdout.readline()
            if not line:
                raise RuntimeError("Rapfi exited while waiting for a move")
            line = line.strip()
            m = re.search(r"(-?\d+)\s*,\s*(-?\d+)", line)
            if m:
                x, y = int(m.group(1)), int(m.group(2))
                if 0 <= x < self.size and 0 <= y < self.size:
                    return x, y
            if line == "SWAP":
                raise RuntimeError("Rapfi requested unsupported swap")

    def board(self, moves: list[tuple[int, int, int]]) -> tuple[int, int]:
        # BOARD rebuilds the complete position and makes Rapfi think.  This is
        # deliberately slower than TURN but removes color/state ambiguity.
        self.send("BOARD")
        for x, y, color in moves:
            self.send(f"{x},{y},{color}")
        self.send("DONE")
        return self.read_move()

    def close(self) -> None:
        try:
            self.send("END")
        except Exception:
            pass
        try:
            self.p.kill()
            self.p.wait(timeout=2)
        except Exception:
            pass

def main() -> None:
    header = sys.stdin.readline().split()
    if len(header) != 4 or header[0] != "start":
        return
    try:
        side = 1 if header[1] == "black" else 2
        size = int(header[2])
    except ValueError:
        return
    rule = header[3]
    opening_line = sys.stdin.readline().split()
    if not opening_line or opening_line[0] != "opening":
        return
    nums = [int(v) for v in opening_line[1:]]
    moves: list[tuple[int, int, int]] = []
    for i in range(0, len(nums) - 1, 2):
        # Rapfi's BOARD protocol is relative to the engine: SELF=1, OPPO=2.
        actual = 1 if (i // 2) % 2 == 0 else 2
        moves.append((nums[i], nums[i + 1], 1 if actual == side else 2))
    engine = None
    try:
        engine = Rapfi(size, rule)
        # Both sides receive one input per turn, including the first turn.
        line = sys.stdin.readline().split()
        if not line:
            return
        x, y = map(int, line)
        if (x, y) != (-1, -1):
            moves.append((x, y, 2))
        engine_move = engine.board(moves)
        moves.append((engine_move[0], engine_move[1], 1))
        while True:
            print(f"{engine_move[0]} {engine_move[1]}", flush=True)
            line = sys.stdin.readline().split()
            if not line:
                return
            x, y = int(line[0]), int(line[1])
            if x < 0:
                return
            moves.append((x, y, 2))
            # Rebuild the full position every turn.  This is slower than TURN,
            # but avoids any incremental-state ambiguity in the Gomocup engine.
            engine_move = engine.board(moves)
            moves.append((engine_move[0], engine_move[1], 1))
    finally:
        if engine is not None:
            engine.close()

if __name__ == "__main__":
    main()
