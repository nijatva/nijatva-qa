#!/usr/bin/env python3
"""njqa crash — group crash reports locally, the way a crash dashboard would.

Reads the text files Nijatva apps write (crash-*.txt) or any plain stack trace,
and answers three questions without a server:

  * how many distinct crashes are there
  * which one is new (first seen) and which is spreading (count)
  * which build and device each one came from

    python njqa_crash.py reports/
    python njqa_crash.py reports/ --json > crashes.json
    python njqa_crash.py reports/ --min 3        # only crashes seen 3+ times

Exit codes: 0 read something · 1 nothing readable · 2 bad arguments
"""
import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

# set by --strict; one frame is the stable default
STRICT_DEPTH = [1]

FIELDS = {
    "app": re.compile(r"^app\s+(.+)$", re.M),
    "android": re.compile(r"^android\s+(.+)$", re.M),
    "device": re.compile(r"^device\s+(.+)$", re.M),
    "when": re.compile(r"^when\s+(.+)$", re.M),
    "type": re.compile(r"^type\s+(.+)$", re.M),
}
STACK_HEAD = re.compile(r"^--- stack ---\s*$", re.M)
FRAME = re.compile(r"^\s+at\s+([\w.$]+)\.([\w$<>]+)\(([^)]*)\)\s*$", re.M)
EXCEPTION = re.compile(r"^([\w.$]+(?:Exception|Error|Throwable)[^\n]*)$", re.M)
# com.nijatva.vault.VaultCrypto.master(VaultCrypto.java:88)  ->  keep class+method
NORMAL = re.compile(r"^(?:.*?\.)?([\w$]+)\.([\w$<>]+)\(.*\)$")


def parse(path: Path):
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None

    info = {k: (m.group(1).strip() if (m := p.search(text)) else "") for k, p in FIELDS.items()}

    # the stack section if the file has one, otherwise the whole file
    m = STACK_HEAD.search(text)
    stack = text[m.end():] if m else text
    if "--- last" in stack:
        stack = stack.split("--- last", 1)[0]

    frames = [f"{c}.{fn}" for c, fn, _ in FRAME.findall(stack)]
    exc = EXCEPTION.search(stack)

    if not frames:
        return None

    # Fingerprint: exception type + the top frame only.
    #
    # Line numbers are already dropped (the regex keeps class.method). The depth
    # of a stack varies with build and inlining, so using more than one frame
    # splits one bug into several rows — exactly the thing this tool exists to
    # prevent. --strict asks for the top five frames instead.
    head = (exc.group(1).split(":")[0] if exc else "unknown")
    depth = STRICT_DEPTH[0] if STRICT_DEPTH else 1
    basis = head + "|" + "|".join(frames[:depth])
    fp = hashlib.sha1(basis.encode("utf-8")).hexdigest()[:8]

    return {
        "file": path.name,
        "fingerprint": fp,
        "exception": head,
        "top_frame": frames[0],
        "frames": frames[:8],
        "app": info["app"],
        "android": info["android"],
        "device": info["device"],
        "when": info["when"],
        "type": info["type"] or "crash",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="group Nijatva crash reports")
    ap.add_argument("folder", type=Path)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--min", type=int, default=1, help="only groups seen this many times")
    ap.add_argument("--strict", action="store_true",
                    help="group on the top five frames instead of the top one")
    args = ap.parse_args()
    if args.strict:
        STRICT_DEPTH[0] = 5

    if not args.folder.is_dir():
        print(f"not a folder: {args.folder}", file=sys.stderr)
        return 2

    files = sorted(p for p in args.folder.rglob("*")
                   if p.is_file() and p.suffix.lower() in (".txt", ".log", ".crash"))
    parsed = [r for r in (parse(p) for p in files) if r]
    if not parsed:
        print(f"no readable crash reports in {args.folder} "
              f"({len(files)} file(s) looked at)", file=sys.stderr)
        return 1

    groups = defaultdict(list)
    for r in parsed:
        groups[r["fingerprint"]].append(r)

    rows = []
    for fp, items in groups.items():
        if len(items) < args.min:
            continue
        times = sorted(i["when"] for i in items if i["when"])
        rows.append({
            "fingerprint": fp,
            "count": len(items),
            "exception": items[0]["exception"],
            "top_frame": items[0]["top_frame"],
            "apps": sorted({i["app"].split()[0] for i in items if i["app"]}),
            "devices": sorted({i["device"] for i in items if i["device"]}),
            "first_seen": times[0] if times else "",
            "last_seen": times[-1] if times else "",
            "frames": items[0]["frames"],
        })
    rows.sort(key=lambda r: (-r["count"], r["fingerprint"]))

    if args.json:
        print(json.dumps({"reports": len(parsed), "groups": rows}, indent=2))
        return 0

    print(f"{len(parsed)} report(s), {len(rows)} distinct crash(es)\n")
    print(f"{'fp':9s} {'n':>3s}  {'first seen':16s}  {'last seen':16s}  {'top frame':44s} app")
    print("-" * 108)
    for r in rows:
        print(f"{r['fingerprint']:9s} {r['count']:3d}  "
              f"{(r['first_seen'][:16] or '-'):16s}  {(r['last_seen'][:16] or '-'):16s}  "
              f"{r['top_frame'][:44]:44s} {','.join(r['apps']) or '-'}")

    if rows:
        newest = rows[0]
        print(f"\nnewest / biggest: {newest['fingerprint']} — {newest['exception']}")
        print(f"  {newest['count']} report(s), {len(newest['devices'])} device(s)")
        for f in newest["frames"][:5]:
            print(f"    at {f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
