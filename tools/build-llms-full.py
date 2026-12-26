#!/usr/bin/env python3
"""Regenerate llms-full.txt from llms.txt + the plain text of every page in sitemap.xml.

Same contract as the KaidoPlan site: llms.txt is the summary an answer engine reads
first; llms-full.txt carries what the pages actually say, so a retriever that wants
specifics does not have to guess from HTML.

Usage:
  python3 tools/build-llms-full.py        # write llms-full.txt
  python3 tools/build-llms-full.py --check # exit 1 if llms-full.txt is stale
"""
from __future__ import annotations

import re
import sys
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://bitcoffer.cygnusyang.top"


def local_path(url: str) -> Path | None:
    if not url.startswith(BASE):
        return None
    rel = url[len(BASE):].lstrip("/")
    if not rel:
        return ROOT / "index.html"
    cand = ROOT / rel
    if rel.endswith("/") or cand.is_dir():
        cand = cand / "index.html"
    elif not cand.suffix:
        cand = cand.with_suffix(".html")
    return cand if cand.is_file() else None


def page_text(src: str) -> str:
    if "<main" in src:
        src = src[src.index("<main"): src.index("</main>") + len("</main>")]
    elif "<body" in src:
        src = src[src.index("<body"): src.index("</body>") + len("</body>")]
    src = re.sub(r"<(script|style|noscript|svg)\b.*?</\1>", "", src, flags=re.S | re.I)
    src = re.sub(r"<!--.*?-->", "", src, flags=re.S)
    src = re.sub(r"<(br|/p|/div|/li|/h[1-6]|/tr|/td|/th|/section|/article)\b[^>]*>", "\n", src, flags=re.I)
    src = re.sub(r"<[^>]+>", " ", src)
    src = unescape(src)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in src.splitlines()]
    text = "\n".join(ln for ln in lines if ln)
    return re.sub(r"\n{2,}", "\n", text)


def build() -> str:
    head = (ROOT / "llms.txt").read_text(encoding="utf-8").strip()
    urls = re.findall(r"<loc>([^<]+)</loc>", (ROOT / "sitemap.xml").read_text(encoding="utf-8"))
    out = [head, "", "---", "",
           "# Full text of bitcoffer.cygnusyang.top", "",
           "Every page listed in sitemap.xml, as plain text. The summary above is the "
           "starting point; this file is what the pages actually say.", ""]
    for url in urls:
        path = local_path(url)
        if path is None:
            print(f"  ! sitemap url has no local file, skipped: {url}", file=sys.stderr)
            continue
        body = page_text(path.read_text(encoding="utf-8"))
        if not body:
            print(f"  ! no text extracted: {url}", file=sys.stderr)
            continue
        out += [f"## {url}", "", body, "", "---", ""]
    return "\n".join(out).rstrip() + "\n"


def main() -> int:
    content = build()
    target = ROOT / "llms-full.txt"
    if "--check" in sys.argv:
        if not target.is_file() or target.read_text(encoding="utf-8") != content:
            print("llms-full.txt is stale: run python3 tools/build-llms-full.py", file=sys.stderr)
            return 1
        print("llms-full.txt is up to date")
        return 0
    target.write_text(content, encoding="utf-8")
    print(f"wrote llms-full.txt ({len(content.encode()):,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
