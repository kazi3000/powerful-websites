#!/usr/bin/env python3
"""Scrape the public Powerful Websites list and update sites.json.

Sources (public pages only, no login, no paywall bypass):
  * https://www.eeducationgroup.com/powerful-websites-you-should-know/
    - the public mirror of Matty McTech's series, Parts 1-262 in a
      Part | Website | Link | Description table. This is the primary
      source: mcstumble.com/powerful only shows its first 15 entries
      for free and puts the rest behind Premium, so it cannot supply
      the full list. The 15 McStumble entries already in sites.json
      (with their McStumble categories/descriptions) are preserved
      as-is and never overwritten by the mirror.

Behaviour (additive only, DevOps-safe):
  * CHECK first: fetch the mirror, parse its table, and refuse to
    touch sites.json unless at least MIN_ENTRIES valid entries were
    scraped (guards against the source being down or re-laid-out).
  * Merge by normalised URL, then by normalised name, so the same
    site is never added twice (e.g. Playretrogames is
    playretrogames.com on McStumble and playretrogames.online in
    the mirror - the McStumble URL wins).
  * Only ADD new entries. Existing entries are kept, with their
    part number filled in when it was missing. Nothing is deleted,
    so hand-added sites in sites.json survive a scrape.
  * VERIFY after: the written sites.json is re-read, must be valid
    JSON, must have no duplicate URLs/names, and every URL must
    start with http:// or https://.

Stdlib only (urllib + html.parser) so the GitHub Actions job needs
no pip install step.

Usage:
  python scripts/scrape.py [--output sites.json] [--min-entries 100]
  python scripts/scrape.py --mirror-file /tmp/mirror.html --output /tmp/out.json --min-entries 2
"""

import argparse
import html
import json
import re
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

MIRROR_URL = "https://www.eeducationgroup.com/powerful-websites-you-should-know/"
USER_AGENT = (
    "powerful-websites-scraper/1.0 "
    "(+https://github.com/kazi3000/powerful-websites)"
)
DEFAULT_MIN_ENTRIES = 100
DEFAULT_CATEGORY = "General"


class MirrorTableParser(HTMLParser):
    """Parse the mirror's Part | Website | Link | Description table."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_table = False
        self.in_row = False
        self.in_cell = False
        self.cell_text = ""
        self.cell_links = []
        self.current_row = []
        self.rows = []
        self.table_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.table_depth += 1
            self.in_table = True
        if not self.in_table:
            return
        if tag == "tr":
            self.in_row = True
            self.current_row = []
        elif tag in ("td", "th") and self.in_row:
            self.in_cell = True
            self.cell_text = ""
            self.cell_links = []
        elif tag == "a" and self.in_cell:
            href = dict(attrs).get("href", "")
            if href:
                self.cell_links.append(href)

    def handle_endtag(self, tag):
        if tag == "table":
            self.table_depth -= 1
            if self.table_depth <= 0:
                self.in_table = False
        if not self.in_table:
            return
        if tag in ("td", "th") and self.in_cell:
            self.in_cell = False
            self.current_row.append((self.cell_text.strip(), list(self.cell_links)))
        elif tag == "tr" and self.in_row:
            self.in_row = False
            if len(self.current_row) >= 4:
                self.rows.append(self.current_row)

    def handle_data(self, data):
        if self.in_cell:
            self.cell_text += data


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        if resp.status != 200:
            raise RuntimeError(f"GET {url} returned HTTP {resp.status}")
        return resp.read().decode("utf-8", errors="replace")


def normalise_url(url):
    """Lower-case host, drop www. and trailing slash, for dedupe only."""
    try:
        p = urlparse(url.strip())
        host = p.netloc.lower().removeprefix("www.")
        path = p.path.rstrip("/") or ""
        return f"{p.scheme.lower()}://{host}{path}"
    except Exception:
        return url.strip().lower()


def normalise_name(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def name_from_url(url):
    host = urlparse(url).netloc.lower().removeprefix("www.")
    stem = host.split(".")[0]
    return stem.replace("-", " ").title() or host


def parse_mirror(html_text):
    """Return a list of dicts: part, name, url, description."""
    parser = MirrorTableParser()
    parser.feed(html_text)
    entries = []
    last_part = None
    for cells in parser.rows:
        part_text, name_text, link_cell, desc_text = (
            cells[0][0],
            cells[1][0],
            cells[2],
            cells[3][0],
        )
        # Header row ("Part | Website | Link | Description") and blanks.
        if part_text.lower() == "part" or not link_cell[1]:
            continue
        m = re.search(r"\d+", part_text)
        if m:
            last_part = int(m.group())
        part = last_part
        description = html.unescape(desc_text).strip()
        # One row can bundle two sites (e.g. Part 36, Part 128).
        for link in link_cell[1]:
            if not link.startswith(("http://", "https://")):
                continue
            name = name_text.strip()
            if not name:
                name = name_from_url(link)
            entries.append(
                {
                    "part": part,
                    "name": name,
                    "url": link.strip(),
                    "description": description,
                }
            )
    return entries


def load_existing(path):
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"{path} is not a JSON list")
    return data


def merge(existing, scraped):
    by_url = {}
    by_name = {}
    for site in existing:
        by_url[normalise_url(site.get("url", ""))] = site
        by_name[normalise_name(site.get("name", ""))] = site
    added, kept = [], 0
    for entry in scraped:
        url_key = normalise_url(entry["url"])
        name_key = normalise_name(entry["name"])
        match = by_url.get(url_key) or by_name.get(name_key)
        if match is not None:
            kept += 1
            # Fill in the part number when it was missing; never
            # overwrite an existing name/url/description/category.
            if match.get("part") is None and entry.get("part") is not None:
                match["part"] = entry["part"]
            continue
        new_site = {
            "part": entry.get("part"),
            "name": entry["name"],
            "category": DEFAULT_CATEGORY,
            "description": entry["description"],
            "url": entry["url"],
        }
        existing.append(new_site)
        by_url[url_key] = new_site
        by_name[name_key] = new_site
        added.append(new_site)
    # Sort by part (unknown parts last), then name.
    existing.sort(key=lambda s: (s.get("part") is None, s.get("part") or 0, s["name"].lower()))
    return added, kept


def verify(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    seen_urls, seen_names = set(), set()
    for site in data:
        url = site.get("url", "")
        if not url.startswith(("http://", "https://")):
            raise ValueError(f"bad URL in {path}: {url!r}")
        if not site.get("name"):
            raise ValueError(f"entry without a name in {path}: {site!r}")
        u, n = normalise_url(url), normalise_name(site["name"])
        if u in seen_urls:
            raise ValueError(f"duplicate URL in {path}: {url}")
        if n in seen_names:
            raise ValueError(f"duplicate name in {path}: {site['name']}")
        seen_urls.add(u)
        seen_names.add(n)
    return len(data)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", default="sites.json")
    ap.add_argument("--mirror-url", default=MIRROR_URL)
    ap.add_argument("--mirror-file", default=None,
                    help="parse a saved mirror page instead of fetching (testing)")
    ap.add_argument("--min-entries", type=int, default=DEFAULT_MIN_ENTRIES)
    args = ap.parse_args()

    if args.mirror_file:
        html_text = Path(args.mirror_file).read_text(encoding="utf-8")
        print(f"Using saved mirror page: {args.mirror_file}")
    else:
        print(f"Fetching mirror: {args.mirror_url}")
        html_text = fetch(args.mirror_url)

    scraped = parse_mirror(html_text)
    print(f"Scraped {len(scraped)} entries from the mirror")
    if len(scraped) < args.min_entries:
        print(
            f"ERROR: only {len(scraped)} entries, below the "
            f"--min-entries guard ({args.min_entries}). Refusing to "
            "overwrite sites.json - the source may be down or changed layout.",
            file=sys.stderr,
        )
        return 1

    output = Path(args.output)
    existing = load_existing(output)
    print(f"Existing sites.json: {len(existing)} entries")
    added, kept = merge(existing, scraped)
    print(f"Matched existing: {kept}, new entries to add: {len(added)}")
    for site in added[:20]:
        print(f"  + Part {site.get('part')}: {site['name']} ({site['url']})")
    if len(added) > 20:
        print(f"  ... and {len(added) - 20} more")

    if not added and output.exists():
        print("No new entries - sites.json unchanged.")
        return 0

    output.write_text(json.dumps(existing, indent=2, ensure_ascii=False) + "\n",
                      encoding="utf-8")
    total = verify(output)
    print(f"Verified {output}: {total} entries, no duplicates, all URLs valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
