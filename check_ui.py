#!/usr/bin/env python3
"""check_ui.py — catch the UI mistakes Android Lint cannot see.

Android Lint covers tap targets, content descriptions and hardcoded text inside a
Gradle build. This covers what it misses, and it runs without a build:

  * a colour typed as #RRGGBB in a layout instead of a token reference
  * a size written in dp where a @dimen token belongs
  * an ImageView with no contentDescription and no tools:ignore
  * a textSize in sp typed by hand

    python check_ui.py app/src/main/res            # one module
    python check_ui.py --json app/src/main/res     # machine readable
    python check_ui.py --strict app/src/main/res   # warnings become failures

Exit: 0 clean (or warnings only) · 1 violations · 2 bad arguments
"""
import argparse
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

ANDROID = "{http://schemas.android.com/apk/res/android}"
TOOLS = "{http://schemas.android.com/tools}"

HEX = re.compile(r"^#[0-9A-Fa-f]{3,8}$")
DP = re.compile(r"^\d+(\.\d+)?dp$")


def check_layout(path: Path):
    out = []
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as e:
        out.append((path, "error", f"cannot parse: {e}"))
        return out

    for el in root.iter():
        tag = el.tag.split("}")[-1]
        attrs = el.attrib
        line = ""

        # 1. a hand-typed colour anywhere in a layout
        for name, value in attrs.items():
            if HEX.match(value.strip()):
                out.append((path, "hex", f"{tag} {name.split('}')[-1]}={value} "
                                          f"— use a @color/nj_* token"))
            # 2. a hand-typed size where a token exists
            if name.endswith("padding") or name.endswith("Margin"):
                if DP.match(value.strip()):
                    out.append((path, "dimen", f"{tag} {name.split('}')[-1]}={value} "
                                               f"— use a @dimen/nj_space_* token"))

        # 3. an image nobody can name
        if tag in ("ImageView", "ImageButton"):
            has_desc = ANDROID + "contentDescription" in attrs
            decorative = attrs.get(ANDROID + "importantForAccessibility") == "no"
            ignored = attrs.get(TOOLS + "ignore") or ""
            if not has_desc and not decorative and "ContentDescription" not in ignored:
                out.append((path, "a11y", f"{tag} id={attrs.get(ANDROID + 'id', '?')} "
                                          f"— add android:contentDescription"))

        # 4. a text size typed by hand
        if tag == "TextView":
            ts = attrs.get(ANDROID + "textSize", "")
            if ts.endswith("sp") and not ts.startswith("@"):
                out.append((path, "type", f"TextView textSize={ts} "
                                          f"— use a @dimen/nj_text_* token"))
    return out


JAVA_HEX = re.compile(r"0x[Ff]{2}[0-9A-Fa-f]{6}\b|Color\.parseColor\(\s*\"#")
JAVA_TEXT = re.compile(r"setTextSize\(\s*TypedValue\.COMPLEX_UNIT_(?:SP|DIP)\s*,\s*(\d+(?:\.\d+)?)f?\s*\)")
JAVA_PAD = re.compile(r"setPadding(?:Relative)?\(\s*(\d+)\s*,")
JAVA_DP = re.compile(r"\bdp\(\s*(\d+)\s*\)")


def check_java(path: Path):
    """Most Nijatva apps build their UI in Java, so the layout checks alone would
    report a clean bill of health for an app that hardcodes its whole palette."""
    out = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return out
    for i, line in enumerate(text.splitlines(), 1):
        if JAVA_HEX.search(line):
            out.append((path, "hex", f"line {i}: hand-typed colour — use a token or @color/nj_*"))
        m = JAVA_TEXT.search(line)
        if m:
            out.append((path, "type", f"line {i}: text size {m.group(1)}sp typed by hand — use nj_text_*"))
        if JAVA_PAD.search(line) and JAVA_DP.search(line):
            out.append((path, "dimen", f"line {i}: padding from a literal dp — use nj_space_*"))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Nijatva UI token check")
    ap.add_argument("res", type=Path, help="path to app/src/main/res")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="treat warnings as failures")
    ap.add_argument("--src", type=Path, help="also scan this source tree (java/kt)")
    args = ap.parse_args()

    if not args.res.is_dir():
        print(f"not a folder: {args.res}", file=sys.stderr)
        return 2

    files = sorted(args.res.rglob("layout*/*.xml")) + sorted(args.res.rglob("menu/*.xml"))
    findings = []
    for f in files:
        findings += check_layout(f)

    src_files = []
    if args.src and args.src.is_dir():
        src_files = sorted(args.src.rglob("*.java")) + sorted(args.src.rglob("*.kt"))
        for f in src_files:
            findings += check_java(f)

    hard = [f for f in findings if f[1] in ("hex", "a11y", "error")]
    soft = [f for f in findings if f[1] in ("dimen", "type")]

    if args.json:
        print(json.dumps({
            "files": len(files) + len(src_files),
            "errors": [{"file": str(p), "kind": k, "detail": d} for p, k, d in hard],
            "warnings": [{"file": str(p), "kind": k, "detail": d} for p, k, d in soft],
        }, indent=2))
    else:
        for p, kind, detail in hard + soft:
            mark = "FAIL" if kind in ("hex", "a11y", "error") else "WARN"
            print(f"{mark} {p}: {detail}")
        print(f"\n{len(files)} layout file(s) · {len(src_files)} source file(s) "
              f"· {len(hard)} error(s) · {len(soft)} warning(s)")

    if hard or (args.strict and soft):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
