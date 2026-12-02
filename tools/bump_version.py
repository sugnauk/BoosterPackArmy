#!/usr/bin/env python3
"""Bump the game's version (the VERSION file) for an update.

The patch number counts every update: 0.0.1, 0.0.2, ... 0.0.100, then the minor goes up and the patch restarts:
0.1.0, 0.1.1, ... 0.1.100, 0.2.0. Every commit pushed to develop or main bumps it once (see CLAUDE.md).

Usage:
  python3 tools/bump_version.py           bump VERSION and print the new version
  python3 tools/bump_version.py --check   exit 1 if VERSION isn't MAJOR.MINOR.PATCH with PATCH <= 100
  python3 tools/bump_version.py --next X  print the version after X (no file change)
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "VERSION")
MAX_PATCH = 100


def parse(v):
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", v.strip())
    if not m:
        raise ValueError("version must be MAJOR.MINOR.PATCH, got %r" % v)
    ma, mi, pa = (int(x) for x in m.groups())
    if pa > MAX_PATCH:
        raise ValueError("patch %d is over %d" % (pa, MAX_PATCH))
    return ma, mi, pa


def bump(v):
    ma, mi, pa = parse(v)
    if pa >= MAX_PATCH:
        return "%d.%d.0" % (ma, mi + 1)
    return "%d.%d.%d" % (ma, mi, pa + 1)


def main(argv):
    if len(argv) > 2 and argv[1] == "--next":
        print(bump(argv[2]))
        return 0
    cur = open(PATH).read().strip()
    if len(argv) > 1 and argv[1] == "--check":
        try:
            parse(cur)
        except ValueError as e:
            print("VERSION invalid:", e)
            return 1
        print(cur)
        return 0
    new = bump(cur)
    with open(PATH, "w") as f:
        f.write(new + "\n")
    print(new)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
