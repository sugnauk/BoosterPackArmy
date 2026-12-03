#!/usr/bin/env python3
"""Finish a web export: install the content-hashed service worker and report the download sizes.

Usage: python3 tools/web_build/finish_web.py build/web [--engine slim|stock]

Run after `godot --headless --export-release "Web" build/web/index.html` (CI does, in .github/workflows/pages.yml).
- Replaces <name>.service.worker.js with tools/web_build/service_worker.js, filled in from the stock one the export
  wrote (its file lists, offline page and cross-origin setting) plus the SHA-256 of every file it caches, so a player's
  cache keeps each file until its bytes change instead of starting over on every export.
- Prints each file's size raw and gzipped (GitHub Pages serves gzip) and, under CI, adds the table to the job summary.
"""
import argparse
import gzip
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


def sw_value(text, const):
    m = re.search(r"const %s = (.*?);\n" % const, text)
    if not m:
        sys.exit("finish_web: %s not found in the exported service worker" % const)
    return m.group(1)


def install_service_worker(out):
    sws = [f for f in os.listdir(out) if f.endswith(".service.worker.js")]
    if len(sws) != 1:
        sys.exit("finish_web: expected one *.service.worker.js in %s, found %s" % (out, sws))
    sw_path = os.path.join(out, sws[0])
    stock = open(sw_path, encoding="utf-8").read()
    if "const HASHES" in stock:
        print("finish_web: service worker already installed")
        return
    precache = json.loads(sw_value(stock, "CACHED_FILES"))
    heavy = json.loads(sw_value(stock, "CACHEABLE_FILES"))
    offline = json.loads(sw_value(stock, "OFFLINE_URL").replace("'", '"'))
    coi = sw_value(stock, "ENSURE_CROSSORIGIN_ISOLATION_HEADERS")
    prefix = json.loads(sw_value(stock, "CACHE_PREFIX").replace("'", '"'))
    hashes = {}
    for f in precache + heavy:
        with open(os.path.join(out, f), "rb") as fh:
            hashes[f] = hashlib.sha256(fh.read()).hexdigest()[:16]
    version = open(os.path.join(ROOT, "VERSION")).read().strip()
    t = open(os.path.join(HERE, "service_worker.js"), encoding="utf-8").read()
    for k, v in {"%%VERSION%%": version, "%%CACHE_NAME%%": prefix + "hashed", "%%OLD_PREFIX%%": prefix,
                 "%%OFFLINE_PAGE%%": offline, "%%COI%%": coi, "%%PRECACHE%%": json.dumps(precache),
                 "%%HASHES%%": json.dumps(hashes, indent=1)}.items():
        t = t.replace(k, v)
    with open(sw_path, "w", encoding="utf-8") as fh:
        fh.write(t)
    print("finish_web: %s caches %d files by content hash" % (sws[0], len(hashes)))


def sizes(out, engine):
    rows, tot, totgz = [], 0, 0
    for f in sorted(os.listdir(out)):
        b = open(os.path.join(out, f), "rb").read()
        gz = len(gzip.compress(b, 6))
        tot += len(b)
        totgz += gz
        rows.append((f, len(b), gz))
    mb = lambda n: "%.2f MB" % (n / 1e6) if n >= 1e5 else "%.1f KB" % (n / 1e3)
    lines = ["### Web build (%s engine template)" % engine, "", "| file | size | gzip |", "|---|---:|---:|"]
    for f, n, g in sorted(rows, key=lambda r: -r[1]):
        lines.append("| %s | %s | %s |" % (f, mb(n), mb(g)))
    lines.append("| **total** | **%s** | **%s** |" % (mb(tot), mb(totgz)))
    text = "\n".join(lines) + "\n"
    print(text)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--engine", default="stock")
    a = ap.parse_args()
    install_service_worker(a.out)
    sizes(a.out, a.engine)


if __name__ == "__main__":
    main()
