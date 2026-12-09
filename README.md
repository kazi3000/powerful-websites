# Powerful Websites — Simple Directory

A simple, fast, no-build directory of useful websites. Search, filter by
category, or hit **Stumble** to open a random site.

Inspired by the [Powerful Websites collection on McStumble](https://mcstumble.com/powerful)
by Matty McTech (@setupspawn). This is an original, simplified rebuild — not a
copy of McStumble's design, branding, or premium content. Only the free,
publicly listed entries are included, with short descriptions, and full credit
above.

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

## Files

- `index.html` — page structure
- `styles.css` — styling, mobile-friendly
- `app.js` — search, category filters, random Stumble button
- `sites.json` — the whole directory; edit this to change the list
