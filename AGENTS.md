# Izaline Website (`izaline.eu`) — Workspace Rules

Single source of truth for **https://izaline.eu** (GitHub Pages from `git@github.com:zazizouille/izaline.eu.git`, branch `main`), fed by both `Danish book series` (original mysteries + daily news + Top 300 words) and `danish-graded-readers` (unabridged graded classics).

## Core Architecture
- `data/catalog.json` — Single source of truth for all books, editions (`en`, future `de`/`fr`), ASINs, level badges, previews, and cross-sell links.
- `data/audio/<slug>.json` — Normalized track manifests pointing to Cloudflare R2 (`media.izaline-studios.workers.dev/audio/<slug>/`, ready for `media.izaline.eu`).
- `data/words_catalog.json` — Cleaned 300-word core Danish dataset.
- `scripts/site_partials.py` — Shared `<head>` (compiled CSS, self-hosted fonts, CSP, OG/canonical, favicons), unified responsive header/mobile drawer, footer, Store Switcher, inline signup card, and auto-discovered `sitemap.xml`.
- `scripts/build_site.py` — Builds `index.html`, `/audio/`, `/audio/<slug>/`, `/books/<book_slug>/`, `/privacy.html`, `/404.html`, and `sitemap.xml`.
- `scripts/build_news_site.py` — Rebuilds `/news/` (6 canonical buckets, `800×500` WebP heroes, podcast RSS `feed.xml`), updates homepage latest 3 stories, and refreshes `sitemap.xml`. Run daily by the Mac mini after `git pull --rebase`.
- `scripts/build_words_site.py` — Builds `/words/index.html` (lazy-rendered word cards + Mini-Games + Flashcards).
- `src/input.css` + `src/fonts.css` + `tailwind.config.js` → `css/site.min.css` (zero Tailwind Play CDN, zero external Google Fonts requests).

## Core Commands
- `npm run build` — Rebuild all static HTML, news, words, sitemap, and minified `css/site.min.css`.
- `npm run build:css` — Recompile Tailwind CSS only.
- `npm test` — Run `python3 -m unittest discover -s tests -v`.

## Non-Negotiable Invariants
1. **Never commit secrets or ephemeral MP4 reels** (`dist/daily_news/` is gitignored; Instagram reels upload to Cloudflare R2 `media/daily_news/` with 7-day auto-expiry).
2. **Never edit generated HTML by hand** without updating `data/catalog.json` or `scripts/*` and running `npm run build && npm test`.
3. **Never reintroduce `cdn.tailwindcss.com` or external Google Fonts** — keep `css/site.min.css` and `fonts/*.woff2` strictly self-hosted for performance and EU GDPR compliance.
4. **Keep `sitemap.xml` dynamically discovered** via `write_dynamic_sitemap()` so automated news builds can never drop `/audio/` or `/books/`.
