"""Check that no link of the readable lists (*.md) is lost in the feeds (*.json).

Run from anywhere: python tools/check_links.py
Ends with an error, naming each lost link, when there is one.
Links under a "Sources" heading are left out on purpose: they are only the
pages used to check facts. So are those in tools/links-left-out.txt.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LISTS = {
    "digest.md": "ai-weekly.json",
    "syllabus.md": "ai-syllabus.json",
    "social-thought-map.md": "social-thought.json",
    "social-thought-digests.md": "social-thought.json",
}
LINK = re.compile(r"\]\((https?://[^\s()]*(?:\([^\s()]*\)[^\s()]*)*)\)")


def addresses(value):
    """Every address a reader can tap in the feed: not those in plain text."""
    if isinstance(value, dict):
        for key, inner in value.items():
            if key in ("url", "external_url") and isinstance(inner, str):
                yield inner
            else:
                yield from addresses(inner)
    elif isinstance(value, list):
        for inner in value:
            yield from addresses(inner)


def links(text):
    """(heading, address) of each link, but for those under "Sources"."""
    heading, skip = "", 0
    for line in text.splitlines():
        if mark := re.match(r"(#+)\s+(.*)", line):
            level, heading = len(mark[1]), mark[2].strip()
            if skip and level <= skip:
                skip = 0
            if not skip and heading.lower() == "sources":
                skip = level
        if not skip:
            for address in LINK.findall(line):
                yield heading, address


def main():
    left_out = {
        line.strip()
        for line in (ROOT / "tools/links-left-out.txt").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    }
    lost = total = 0
    for page, feed in LISTS.items():
        there = set(addresses(json.loads((ROOT / feed).read_text(encoding="utf-8"))["items"]))
        seen = set()
        for heading, address in links((ROOT / page).read_text(encoding="utf-8")):
            if address in seen or address in left_out:
                continue
            seen.add(address)
            total += 1
            if address not in there:
                lost += 1
                print(f"LOST  {page} ({heading}): {address} is not in {feed}")
    print(f"{total} links checked, {lost} lost.")
    return 1 if lost or not total else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
