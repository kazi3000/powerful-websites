# Powerful Websites — Simple Directory

A simple, fast, no-build directory of useful websites. Search, filter by
category, or hit **Stumble** to open a random site.

Inspired by the [Powerful Websites collection on McStumble](https://mcstumble.com/powerful)
by Matty McTech (@setupspawn). This is an original, simplified rebuild — not a
copy of McStumble's design, branding, or premium content. It starts
with the free, publicly listed entries, and the weekly scraper adds
new entries from the public mirror of the series (see below).

## Browse locally

Open `index.html` in a browser, or serve it:

```bash
python3 -m http.server 8000
# then open http://localhost:8000
```

> `fetch("sites.json")` needs a local server in some browsers — opening the
> file directly may show an empty list. Use the command above.

## Add a site

Edit `sites.json` — one object per site:

```json
{
  "name": "Example",
  "category": "Technology",
  "description": "What it does, in one line.",
  "url": "https://example.com/"
}
```

Categories become filter buttons automatically. No build step.

## Deploy free on GitHub Pages

1. Push this folder to a public GitHub repo.
2. GitHub → Settings → Pages → Source: **Deploy from a branch**,
   Branch: `main`, Folder: `/ (root)`.
3. Your site is live at `https://<username>.github.io/<repo>/`.

## Automatic updates — GitHub Actions scraper

`.github/workflows/scrape.yml` runs **every Sunday at 09:00 UTC**
(and on demand from Actions → Scrape Powerful Websites → Run workflow).
It runs `scripts/scrape.py`, which fetches the public mirror of the
series (Parts 1–262) and adds any new entries to `sites.json`.

- Additive only: it never deletes entries and never overwrites the
  15 McStumble entries. New entries get category `General` and a
  `part` number; the site shows `#<part> <name>` on each card.
- Guard: if fewer than 100 entries are scraped, it refuses to touch
  `sites.json` (source down / layout changed) and the job fails
  without a commit.
- If `sites.json` changed, the workflow commits and pushes that one
  file; GitHub Pages then rebuilds automatically.
- Only public pages are fetched, with no login and no paywall bypass.
  McStumble itself only shows 15 entries free, so the public mirror
  is the source for the full list.

Test the scraper locally without touching the real list:

```bash
python3 scripts/scrape.py --mirror-file /tmp/mirror.html --output /tmp/out.json --min-entries 2
```

## Files

- `index.html` — page structure
- `styles.css` — styling, mobile-friendly
- `app.js` — search, category filters, random Stumble button
- `sites.json` — the whole directory; edit this to change the list
- `scripts/scrape.py` — the scraper (Python stdlib only)
- `.github/workflows/scrape.yml` — weekly scheduled scrape job
