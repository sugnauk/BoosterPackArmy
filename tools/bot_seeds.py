#!/usr/bin/env python3
"""Early-game difficulty across seeds and skill levels (#63): the battle bots (tests/deck_battle.gd) on many run seeds.

Each seed runs the careful, greedy and novice bots as quick battles (the same ticks as the full battle), in parallel,
and appends one JSON line per bot to the output file. Then the figures are summed up per strategy: real victories
only (a timeout is a draw), the first stage not won, casualties, gold and final strength.

Usage:
  python3 tools/bot_seeds.py [--seeds 1-20] [--waves 15] [--jobs 4] [--strats careful,greedy,novice] [--out FILE]
  python3 tools/bot_seeds.py --summary FILE     sum up an existing results file
"""
import argparse
import json
import os
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def seeds_of(spec):
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out


def run_seed(seed, args):
    env = dict(os.environ, BOT_QUICK="1", BOT_SEED=str(seed), BOT_WAVES=str(args.waves), BOT_STRATS=args.strats,
               BOT_JSON=os.path.abspath(args.out), BOT_TAG="_seed%d" % seed)
    log = os.path.join(os.path.dirname(os.path.abspath(args.out)), "bot_seed_%d.log" % seed)
    with open(log, "w") as f:
        rc = subprocess.call([args.godot, "--headless", "--path", ROOT, "res://tests/deck_battle.tscn"], env=env,
                             stdout=f, stderr=subprocess.STDOUT, timeout=3600)
    return seed, rc


def summary(path):
    rows = [json.loads(l) for l in open(path) if l.strip()]
    by = {}
    for r in rows:
        by.setdefault(r["strat"], []).append(r)
    print("strategy  runs  wins(med/min/max)  draws  losses  all-won  first-loss stages (median)  lost(med)  gold(med)  troops(med)  power(med)")
    for st, rs in sorted(by.items()):
        w = [r["wins"] for r in rs]
        fl = sorted(r["first_loss"] for r in rs if r["first_loss"] >= 0)
        allw = sum(1 for r in rs if r["first_loss"] < 0)
        print("%-8s  %4d  %5.1f/%d/%d  %6d  %6d  %4d/%-4d  %-26s  %8.0f  %8.0f  %10.0f  %9.0f" % (
            st, len(rs), statistics.median(w), min(w), max(w), sum(r["draws"] for r in rs), sum(r["losses"] for r in rs),
            allw, len(rs), (str(fl[:8]) + ("..." if len(fl) > 8 else "")) + (" (%.0f)" % statistics.median(fl) if fl else ""),
            statistics.median([r["lost"] for r in rs]), statistics.median([r["gold_earned"] for r in rs]),
            statistics.median([r["troops"] for r in rs]), statistics.median([r.get("power", 0) for r in rs])))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="1-10")
    ap.add_argument("--waves", type=int, default=15)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--strats", default="careful,greedy,novice")
    ap.add_argument("--out", default="bot_seeds.jsonl")
    ap.add_argument("--godot", default="godot")
    ap.add_argument("--summary")
    args = ap.parse_args()
    if args.summary:
        summary(args.summary)
        return 0
    with ThreadPoolExecutor(args.jobs) as ex:
        for seed, rc in ex.map(lambda s: run_seed(s, args), seeds_of(args.seeds)):
            print("seed %d: %s" % (seed, "ok" if rc == 0 else "exit %d" % rc), flush=True)
    summary(args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
