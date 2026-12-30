#!/usr/bin/env python3
"""Check every Markdown link in a file with curl. Standard library only.

Usage: python3 scripts/check_links.py README.md [--timeout 20]

Exit code 0 if every link returns HTTP 200, 1 otherwise.
Some sites block automated requests (403/429); review those manually.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import re
import subprocess
import sys
from urllib.parse import urlparse

LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
AFFILIATE_MARKERS = ("utm_", "ref=", "aff=", "affid", "referral", "partner=", "tag=", "via=")


def extract_links(text: str) -> list[str]:
    return [m.group(1) for m in LINK_RE.finditer(text)]


def external_links(links: list[str]) -> list[str]:
    seen, out = set(), []
    for link in links:
        if link.startswith(("http://", "https://")) and link not in seen:
            seen.add(link)
            out.append(link)
    return out


def suspicious(link: str) -> list[str]:
    query = urlparse(link).query.lower()
    return [m for m in AFFILIATE_MARKERS if m in query]


def check(url: str, timeout: int = 20) -> tuple[str, str]:
    proc = subprocess.run(
        ["curl", "-sS", "-L", "-o", "/dev/null", "--max-time", str(timeout), "-A", UA, "-w", "%{http_code}", url],
        capture_output=True, text=True,
    )
    return url, proc.stdout.strip() or "000"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Check Markdown links with curl.")
    p.add_argument("file")
    p.add_argument("--timeout", type=int, default=20)
    args = p.parse_args(argv)
    with open(args.file, encoding="utf-8") as fh:
        links = external_links(extract_links(fh.read()))
    bad = 0
    with concurrent.futures.ThreadPoolExecutor(12) as pool:
        results = list(pool.map(lambda u: check(u, args.timeout), links))
    for url, status in results:
        flag = "" if status == "200" else "  <-- check manually"
        if status != "200":
            bad += 1
        marks = suspicious(url)
        if marks:
            flag += "  <-- tracking/affiliate parameter: " + ",".join(marks)
            bad += 1
        print(f"{status}  {url}{flag}")
    print(f"\n{len(links)} links checked, {bad} need attention")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
