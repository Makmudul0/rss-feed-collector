#!/usr/bin/env python3
"""Collect items from a list of RSS / Atom feeds into one csv.

Usage:
    python3 collect.py feeds.txt -o out.csv
    python3 collect.py feeds.txt --keyword python --keyword scraping
"""
import argparse
import csv
import html
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

ATOM = "{http://www.w3.org/2005/Atom}"


def fetch(url, tries=3):
    # some feeds drop the first connection, retry a couple times
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "rss-feed-collector/1.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.read()
        except Exception as e:
            last = e
            time.sleep(2 * (i + 1))
    raise last


def text(el, tag):
    child = el.find(tag)
    if child is None or child.text is None:
        return ""
    # summaries often contain html tags, strip them for csv
    cleaned = re.sub(r"<[^>]+>", " ", child.text)
    return " ".join(html.unescape(cleaned).split())


def parse_date(raw):
    # rss uses rfc822 dates, atom uses isoformat. keep raw if both fail
    if not raw:
        return ""
    try:
        return parsedate_to_datetime(raw).isoformat()
    except (TypeError, ValueError):
        return raw


def parse_feed(data, source):
    root = ET.fromstring(data)
    items = []

    # rss 2.0
    for item in root.iter("item"):
        items.append({
            "source": source,
            "title": text(item, "title"),
            "link": text(item, "link"),
            "published": parse_date(text(item, "pubDate")),
            "summary": text(item, "description"),
        })

    # atom
    for entry in root.iter(ATOM + "entry"):
        link = ""
        for lnk in entry.findall(ATOM + "link"):
            if lnk.get("rel") in (None, "alternate"):
                link = lnk.get("href", "")
                break
        items.append({
            "source": source,
            "title": text(entry, ATOM + "title"),
            "link": link,
            "published": parse_date(text(entry, ATOM + "updated")),
            "summary": text(entry, ATOM + "summary"),
        })

    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("feeds", help="text file, one feed url per line")
    ap.add_argument("-o", "--out", default="out.csv")
    ap.add_argument("--keyword", action="append", default=[],
                    help="only keep items matching this word (repeatable)")
    args = ap.parse_args()

    with open(args.feeds) as f:
        urls = [line.strip() for line in f if line.strip() and not line.startswith("#")]

    all_items = []
    for url in urls:
        try:
            items = parse_feed(fetch(url), url)
        except Exception as e:
            print(f"skip {url}: {e}", file=sys.stderr)
            continue
        print(f"{url}: {len(items)} items")
        all_items.extend(items)

    # dedupe by link, first one wins
    seen = set()
    rows = []
    for it in all_items:
        key = it["link"] or it["title"]
        if key in seen:
            continue
        seen.add(key)
        rows.append(it)

    if args.keyword:
        words = [w.lower() for w in args.keyword]
        rows = [r for r in rows
                if any(w in (r["title"] + " " + r["summary"]).lower() for w in words)]

    rows.sort(key=lambda r: r["published"], reverse=True)

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["source", "title", "link", "published", "summary"])
        w.writeheader()
        w.writerows(rows)

    print(f"wrote {len(rows)} rows to {args.out}")


if __name__ == "__main__":
    main()
