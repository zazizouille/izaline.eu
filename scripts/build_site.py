#!/usr/bin/env python3
"""
Unified Static Site Builder for Izaline Book Collection (https://izaline.eu).
Reads data/catalog.json and data/audio/*.json to render:
  - index.html (preserving <!-- LATEST_NEWS_START --> ... <!-- LATEST_NEWS_END -->)
  - audio/index.html
  - audio/<slug>/index.html (all companion audiobook portals)
  - books/<book_slug>/index.html (dedicated SEO commercial landing pages)
  - privacy.html (GDPR Art. 13/44 compliant)
  - 404.html (branded dark error page)
  - sitemap.xml (auto-discovered across all sections)
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any

from site_partials import (
    SITE_ROOT,
    get_paperback_asin,
    get_primary_asin,
    load_catalog,
    render_book_picture,
    render_footer,
    render_head,
    render_header,
    render_inline_signup_card,
    render_sample_excerpt_blocks,
    render_sample_modal,
    render_signup_script,
    render_store_switcher_bar,
    write_dynamic_sitemap,
)


def extract_existing_latest_news_block(index_path: Path) -> str:
    if not index_path.is_file():
        return ""
    raw = index_path.read_text(encoding="utf-8")
    m = re.search(r"<!-- LATEST_NEWS_START -->.*?<!-- LATEST_NEWS_END -->", raw, re.S)
    return m.group(0) if m else ""


def render_book_card(book: dict[str, Any], media_base: str) -> str:
    esc = html.escape
    asin = get_primary_asin(book)
    pb_asin = get_paperback_asin(book)
    preview_url = f"{media_base.rstrip('/')}/{book['preview_track']}"
    is_emerald = book.get("accent") == "emerald"
    pill_cls = (
        "bg-emerald-500/15 border-emerald-500/35 text-emerald-300"
        if is_emerald
        else "bg-amber-500/15 border-amber-500/35 text-amber-300"
    )
    badge_cls = (
        "bg-emerald-500 text-slate-950"
        if book.get("is_new") and is_emerald
        else "bg-amber-500 text-slate-950"
        if book.get("is_new")
        else "bg-nordic-950/90 text-amber-300 border border-amber-500/40"
    )

    pb_btn = ""
    if pb_asin:
        pb_btn = f"""              <a href="https://www.amazon.com/dp/{esc(pb_asin)}" data-amazon-asin="{esc(pb_asin)}" target="_blank" rel="noopener noreferrer" class="px-4 py-2.5 rounded-xl bg-nordic-950 hover:bg-nordic-700 border border-slate-700 text-slate-100 font-semibold text-xs transition-all min-h-[42px] inline-flex items-center justify-center">
                Paperback
              </a>"""

    return f"""        <article class="rounded-3xl bg-nordic-800/70 border border-slate-700/80 hover:border-amber-500/40 p-6 sm:p-8 transition-all shadow-xl flex flex-col sm:flex-row gap-6 items-start">
          <div class="w-40 sm:w-44 mx-auto sm:mx-0 shrink-0 space-y-2.5">
          <a href="{esc(book['book_page_path'])}" class="block relative aspect-[2/3] rounded-2xl overflow-hidden border border-slate-700 shadow-2xl group">
            {render_book_picture(book, "w-full h-full object-cover group-hover:scale-[1.03] transition-transform duration-300", 480, 720, lazy=True)}
            <span class="absolute bottom-2 left-2 px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider shadow {badge_cls}">{esc(book['badge'])}</span>
          </a>
            <button type="button" data-preview-audio="{esc(preview_url)}" data-preview-book="{esc(book['slug'])}" data-preview-idle="45s Audio Preview" aria-pressed="false" class="w-full px-3 py-2 rounded-xl bg-nordic-950 hover:bg-nordic-900 border border-amber-500/35 text-amber-300 text-xs font-semibold inline-flex items-center justify-center gap-1.5 min-h-[40px] transition-colors">
              <svg class="w-3.5 h-3.5 shrink-0" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>
              <span data-preview-text>45s Audio Preview</span>
            </button>
          </div>

          <div class="flex-grow min-w-0 space-y-4 text-center sm:text-left">
            <div class="space-y-1.5">
              <div class="flex flex-wrap items-center justify-center sm:justify-start gap-2">
                <span class="px-2.5 py-1 rounded-full border text-[11px] font-semibold {pill_cls}">{esc(book['level_pill'])}</span>
                <span class="text-[11px] text-slate-400">{esc(book['du_module'])}</span>
              </div>
              <h3 class="text-2xl sm:text-3xl font-bold text-white leading-tight">
                <a href="{esc(book['book_page_path'])}" class="hover:text-amber-400 transition-colors" lang="da">{esc(book['danish_title'])}</a>
              </h3>
              <p class="text-sm text-amber-300/95 font-medium">{esc(book['english_title'])}</p>
            </div>

            <p class="text-sm text-slate-300 font-serif-body leading-relaxed">{esc(book['short_desc'])}</p>

            <div class="flex flex-wrap justify-center sm:justify-start gap-x-4 gap-y-1 text-xs text-slate-400">
              <span>📖 {esc(book['chapters_summary'])}</span>
              <span>🎧 {esc(book['audio_summary'])}</span>
            </div>

            <div class="flex flex-wrap justify-center sm:justify-start gap-2.5 pt-1">
              <a href="https://www.amazon.com/dp/{esc(asin)}" data-amazon-asin="{esc(asin)}" target="_blank" rel="noopener noreferrer" class="px-5 py-2.5 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs tracking-wide transition-all shadow-lg shadow-amber-500/20 min-h-[42px] inline-flex items-center justify-center">
                Read on Kindle →
              </a>
              {pb_btn}
              <button type="button" data-open-sample="{esc(book['slug'])}" class="px-4 py-2.5 rounded-xl bg-nordic-950 hover:bg-nordic-700 border border-slate-700 text-slate-100 font-semibold text-xs transition-all min-h-[42px] inline-flex items-center justify-center">
                Read Ch. 1 Sample
              </button>
              <a href="{esc(book['audio_page_path'])}" data-umami-event="cta-audio-companion" data-umami-event-book="{esc(book['slug'])}" class="px-4 py-2.5 rounded-xl bg-nordic-900 hover:bg-nordic-700 border border-amber-500/35 text-amber-300 font-semibold text-xs transition-all min-h-[42px] inline-flex items-center justify-center">
                Free Audio
              </a>
              <a href="{esc(book['book_page_path'])}" class="px-3 py-2.5 text-xs font-semibold text-slate-300 hover:text-amber-400 inline-flex items-center">
                Details →
              </a>
            </div>
          </div>
        </article>"""


def build_homepage(catalog: dict[str, Any]) -> str:
    esc = html.escape
    site = catalog["site"]
    books = catalog["books"]
    base = site["base_url"].rstrip("/")
    media_base = site["media_base_url"]

    originals = [b for b in books if b["shelf"] == "original"]
    classics = [b for b in books if b["shelf"] == "classic"]
    latest_news_block = extract_existing_latest_news_block(SITE_ROOT / "index.html")
    if not latest_news_block:
        latest_news_block = "<!-- LATEST_NEWS_START -->\n        <p class=\"text-sm text-slate-400\">Loading latest Danish news stories...</p>\n        <!-- LATEST_NEWS_END -->"

    org_schema = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": site["name"],
        "url": base,
        "email": site["contact_email"],
        "logo": f"{base}/apple-touch-icon.png",
        "sameAs": list(site["socials"].values()),
    }
    catalog_schema = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "Izaline Danish Graded Readers Catalog",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx + 1,
                "item": {
                    "@type": "Book",
                    "name": f"{b['danish_title']} ({b['english_title']})",
                    "url": f"{base}{b['book_page_path']}",
                    "inLanguage": "da",
                    "author": {"@type": "Person", "name": b["author"]},
                    "publisher": {"@type": "Organization", "name": site["name"]},
                    "image": f"{base}{b['cover_jpg']}",
                },
            }
            for idx, b in enumerate(books)
        ],
    }

    hero_covers = []
    for idx, b in enumerate(books):
        ring = "border-amber-500/60 scale-[1.03] z-10" if idx == 1 else "border-slate-700"
        pill = (
            '<span class="absolute bottom-2 right-2 px-2 py-0.5 rounded-full bg-emerald-500 text-slate-950 text-[10px] font-bold shadow">New</span>'
            if b.get("is_new") and b.get("accent") == "emerald"
            else '<span class="absolute bottom-2 right-2 px-2 py-0.5 rounded-full bg-amber-500 text-slate-950 text-[10px] font-bold shadow">New</span>'
            if b.get("is_new")
            else '<span class="absolute bottom-2 right-2 px-2 py-0.5 rounded-full bg-nordic-950/90 text-amber-300 border border-amber-500/40 text-[10px] font-bold shadow">A1</span>'
        )
        hero_covers.append(f"""          <a href="{esc(b['book_page_path'])}" class="group relative aspect-[2/3] rounded-2xl overflow-hidden border {ring} shadow-2xl bg-nordic-950 block">
            {render_book_picture(b, "w-full h-full object-cover group-hover:scale-105 transition-transform duration-300", 480, 720, lazy=False)}
            {pill}
          </a>""")

    sample_modals_html = "\n".join(render_sample_modal(b, media_base) for b in books)

    return f"""<!DOCTYPE html>
<html lang="en" class="dark">
<head>
{render_head(
    site=site,
    title="Izaline Book Collection — Danish Graded Readers, Easy Mysteries & Free Audio",
    description="Learn Danish by reading gripping Nordic Noir mysteries and unabridged graded classics (A1 to B1+) on Kindle, paired with free full Danish companion audiobooks, daily easy news, and Top 300 core words.",
    canonical_path="/",
    og_type="website",
    keywords=["Danish graded readers", "easy Danish books", "learn Danish by reading", "easy Danish mysteries", "Danish audiobooks for learners", "Sherlock Holmes in Danish"],
    json_ld=[org_schema, catalog_schema],
)}
</head>
<body class="bg-nordic-900 text-slate-100 antialiased min-h-screen flex flex-col selection:bg-amber-500/30 selection:text-amber-300">

{render_header(active="home")}

  <main id="main-content" class="flex-grow">
    <!-- Hero Section -->
    <section class="relative overflow-hidden border-b border-slate-800/80 bg-gradient-to-b from-nordic-950 via-nordic-900 to-nordic-900">
      <div class="max-w-6xl mx-auto px-4 sm:px-6 py-10 sm:py-16 lg:py-20 grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
        <div class="lg:col-span-7 space-y-5 text-center lg:text-left">
          <div class="flex flex-wrap items-center justify-center lg:justify-start gap-2">
            <a href="#classics" class="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-amber-500/15 border border-amber-500/35 text-amber-300 hover:bg-amber-500/20 text-xs font-semibold transition-colors">
              <span class="w-2 h-2 rounded-full bg-amber-400 shrink-0" aria-hidden="true"></span>
              <span>Just Released: Book 2 &amp; Sherlock Holmes (B1+) →</span>
            </a>
          </div>

          <div class="space-y-3">
            <p class="text-xs uppercase tracking-widest text-slate-400 font-semibold">Home of Easy Danish Mysteries (<span class="text-amber-400">{esc(site['social_brand'])}</span>) &amp; Graded Classics</p>
            <h1 class="text-3xl sm:text-5xl font-bold text-white leading-tight">
              Stories That Teach You <span class="text-amber-400">Danish Naturally</span>
            </h1>
            <p class="text-base sm:text-lg text-slate-300 font-serif-body leading-relaxed max-w-2xl mx-auto lg:mx-0">
              Page-turning Copenhagen mysteries and unabridged world classics written in clear, graded Danish—every book paired with tap-to-translate Kindle glosses and a free full companion audiobook.
            </p>
          </div>

          <div class="flex flex-wrap items-center justify-center lg:justify-start gap-2.5 pt-1">
            <a href="#level-guide" class="px-5 py-3 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs sm:text-sm tracking-wide transition-all shadow-lg shadow-amber-500/20 min-h-[44px] inline-flex items-center">
              Find Your Level →
            </a>
            <a href="/news/" class="px-4 py-3 rounded-xl bg-nordic-800 hover:bg-nordic-700 border border-slate-700 text-slate-100 font-semibold text-xs sm:text-sm transition-all min-h-[44px] inline-flex items-center">
              Free Daily News
            </a>
            <a href="/words/" class="px-4 py-3 rounded-xl bg-nordic-800 hover:bg-nordic-700 border border-slate-700 text-slate-100 font-semibold text-xs sm:text-sm transition-all min-h-[44px] inline-flex items-center">
              Top 300 Words
            </a>
          </div>

          <div class="flex flex-wrap items-center justify-center lg:justify-start gap-x-5 gap-y-1.5 text-xs text-slate-400 pt-1">
            <span>✓ Tap-to-translate Kindle glosses</span>
            <span>✓ Free zero-login audio</span>
            <span>✓ Copenhagen DBC imprint</span>
          </div>
        </div>

        <div class="lg:col-span-5">
          <div class="grid grid-cols-3 gap-3 sm:gap-4 items-center max-w-md mx-auto">
{chr(10).join(hero_covers)}
          </div>
        </div>
      </div>
    </section>

    <!-- Which Level Fits You? Chooser -->
    <section id="level-guide" class="scroll-mt-24 max-w-6xl mx-auto px-4 sm:px-6 pt-12 pb-6 space-y-6">
      <div class="text-center max-w-2xl mx-auto space-y-2">
        <div class="text-xs uppercase tracking-widest text-amber-400 font-semibold">Start at the Right Difficulty</div>
        <h2 class="text-2xl sm:text-3xl font-bold text-white">Which Level Fits Your Danish?</h2>
        <p class="text-sm text-slate-300">Pick your current comfort zone—you can preview Chapter 1 and listen to 45 seconds of audio right on this page before buying.</p>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div class="rounded-2xl bg-nordic-800/70 border border-slate-700/80 p-5 space-y-3 flex flex-col justify-between">
          <div class="space-y-2">
            <span class="inline-block px-2.5 py-0.5 rounded-full bg-amber-500/15 border border-amber-500/35 text-amber-300 text-xs font-bold">A1 • Complete Beginner</span>
            <h3 class="text-lg font-bold text-white">Building Your First 300 Words</h3>
            <p class="text-xs text-slate-300 leading-relaxed">Short sentences, present tense, everyday vocabulary. Ideal for Danish School Modul 1–2.</p>
          </div>
          <div class="flex flex-wrap gap-2 pt-2">
            <a href="/books/vagn-op/" class="px-3.5 py-2 rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs">Book 1: Vågn op!</a>
            <a href="/words/" class="px-3.5 py-2 rounded-lg bg-nordic-950 border border-slate-700 text-slate-200 hover:text-amber-400 font-medium text-xs">Top 300 Words</a>
          </div>
        </div>

        <div class="rounded-2xl bg-nordic-800/70 border border-slate-700/80 p-5 space-y-3 flex flex-col justify-between">
          <div class="space-y-2">
            <span class="inline-block px-2.5 py-0.5 rounded-full bg-amber-500/15 border border-amber-500/35 text-amber-300 text-xs font-bold">A1–A2 • Elementary / Beginner+</span>
            <h3 class="text-lg font-bold text-white">Ready for Real Suspense &amp; News</h3>
            <p class="text-xs text-slate-300 leading-relaxed">~580 core words, longer chapters, natural V2 word order, and real Danish news stories. Ideal for Modul 2–3.</p>
          </div>
          <div class="flex flex-wrap gap-2 pt-2">
            <a href="/books/det-forkerte-hjem/" class="px-3.5 py-2 rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs">Book 2: Det forkerte hjem</a>
            <a href="/news/" class="px-3.5 py-2 rounded-lg bg-nordic-950 border border-slate-700 text-slate-200 hover:text-amber-400 font-medium text-xs">Daily News</a>
          </div>
        </div>

        <div class="rounded-2xl bg-nordic-800/70 border border-emerald-500/30 p-5 space-y-3 flex flex-col justify-between">
          <div class="space-y-2">
            <span class="inline-block px-2.5 py-0.5 rounded-full bg-emerald-500/15 border border-emerald-500/35 text-emerald-300 text-xs font-bold">B1+ • Upper-Intermediate</span>
            <h3 class="text-lg font-bold text-white">Bridging to Full-Length Novels</h3>
            <p class="text-xs text-slate-300 leading-relaxed">Unabridged classic literature in rich, natural Danish with inline glosses and 4.5 hours of audio. Ideal for Modul 3–4 / PD2–PD3.</p>
          </div>
          <div class="flex flex-wrap gap-2 pt-2">
            <a href="/books/en-studie-i-roedt/" class="px-3.5 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs">Sherlock Holmes (B1+)</a>
            <a href="/audio/a-study-in-scarlet/" class="px-3.5 py-2 rounded-lg bg-nordic-950 border border-slate-700 text-slate-200 hover:text-emerald-300 font-medium text-xs">Free 4h 33m Audio</a>
          </div>
        </div>
      </div>
    </section>

    <!-- Persistent Amazon Store Switcher -->
    <div class="max-w-6xl mx-auto px-4 sm:px-6 pt-4">
{render_store_switcher_bar("home-amazon-store-select")}
    </div>

    <!-- Original Mystery Series -->
    <section id="books" class="scroll-mt-24 max-w-6xl mx-auto px-4 sm:px-6 py-12 space-y-6">
      <div class="space-y-2">
        <div class="text-xs uppercase tracking-widest text-amber-400 font-semibold">Original Fiction Series</div>
        <h2 class="text-2xl sm:text-4xl font-bold text-white">The <em lang="da">Hvem er jeg?</em> Copenhagen Mysteries</h2>
        <p class="text-sm sm:text-base text-slate-300 max-w-3xl">Follow Freja's search for her missing identity across rain-swept Copenhagen. Each book builds systematically on the previous vocabulary—so you read real suspense from page one.</p>
      </div>
      <div class="space-y-6">
{chr(10).join(render_book_card(b, media_base) for b in originals)}
      </div>
    </section>

    <!-- Graded Classics Shelf -->
    <section id="classics" class="scroll-mt-24 max-w-6xl mx-auto px-4 sm:px-6 py-10 space-y-6 border-t border-slate-800/70">
      <div class="space-y-2">
        <div class="text-xs uppercase tracking-widest text-emerald-400 font-semibold">Unabridged World Literature</div>
        <h2 class="text-2xl sm:text-4xl font-bold text-white">Classic Literature in Graded Danish</h2>
        <p class="text-sm sm:text-base text-slate-300 max-w-3xl">Timeless public-domain classics adapted 100% unabridged into fluid B1–B2 Danish—divided into manageable reading units with tap-to-translate glosses, cultural notes, and full companion audiobooks.</p>
      </div>
      <div class="space-y-6">
{chr(10).join(render_book_card(b, media_base) for b in classics)}
      </div>
    </section>

    <!-- Latest Daily News -->
    <section id="daily-news" class="scroll-mt-24 border-y border-slate-800/80 bg-nordic-950/60 py-14">
      <div class="max-w-6xl mx-auto px-4 sm:px-6 space-y-8">
        <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
          <div class="space-y-1.5">
            <div class="text-xs uppercase tracking-widest text-amber-400 font-semibold">Free Daily Practice</div>
            <h2 class="text-2xl sm:text-3xl font-bold text-white">Easy Danish Daily News</h2>
            <p class="text-sm text-slate-300 max-w-2xl">Real stories from Denmark rewritten in clear, slow Danish—complete with native audio, tap-to-reveal English translations, grammar notes, and a 4-word quiz.</p>
          </div>
          <a href="/news/" class="px-4 py-2.5 rounded-xl bg-nordic-800 hover:bg-nordic-700 border border-slate-700 text-amber-400 font-semibold text-xs whitespace-nowrap self-start sm:self-auto">
            Browse All Stories →
          </a>
        </div>
        {latest_news_block}
      </div>
    </section>

    <!-- Top 300 Core Words + Method -->
    <section id="method" class="scroll-mt-24 max-w-6xl mx-auto px-4 sm:px-6 py-14 grid grid-cols-1 lg:grid-cols-12 gap-8 items-stretch">
      <div class="lg:col-span-6 rounded-3xl bg-nordic-800/70 border border-slate-700/80 p-6 sm:p-8 flex flex-col justify-between space-y-5">
        <div class="space-y-3">
          <div class="text-xs uppercase tracking-widest text-amber-400 font-semibold">Free Interactive Trainer</div>
          <h2 class="text-2xl font-bold text-white">Top 300 Core Danish Words</h2>
          <p class="text-sm text-slate-300 leading-relaxed">Master the exact 300 words that unlock Book 1 (<em lang="da">Vågn op!</em>) and everyday Danish conversation. Includes native pronunciation clips, flashcards, 60-Second Word Sprint, and Listen &amp; Pick games—zero account needed.</p>
        </div>
        <div>
          <a href="/words/" class="px-5 py-3 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs tracking-wide transition-all inline-flex items-center min-h-[44px]">
            Launch Core Words Trainer →
          </a>
        </div>
      </div>

      <div id="about" class="scroll-mt-24 lg:col-span-6 rounded-3xl bg-nordic-800/50 border border-slate-800 p-6 sm:p-8 flex flex-col justify-between space-y-5">
        <div class="space-y-3">
          <div class="text-xs uppercase tracking-widest text-amber-400 font-semibold">About Izaline Book Collection</div>
          <h2 class="text-2xl font-bold text-white">Comprehensible Input, Crafted in Copenhagen</h2>
          <p class="text-sm text-slate-300 leading-relaxed">
            Published by <strong class="text-white">Izaline Book Collection</strong> ({esc(site['dbc_note'])}). We believe adults learn Danish fastest through gripping stories they actually want to finish—combining careful CEFR-guided vocabulary control, transparent AI-assisted drafting with thorough human editorial review, and free studio-clear Danish companion audio.
          </p>
        </div>
        <div class="flex flex-wrap gap-3 text-xs">
          <a href="/audio/" class="text-amber-400 hover:text-amber-300 font-semibold">Explore Free Audio Library →</a>
          <span class="text-slate-600" aria-hidden="true">|</span>
          <a href="mailto:{esc(site['contact_email'])}" class="text-slate-300 hover:text-amber-400">{esc(site['contact_email'])}</a>
        </div>
      </div>
    </section>

    <!-- Waitlist / Reader List -->
    <div class="max-w-6xl mx-auto px-4 sm:px-6 pb-16">
{render_inline_signup_card(
    site,
    source_tag="homepage",
    heading="Get Launch Alerts for Book 3 & Upcoming Classics",
    subcopy="Join the Izaline Reader List for free release notifications when Hvem er jeg? Book 3 (Avisen) and our next B1+ Graded Classic arrive on Kindle.",
    section_id="waitlist-form",
)}
    </div>
  </main>

{render_footer(site)}
{sample_modals_html}

  <script src="/js/site-nav.js"></script>
  <script src="/js/amazon-router.js"></script>
  <script src="/js/audio-player.js"></script>
{render_signup_script()}
</body>
</html>
"""


def build_audio_hub(catalog: dict[str, Any]) -> str:
    esc = html.escape
    site = catalog["site"]
    books = catalog["books"]
    base = site["base_url"].rstrip("/")

    hub_schema = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Free Danish Companion Audio Library | Izaline Book Collection",
        "url": f"{base}/audio/",
        "description": "Stream complete chapter-by-chapter Danish companion audiobooks for all Izaline Book Collection titles—free in your browser with zero login.",
    }

    cards = []
    for b in books:
        asin = get_primary_asin(b)
        pill_cls = (
            "bg-emerald-500/15 border-emerald-500/35 text-emerald-300"
            if b.get("accent") == "emerald"
            else "bg-amber-500/15 border-amber-500/35 text-amber-300"
        )
        cards.append(f"""        <article class="rounded-3xl bg-nordic-900/90 border border-slate-800 hover:border-amber-500/40 p-6 flex flex-col sm:flex-row gap-5 items-start transition-all shadow-xl">
          <a href="{esc(b['audio_page_path'])}" class="w-32 sm:w-36 mx-auto sm:mx-0 shrink-0 aspect-[2/3] rounded-xl overflow-hidden border border-slate-700 shadow-lg block">
            {render_book_picture(b, "w-full h-full object-cover", 320, 480, lazy=False)}
          </a>
          <div class="flex-grow min-w-0 space-y-3 text-center sm:text-left">
            <span class="inline-block px-2.5 py-0.5 rounded-full border text-[11px] font-semibold {pill_cls}">{esc(b['level_pill'])}</span>
            <div>
              <h2 class="text-xl font-bold text-white" lang="da">{esc(b['danish_title'])}</h2>
              <p class="text-xs text-amber-300/95">{esc(b['english_title'])}</p>
            </div>
            <p class="text-xs text-slate-300 leading-relaxed">{esc(b['audio_summary'])}. {esc(b['audio_note'])}</p>
            <div class="flex flex-wrap justify-center sm:justify-start gap-2.5 pt-1">
              <a href="{esc(b['audio_page_path'])}" class="px-4 py-2.5 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs min-h-[42px] inline-flex items-center">
                ▶ Open Audio Player
              </a>
              <a href="https://www.amazon.com/dp/{esc(asin)}" data-amazon-asin="{esc(asin)}" target="_blank" rel="noopener noreferrer" class="px-4 py-2.5 rounded-xl bg-nordic-950 hover:bg-nordic-800 border border-slate-700 text-slate-200 font-semibold text-xs min-h-[42px] inline-flex items-center">
                Get Book on Kindle
              </a>
            </div>
          </div>
        </article>""")

    return f"""<!DOCTYPE html>
<html lang="en" class="dark">
<head>
{render_head(
    site=site,
    title="Free Danish Audio Companion Library | Izaline Book Collection",
    description="Stream complete Danish companion audiobooks for Vågn op!, Det forkerte hjem, and En studie i rødt—free in your browser with speed controls, auto-advance, and zero login.",
    canonical_path="/audio/",
    json_ld=[hub_schema],
)}
</head>
<body class="bg-nordic-950 text-slate-100 antialiased min-h-screen flex flex-col selection:bg-amber-500/30 selection:text-amber-300">

{render_header(active="audio")}

  <main id="main-content" class="flex-grow max-w-6xl w-full mx-auto px-4 sm:px-6 py-10 sm:py-14 space-y-10">
    <section class="max-w-3xl space-y-3">
      <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs font-semibold">
        Free • Zero Login • Mobile &amp; Lock-Screen Ready
      </div>
      <h1 class="text-3xl sm:text-5xl font-bold text-white leading-tight">Free Danish Audio Companion Library</h1>
      <p class="text-sm sm:text-base text-slate-300 font-serif-body leading-relaxed">
        Every Izaline graded reader includes full Danish audio narrated for clarity. Listen while reading your Kindle, commuting, or walking—your place and playback speed save automatically on your device.
      </p>
    </section>

    <section class="grid grid-cols-1 lg:grid-cols-2 gap-6">
{chr(10).join(cards)}
    </section>

{render_store_switcher_bar("audio-hub-store-select")}

{render_inline_signup_card(
    site,
    source_tag="audio-hub",
    heading="Get Notified When New Audiobooks Arrive",
    subcopy="Receive a quick alert when Book 3 (Avisen) and upcoming Graded Classics audiobooks go live.",
)}
  </main>

{render_footer(site)}

  <script src="/js/site-nav.js"></script>
  <script src="/js/amazon-router.js"></script>
{render_signup_script()}
</body>
</html>
"""


def build_audio_portal(book: dict[str, Any], catalog: dict[str, Any]) -> str:
    esc = html.escape
    site = catalog["site"]
    base = site["base_url"].rstrip("/")
    media_base = site["media_base_url"].rstrip("/")
    manifest = json.loads((SITE_ROOT / book["audio_manifest"]).read_text(encoding="utf-8"))
    asin = get_primary_asin(book)

    is_emerald = book.get("accent") == "emerald"
    pill_cls = (
        "bg-emerald-500/15 border-emerald-500/35 text-emerald-300"
        if is_emerald
        else "bg-amber-500/15 border-amber-500/35 text-amber-300"
    )
    dot_cls = "bg-emerald-400" if is_emerald else "bg-amber-400"

    player_cfg = {
        "slug": book["slug"],
        "book_title": book["danish_title"],
        "author": book["author"],
        "cover_url": f"{base}{book['cover_webp']}",
        "base_url": f"{media_base}/{manifest['r2_prefix']}",
        "default_speed": manifest.get("default_speed", 1.0),
        "speeds": manifest.get("speeds", [0.85, 1.0, 1.15]),
        "unit_label": manifest.get("unit_label", "Chapter"),
        "parts": manifest.get("parts", []),
        "editions": manifest.get("editions", []),
        "tracks": manifest.get("tracks", []),
    }
    cfg_json = json.dumps(player_cfg, ensure_ascii=False).replace("</", "<\\/")

    editions_html = ""
    if manifest.get("editions"):
        ed_cards = []
        for idx, ed in enumerate(manifest["editions"]):
            ed_cards.append(f"""          <button type="button" data-audio-row="1" data-kind="edition" data-index="{idx}" data-edition-index="{idx}" class="w-full text-left p-4 rounded-2xl bg-nordic-900/90 hover:bg-nordic-800 border border-slate-800 hover:border-amber-500/40 transition-all space-y-1.5">
            <div class="flex items-center justify-between gap-2">
              <span class="px-2 py-0.5 rounded-full bg-amber-500/15 border border-amber-500/35 text-amber-300 text-[10px] font-bold uppercase tracking-wider">{esc(ed['badge'])}</span>
              <span class="text-xs font-mono text-slate-400">{esc(ed['dur'])}</span>
            </div>
            <div class="text-sm font-bold text-white">{esc(ed['title'])}</div>
            <p class="text-xs text-slate-400 leading-relaxed">{esc(ed['subtitle'])}</p>
          </button>""")
        editions_html = f"""    <section class="space-y-3">
      <h2 class="text-lg font-bold text-white">Full Continuous Editions (Walk &amp; Commute)</h2>
      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
{chr(10).join(ed_cards)}
      </div>
    </section>"""

    part_tabs_html = ""
    if len(manifest.get("parts", [])) > 1:
        tabs = [
            '<button type="button" data-part-filter="all" aria-pressed="true" class="px-3.5 py-2 rounded-lg bg-amber-500 text-slate-950 font-bold text-xs transition-all min-h-[40px]">All Units (' + str(len(manifest["tracks"])) + ')</button>'
        ]
        for p in manifest["parts"]:
            tabs.append(
                f'<button type="button" data-part-filter="{p["part"]}" aria-pressed="false" class="px-3.5 py-2 rounded-lg bg-nordic-900 hover:bg-nordic-800 border border-slate-700 text-slate-300 font-medium text-xs transition-all min-h-[40px]">{esc(p["label"])}</button>'
            )
        part_tabs_html = f'<div class="flex flex-wrap gap-2" role="group" aria-label="Filter by book part">{"".join(tabs)}</div>'

    books_by_slug = {b["slug"]: b for b in catalog["books"]}
    cross_cards = []
    for cs_slug in book.get("cross_sell_slugs") or []:
        cb = books_by_slug.get(cs_slug)
        if not cb:
            continue
        cs_asin = get_primary_asin(cb)
        cross_cards.append(f"""        <div class="rounded-2xl bg-nordic-900/90 border border-slate-800 hover:border-amber-500/40 p-4 flex items-center gap-4 transition-all">
          <a href="{esc(cb['book_page_path'])}" class="w-16 shrink-0 aspect-[2/3] rounded-lg overflow-hidden border border-slate-700 block">
            {render_book_picture(cb, "w-full h-full object-cover", 128, 192, lazy=True)}
          </a>
          <div class="min-w-0 flex-grow space-y-1.5">
            <div class="text-[10px] font-bold uppercase tracking-wider text-amber-400">{esc(cb['cefr_badge'])} • {esc(cb['series_name'])}</div>
            <h3 class="text-base font-bold text-white leading-snug"><a href="{esc(cb['book_page_path'])}" class="hover:text-amber-400" lang="da">{esc(cb['danish_title'])}</a></h3>
            <p class="text-xs text-slate-400">{esc(cb['english_title'])} — {esc(cb['chapters_summary'])}</p>
            <div class="flex flex-wrap gap-2 pt-1">
              <a href="https://www.amazon.com/dp/{esc(cs_asin)}" data-amazon-asin="{esc(cs_asin)}" target="_blank" rel="noopener noreferrer" class="px-3 py-1.5 rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs">Read on Kindle</a>
              <a href="{esc(cb['audio_page_path'])}" class="px-3 py-1.5 rounded-lg bg-nordic-950 border border-slate-700 text-slate-200 hover:text-amber-400 font-medium text-xs">Free Audio</a>
            </div>
          </div>
        </div>""")

    audiobook_schema = {
        "@context": "https://schema.org",
        "@type": "Audiobook",
        "name": f"{book['danish_title']} — Free Danish Audio Companion",
        "inLanguage": "da",
        "author": {"@type": "Person", "name": book["author"]},
        "publisher": {"@type": "Organization", "name": site["name"], "url": base},
        "image": f"{base}{book['cover_jpg']}",
        "url": f"{base}{book['audio_page_path']}",
        "isAccessibleForFree": True,
    }
    breadcrumb_schema = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{base}/"},
            {"@type": "ListItem", "position": 2, "name": "Audio Library", "item": f"{base}/audio/"},
            {"@type": "ListItem", "position": 3, "name": book["danish_title"], "item": f"{base}{book['audio_page_path']}"},
        ],
    }

    unit_plural = "Reading Units" if manifest.get("unit_label") == "Unit" else "Chapters"

    return f"""<!DOCTYPE html>
<html lang="en" class="dark">
<head>
{render_head(
    site=site,
    title=f"{book['danish_title']} — Free Danish Audio Companion | Izaline Book Collection",
    description=f"Stream the complete free Danish companion audiobook for {book['danish_title']} ({book['english_title']}): {book['chapters_summary']} • {book['audio_summary']}.",
    canonical_path=book["audio_page_path"],
    json_ld=[audiobook_schema, breadcrumb_schema],
)}
</head>
<body class="bg-nordic-950 text-slate-100 antialiased min-h-screen flex flex-col selection:bg-amber-500/30 selection:text-amber-300">

{render_header(active="audio")}

  <main id="main-content" class="flex-grow max-w-4xl w-full mx-auto px-4 sm:px-6 py-8 sm:py-12 space-y-8">
    <!-- Breadcrumb -->
    <nav class="flex flex-wrap items-center gap-2 text-xs text-slate-400" aria-label="Breadcrumb">
      <a href="/" class="hover:text-amber-400 transition-colors">Home</a>
      <span aria-hidden="true">/</span>
      <a href="/audio/" class="hover:text-amber-400 transition-colors">Audio Library</a>
      <span aria-hidden="true">/</span>
      <span class="text-amber-400" lang="da">{esc(book['danish_title'])}</span>
    </nav>

    <!-- Book Audio Hero -->
    <section class="rounded-3xl bg-nordic-900/90 border border-slate-800 p-6 sm:p-8 flex flex-col sm:flex-row gap-6 items-center sm:items-start shadow-2xl">
      <div class="w-36 sm:w-44 shrink-0 aspect-[2/3] rounded-2xl overflow-hidden border border-slate-700 shadow-2xl">
        {render_book_picture(book, "w-full h-full object-cover", 480, 720, lazy=False)}
      </div>

      <div class="flex-grow min-w-0 space-y-4 text-center sm:text-left">
        <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full border text-xs font-semibold {pill_cls}">
          <span class="w-2 h-2 rounded-full shrink-0 {dot_cls}" aria-hidden="true"></span>
          <span>Official Audio Companion • {esc(book['cefr_badge'])}</span>
        </div>

        <div class="space-y-1">
          <h1 class="text-3xl sm:text-4xl font-bold text-white leading-tight" lang="da">{esc(book['danish_title'])}</h1>
          <p class="text-sm sm:text-base text-amber-300 font-medium">{esc(book['english_title'])}</p>
        </div>

        <p class="text-xs sm:text-sm text-slate-300 leading-relaxed">
          {esc(book['chapters_summary'])} • {esc(book['audio_summary'])}. {esc(book['audio_note'])}
        </p>

        <div class="flex flex-wrap justify-center sm:justify-start gap-2.5 pt-1">
          <button type="button" id="hero-start-btn" class="px-5 py-3 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs sm:text-sm tracking-wide transition-all shadow-lg shadow-amber-500/20 min-h-[44px]">
            ▶ Start from {esc(manifest.get('unit_label', 'Chapter'))} 1
          </button>
          <a href="https://www.amazon.com/dp/{esc(asin)}" data-amazon-asin="{esc(asin)}" target="_blank" rel="noopener noreferrer" class="px-4 py-3 rounded-xl bg-nordic-950 hover:bg-nordic-800 border border-slate-700 text-slate-100 font-semibold text-xs sm:text-sm min-h-[44px] inline-flex items-center">
            Read on Kindle
          </a>
          <a href="{esc(book['book_page_path'])}" class="px-4 py-3 rounded-xl bg-nordic-800 hover:bg-nordic-700 border border-slate-700 text-slate-300 hover:text-amber-300 font-medium text-xs sm:text-sm min-h-[44px] inline-flex items-center">
            Book Details
          </a>
        </div>

        <button type="button" id="resume-pill" class="hidden px-3.5 py-2 rounded-xl bg-amber-500/10 hover:bg-amber-500/20 border border-amber-500/35 text-amber-300 text-xs font-medium transition-colors"></button>
      </div>
    </section>

    <!-- User-Visible Stream Error / Retry Banner -->
    <div id="player-error" class="hidden rounded-2xl bg-rose-950/70 border border-rose-500/50 px-4 py-3 flex items-center justify-between gap-3 text-xs text-rose-200" role="alert">
      <span id="player-error-msg">Audio playback interrupted.</span>
      <button type="button" id="player-retry-btn" class="px-3 py-1.5 rounded-lg bg-rose-500 text-slate-950 font-bold shrink-0">Retry</button>
    </div>

{editions_html}

    <!-- Complete Tracklist -->
    <section class="space-y-4">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <h2 class="text-xl font-bold text-white">Complete Tracklist ({len(manifest['tracks'])} {unit_plural})</h2>
        {part_tabs_html}
      </div>
      <div id="chapter-tracklist" class="space-y-2.5"></div>
    </section>

    <!-- Polite Amazon Review Prompt (always accessible + highlighted after finishing) -->
    <section id="post-listen-review" class="rounded-2xl bg-gradient-to-br from-nordic-900 to-nordic-800 border border-amber-500/30 p-5 sm:p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div class="space-y-1">
        <div class="text-xs uppercase tracking-widest text-amber-400 font-semibold">Enjoying <span lang="da">{esc(book['danish_title'])}</span>?</div>
        <h2 class="text-base sm:text-lg font-bold text-white">A 30-Second Amazon Review Helps Other Danish Learners Find Us</h2>
        <p class="text-xs text-slate-300">Leaving a quick rating from your phone takes seconds and directly supports Book 3 and more free companion audio.</p>
      </div>
      <a href="https://www.amazon.com/review/create-review?asin={esc(asin)}" data-amazon-review-asin="{esc(asin)}" target="_blank" rel="noopener noreferrer" class="px-4 py-3 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs tracking-wide whitespace-nowrap min-h-[44px] inline-flex items-center justify-center shrink-0">
        ★ Leave a Quick Review
      </a>
    </section>

    <!-- Next Book Cross-Sell Matrix -->
    <section class="space-y-4">
      <h2 class="text-xl font-bold text-white">Continue Your Danish Reading Journey</h2>
      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
{chr(10).join(cross_cards)}
      </div>
      {render_store_switcher_bar("audio-portal-store-select")}
    </section>

{render_inline_signup_card(
    site,
    source_tag=f"audio-{book['slug']}",
    heading="Get Notified When the Next Book Drops",
    subcopy="Join the reader list for Book 3 (Avisen) and upcoming Graded Classics with free companion audio.",
)}
  </main>

{render_footer(site, extra_bottom_pad=True)}

  <!-- Sticky Persistent Bottom Audio Player Bar (44x44px touch targets) -->
  <div class="fixed bottom-0 inset-x-0 z-40 border-t border-slate-700/80 bg-nordic-900/95 backdrop-blur-md shadow-2xl" role="region" aria-label="Audio player controls">
    <div class="max-w-4xl mx-auto px-3 sm:px-6 py-2.5 sm:py-3 space-y-2">
      <div class="flex items-center justify-between gap-3">
        <div class="min-w-0">
          <div id="player-track-title" class="text-xs sm:text-sm font-bold text-white truncate" lang="da">Select a track to start listening</div>
          <div id="player-track-sub" class="text-[11px] text-slate-400 truncate">{esc(book['english_title'])}</div>
        </div>
        <button type="button" id="speed-btn" class="px-3 py-2 min-w-[54px] min-h-[40px] rounded-lg bg-nordic-950 hover:bg-nordic-800 border border-slate-700 text-xs font-mono font-bold text-amber-400 shrink-0 transition-colors" aria-label="Playback speed">
          1.0×
        </button>
      </div>

      <div class="flex flex-col sm:flex-row sm:items-center gap-2 sm:gap-3">
        <div class="flex items-center justify-center sm:justify-start gap-1.5 shrink-0">
          <button type="button" id="prev-track-btn" class="min-w-[40px] min-h-[44px] rounded-lg text-slate-300 hover:text-amber-400 hover:bg-nordic-800 flex items-center justify-center transition-colors" aria-label="Previous track" title="Previous">
            <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6h2v12H6zm3.5 6l8.5 6V6z"/></svg>
          </button>
          <button type="button" id="skip-back-btn" class="min-w-[44px] min-h-[44px] rounded-lg text-slate-300 hover:text-amber-400 hover:bg-nordic-800 text-[11px] font-mono font-bold flex items-center justify-center transition-colors" aria-label="Rewind 15 seconds" title="-15s">
            -15s
          </button>
          <button type="button" id="play-btn" class="w-11 h-11 rounded-full bg-amber-500 hover:bg-amber-400 text-slate-950 flex items-center justify-center shadow-lg shadow-amber-500/20 transition-all shrink-0" aria-label="Play audio" aria-pressed="false">
            <svg id="play-icon" class="w-5 h-5 translate-x-0.5" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>
            <svg id="pause-icon" class="w-5 h-5 hidden" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/></svg>
          </button>
          <button type="button" id="skip-fwd-btn" class="min-w-[44px] min-h-[44px] rounded-lg text-slate-300 hover:text-amber-400 hover:bg-nordic-800 text-[11px] font-mono font-bold flex items-center justify-center transition-colors" aria-label="Forward 15 seconds" title="+15s">
            +15s
          </button>
          <button type="button" id="next-track-btn" class="min-w-[40px] min-h-[44px] rounded-lg text-slate-300 hover:text-amber-400 hover:bg-nordic-800 flex items-center justify-center transition-colors" aria-label="Next track" title="Next">
            <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 18l8.5-6L6 6v12zM16 6v12h2V6h-2z"/></svg>
          </button>
        </div>

        <div class="w-full sm:flex-grow flex items-center gap-2 text-[11px] font-mono text-slate-400 min-w-0">
          <span id="cur-time" class="shrink-0">0:00</span>
          <input type="range" id="seek-bar" value="0" min="0" max="100" step="0.1" class="flex-grow min-w-0 w-full py-2 bg-transparent cursor-pointer accent-amber-500" aria-label="Audio playback progress">
          <span id="dur-time" class="shrink-0">0:00</span>
        </div>
      </div>
    </div>
    <audio id="main-audio" preload="metadata"></audio>
  </div>

  <script id="izaline-audio-config" type="application/json">{cfg_json}</script>
  <script src="/js/site-nav.js"></script>
  <script src="/js/amazon-router.js"></script>
  <script src="/js/audio-player.js"></script>
{render_signup_script()}
</body>
</html>
"""


def build_book_landing_page(book: dict[str, Any], catalog: dict[str, Any]) -> str:
    esc = html.escape
    site = catalog["site"]
    base = site["base_url"].rstrip("/")
    media_base = site["media_base_url"].rstrip("/")
    asin = get_primary_asin(book)
    pb_asin = get_paperback_asin(book)
    preview_url = f"{media_base}/{book['preview_track']}"
    is_emerald = book.get("accent") == "emerald"
    pill_cls = (
        "bg-emerald-500/15 border-emerald-500/35 text-emerald-300"
        if is_emerald
        else "bg-amber-500/15 border-amber-500/35 text-amber-300"
    )

    book_schema = {
        "@context": "https://schema.org",
        "@type": "Book",
        "name": f"{book['danish_title']} — {book['english_title']}",
        "alternateName": book["english_title"],
        "inLanguage": "da",
        "bookFormat": "https://schema.org/EBook",
        "author": {"@type": "Person", "name": book["author"]},
        "publisher": {"@type": "Organization", "name": site["name"], "url": base},
        "image": f"{base}{book['cover_jpg']}",
        "url": f"{base}{book['book_page_path']}",
        "description": book["long_desc"],
    }
    faq_schema = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": f"What Danish level do I need to read {book['danish_title']}?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": f"{book['danish_title']} is crafted for {book['level_pill']} ({book['du_module']}). Try the Chapter 1 excerpt and 45-second audio preview on this page to verify the difficulty instantly.",
                },
            },
            {
                "@type": "Question",
                "name": "Is the Danish companion audio really free?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": f"Yes. Stream {book['audio_summary']} directly in your browser at {base}{book['audio_page_path']} with no account or subscription required.",
                },
            },
            {
                "@type": "Question",
                "name": "How do I buy the Kindle eBook from Denmark?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "Denmark uses Amazon.de by default, or whichever Amazon marketplace (.com, .co.uk, .se) your Kindle account is registered with. Use our Amazon Store Switcher on this page to open the exact store matching your Kindle account.",
                },
            },
        ],
    }
    breadcrumb_schema = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{base}/"},
            {"@type": "ListItem", "position": 2, "name": book["danish_title"], "item": f"{base}{book['book_page_path']}"},
        ],
    }

    pb_btn = ""
    if pb_asin:
        pb_btn = f"""          <a href="https://www.amazon.com/dp/{esc(pb_asin)}" data-amazon-asin="{esc(pb_asin)}" target="_blank" rel="noopener noreferrer" class="px-5 py-3 rounded-xl bg-nordic-950 hover:bg-nordic-800 border border-slate-700 text-slate-100 font-semibold text-sm min-h-[44px] inline-flex items-center">
            Order Paperback
          </a>"""

    highlights_html = "\n".join(
        f'          <li class="flex items-start gap-2.5"><span class="text-amber-400 font-bold" aria-hidden="true">✓</span><span>{esc(h)}</span></li>'
        for h in book.get("highlights") or []
    )

    books_by_slug = {b["slug"]: b for b in catalog["books"]}
    other_links = []
    for cs_slug in book.get("cross_sell_slugs") or []:
        ob = books_by_slug.get(cs_slug)
        if not ob:
            continue
        other_links.append(f"""        <a href="{esc(ob['book_page_path'])}" class="rounded-2xl bg-nordic-800/70 hover:bg-nordic-800 border border-slate-800 hover:border-amber-500/40 p-4 flex items-center gap-4 transition-all group">
          <div class="w-16 shrink-0 aspect-[2/3] rounded-lg overflow-hidden border border-slate-700">
            {render_book_picture(ob, "w-full h-full object-cover", 128, 192, lazy=True)}
          </div>
          <div class="min-w-0 space-y-1">
            <div class="text-[10px] font-bold uppercase tracking-wider text-amber-400">{esc(ob['cefr_badge'])} • {esc(ob['du_module'])}</div>
            <div class="text-base font-bold text-white group-hover:text-amber-400" lang="da">{esc(ob['danish_title'])}</div>
            <div class="text-xs text-slate-400">{esc(ob['english_title'])}</div>
          </div>
        </a>""")

    excerpt = book.get("sample_excerpt") or {}
    seo_title = (
        f"{book['danish_title']} — {book['english_title']} in Graded Danish ({book['cefr_badge']}) + Free Audio | Izaline"
    )

    return f"""<!DOCTYPE html>
<html lang="en" class="dark">
<head>
{render_head(
    site=site,
    title=seo_title,
    description=f"{book['short_desc']} {book['chapters_summary']} with tap-to-translate English glosses and free Danish companion audio ({book['audio_summary']}).",
    canonical_path=book["book_page_path"],
    og_type="book",
    keywords=[book["danish_title"], book["english_title"], "Danish graded reader", f"Danish {book['cefr_badge']} book", "learn Danish reading"],
    json_ld=[book_schema, faq_schema, breadcrumb_schema],
)}
</head>
<body class="bg-nordic-900 text-slate-100 antialiased min-h-screen flex flex-col selection:bg-amber-500/30 selection:text-amber-300">

{render_header(active="classics" if book["shelf"] == "classic" else "books")}

  <main id="main-content" class="flex-grow max-w-5xl w-full mx-auto px-4 sm:px-6 py-10 sm:py-14 space-y-12">
    <nav class="flex flex-wrap items-center gap-2 text-xs text-slate-400" aria-label="Breadcrumb">
      <a href="/" class="hover:text-amber-400 transition-colors">Home</a>
      <span aria-hidden="true">/</span>
      <a href="/#{'classics' if book['shelf'] == 'classic' else 'books'}" class="hover:text-amber-400 transition-colors">{esc(book['series_name'])}</a>
      <span aria-hidden="true">/</span>
      <span class="text-amber-400" lang="da">{esc(book['danish_title'])}</span>
    </nav>

    <!-- Book Hero -->
    <section class="grid grid-cols-1 md:grid-cols-12 gap-8 items-start">
      <div class="md:col-span-4 max-w-xs mx-auto md:mx-0 w-full space-y-3">
        <div class="aspect-[2/3] rounded-2xl overflow-hidden border border-slate-700 shadow-2xl">
          {render_book_picture(book, "w-full h-full object-cover", 480, 720, lazy=False)}
        </div>
        <button type="button" data-preview-audio="{esc(preview_url)}" data-preview-book="{esc(book['slug'])}" data-preview-idle="Listen 45s Chapter 1 Audio" aria-pressed="false" class="w-full px-4 py-3 rounded-xl bg-nordic-800 hover:bg-nordic-700 border border-amber-500/40 text-amber-300 font-semibold text-xs inline-flex items-center justify-center gap-2 min-h-[44px] transition-colors">
          <svg class="w-4 h-4 shrink-0" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>
          <span data-preview-text>Listen 45s Chapter 1 Audio</span>
        </button>
      </div>

      <div class="md:col-span-8 space-y-5">
        <div class="flex flex-wrap items-center gap-2">
          <span class="px-3 py-1 rounded-full border text-xs font-semibold {pill_cls}">{esc(book['level_pill'])}</span>
          <span class="px-3 py-1 rounded-full bg-nordic-800 border border-slate-700 text-xs text-slate-300">{esc(book['du_module'])}</span>
        </div>

        <div class="space-y-1.5">
          <h1 class="text-3xl sm:text-5xl font-bold text-white leading-tight" lang="da">{esc(book['danish_title'])}</h1>
          <p class="text-lg text-amber-300 font-medium">{esc(book['english_title'])}</p>
          <p class="text-xs text-slate-400">By {esc(book['author'])} • {esc(book['chapters_summary'])} • {esc(book['audio_summary'])}</p>
        </div>

        <p class="text-sm sm:text-base text-slate-300 font-serif-body leading-relaxed">{esc(book['long_desc'])}</p>

        <ul class="space-y-2 text-sm text-slate-200">
{highlights_html}
        </ul>

        <div class="flex flex-wrap gap-3 pt-1">
          <a href="https://www.amazon.com/dp/{esc(asin)}" data-amazon-asin="{esc(asin)}" target="_blank" rel="noopener noreferrer" class="px-6 py-3.5 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-sm tracking-wide transition-all shadow-lg shadow-amber-500/20 min-h-[46px] inline-flex items-center">
            Read on Kindle (<span data-amazon-store-label>Amazon</span>) →
          </a>
          {pb_btn}
          <a href="{esc(book['audio_page_path'])}" class="px-5 py-3.5 rounded-xl bg-nordic-800 hover:bg-nordic-700 border border-amber-500/35 text-amber-300 font-semibold text-sm min-h-[46px] inline-flex items-center">
            ▶ Free Full Audio Companion
          </a>
        </div>

        {render_store_switcher_bar(f"book-store-{book['slug']}")}
      </div>
    </section>

    <!-- Try Chapter 1 Right Now -->
    <section id="sample" class="scroll-mt-24 rounded-3xl bg-nordic-950/80 border border-slate-800 p-6 sm:p-8 space-y-5">
      <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div class="space-y-1">
          <div class="text-xs uppercase tracking-widest text-amber-400 font-semibold">Try Before You Buy • Level Self-Test</div>
          <h2 class="text-2xl font-bold text-white" lang="da">{esc(excerpt.get('chapter_title', book['danish_title']))}</h2>
          <p class="text-xs text-slate-400">Read these real opening lines from the book—if you can follow 75%+ with the glossary hints, this level is a great match.</p>
        </div>
        <button type="button" data-preview-audio="{esc(preview_url)}" data-preview-book="{esc(book['slug'])}" data-preview-idle="▶ Hear This Excerpt (45s)" aria-pressed="false" class="px-4 py-2.5 rounded-xl bg-nordic-800 hover:bg-nordic-700 border border-amber-500/40 text-amber-300 font-semibold text-xs inline-flex items-center gap-2 min-h-[42px] shrink-0">
          <span data-preview-text>▶ Hear This Excerpt (45s)</span>
        </button>
      </div>

      <div class="space-y-3">
{render_sample_excerpt_blocks(book, f"page-{book['slug']}")}
      </div>
    </section>

    <!-- Other Levels / Next Books -->
    <section class="space-y-4">
      <h2 class="text-xl font-bold text-white">Explore Other Levels in the Collection</h2>
      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
{chr(10).join(other_links)}
      </div>
    </section>

{render_inline_signup_card(
    site,
    source_tag=f"book-{book['slug']}",
    heading="Want a Free Starter Alert for Upcoming Titles?",
    subcopy="Get notified when Hvem er jeg? Book 3 (Avisen) and our next B1+ Graded Classic launch.",
)}
  </main>

{render_footer(site)}

  <script src="/js/site-nav.js"></script>
  <script src="/js/amazon-router.js"></script>
  <script src="/js/audio-player.js"></script>
{render_signup_script()}
</body>
</html>
"""


def build_privacy_page(catalog: dict[str, Any]) -> str:
    esc = html.escape
    site = catalog["site"]
    return f"""<!DOCTYPE html>
<html lang="en" class="dark">
<head>
{render_head(
    site=site,
    title="Privacy Policy | Izaline Book Collection",
    description="GDPR-compliant privacy policy for izaline.eu covering hosting, Cloudflare R2 media delivery, cookieless Umami analytics, Formspree reader alerts, and local browser storage.",
    canonical_path="/privacy.html",
)}
</head>
<body class="bg-nordic-950 text-slate-200 antialiased min-h-screen flex flex-col selection:bg-amber-500/30 selection:text-amber-300">

{render_header(active="privacy")}

  <main id="main-content" class="flex-grow max-w-3xl w-full mx-auto px-4 sm:px-6 py-12 space-y-8">
    <header class="space-y-2 border-b border-slate-800 pb-6">
      <div class="text-xs uppercase tracking-widest text-amber-400 font-semibold">Legal &amp; GDPR Transparency</div>
      <h1 class="text-3xl sm:text-4xl font-bold text-white">Privacy Policy</h1>
      <p class="text-xs text-slate-400">Last updated: January 2, 2027 • Data Controller: {esc(site['name'])} ({esc(site['location'])}) • Contact: <a href="mailto:{esc(site['contact_email'])}" class="text-amber-400 underline">{esc(site['contact_email'])}</a></p>
    </header>

    <section class="space-y-3 text-sm text-slate-300 leading-relaxed">
      <h2 class="text-xl font-bold text-white">1. Our Privacy-First Approach</h2>
      <p>Izaline Book Collection (<strong class="text-white">izaline.eu</strong>) is designed to work with <strong class="text-white">zero user accounts, zero advertising trackers, zero tracking cookies, and zero third-party font or CSS CDNs</strong>. All fonts and stylesheets are self-hosted directly on izaline.eu so your IP address is never shared with Google Fonts or external UI CDNs.</p>
    </section>

    <section class="space-y-3 text-sm text-slate-300 leading-relaxed">
      <h2 class="text-xl font-bold text-white">2. Information You Voluntarily Provide</h2>
      <ul class="list-disc pl-5 space-y-2">
        <li><strong class="text-white">Reader Release List (Formspree):</strong> If you submit your email address to receive new book launch alerts, your email is transmitted over HTTPS to <strong class="text-white">Formspree Inc.</strong> (United States, safeguarded under EU Standard Contractual Clauses) and used exclusively to notify you of new Izaline releases. Legal basis: your explicit consent (GDPR Art. 6(1)(a)). You may withdraw consent or request deletion anytime by emailing <a href="mailto:{esc(site['contact_email'])}" class="text-amber-400 underline">{esc(site['contact_email'])}</a>.</li>
        <li><strong class="text-white">Direct Email Inquiries:</strong> Emails sent to <code class="text-amber-300">{esc(site['contact_email'])}</code> are processed via ProtonMail (Switzerland/EU) solely to answer your message (GDPR Art. 6(1)(f)).</li>
      </ul>
    </section>

    <section class="space-y-3 text-sm text-slate-300 leading-relaxed">
      <h2 class="text-xl font-bold text-white">3. Infrastructure &amp; Cookieless Analytics Processors</h2>
      <ul class="list-disc pl-5 space-y-2">
        <li><strong class="text-white">GitHub Pages / Fastly (Website Hosting):</strong> Serves static pages of izaline.eu and processes standard HTTP server logs (IP address, request path, user agent) strictly for security and delivery (GDPR Art. 6(1)(f)).</li>
        <li><strong class="text-white">Cloudflare Inc. (Audio Streaming — EU/WEUR R2 Bucket):</strong> Streams companion MP3 audiobooks from our Western Europe R2 storage bucket via Cloudflare's edge network for fast, reliable audio playback (GDPR Art. 6(1)(f)).</li>
        <li><strong class="text-white">Umami Cloud (Cookieless Analytics):</strong> Measures aggregate, anonymous usage statistics (pageviews, language-learning interactions such as audio plays, quiz completions, and outbound Amazon marketplace clicks) <strong class="text-white">without cookies, cross-site tracking, or personal profiling</strong> (GDPR Art. 6(1)(f)).</li>
        <li><strong class="text-white">Amazon Storefront Links:</strong> Our client-side marketplace router uses only your browser's built-in language and timezone settings locally on your device (zero GeoIP lookups) to link to your regional Amazon store. Clicking an Amazon link leaves izaline.eu and is governed by Amazon's privacy policy.</li>
      </ul>
    </section>

    <section class="space-y-3 text-sm text-slate-300 leading-relaxed">
      <h2 class="text-xl font-bold text-white">4. Local Browser Storage (<code class="text-amber-300">localStorage</code>)</h2>
      <p>To improve your study experience without creating an account, izaline.eu stores lightweight preferences strictly on your own device (never sent to our servers):</p>
      <ul class="list-disc pl-5 space-y-1.5">
        <li><code class="text-amber-300">izaline_known_words_v1</code>, <code class="text-amber-300">izaline_word_hits_v1</code>, <code class="text-amber-300">izaline_words_highscores_v1</code>: Your Top 300 Core Words mastery and game high scores.</li>
        <li><code class="text-amber-300">izaline_audio_state_v1_*</code>: Your last played chapter, timestamp, and playback speed in each audiobook portal.</li>
        <li><code class="text-amber-300">izaline_amazon_store_v1</code>: Your chosen Amazon storefront if you manually select one in our Store Switcher.</li>
      </ul>
      <p>You can clear these anytime via your browser settings or the Reset button in the Core Words trainer.</p>
    </section>

    <section class="space-y-3 text-sm text-slate-300 leading-relaxed">
      <h2 class="text-xl font-bold text-white">5. Social Media Channels &amp; Automated Publishing</h2>
      <p>Izaline Book Collection operates daily Danish learning channels under <strong class="text-white">{esc(site['social_brand'])}</strong> on <strong class="text-white">Facebook, Instagram, TikTok, and YouTube</strong>. We use official Meta and YouTube publishing APIs exclusively to publish our own educational carousels, reels, and vocabulary comments on our owned pages. We do not scrape, harvest, or store personal data from social media followers or commenters.</p>
    </section>

    <section class="space-y-3 text-sm text-slate-300 leading-relaxed">
      <h2 class="text-xl font-bold text-white">6. Your GDPR Rights (EU/EEA Residents)</h2>
      <p>Under the EU General Data Protection Regulation (GDPR), you have the right to access, rectify, erase, restrict, or object to the processing of your personal data, and to lodge a complaint with your local supervisory authority (in Denmark: <em>Datatilsynet</em>). To exercise any right, email <a href="mailto:{esc(site['contact_email'])}" class="text-amber-400 underline">{esc(site['contact_email'])}</a>—we respond within 30 days.</p>
    </section>
  </main>

{render_footer(site)}

  <script src="/js/site-nav.js"></script>
</body>
</html>
"""


def build_404_page(catalog: dict[str, Any]) -> str:
    site = catalog["site"]
    return f"""<!DOCTYPE html>
<html lang="en" class="dark">
<head>
{render_head(
    site=site,
    title="Page Not Found | Izaline Book Collection",
    description="The page you are looking for could not be found on izaline.eu. Explore our Danish graded readers, free companion audio, daily easy news, and Top 300 words.",
    canonical_path="/404.html",
    noindex=True,
)}
</head>
<body class="bg-nordic-950 text-slate-100 antialiased min-h-screen flex flex-col selection:bg-amber-500/30 selection:text-amber-300">

{render_header(active="")}

  <main id="main-content" class="flex-grow flex items-center justify-center px-4 py-16">
    <div class="max-w-lg w-full text-center space-y-6 rounded-3xl bg-nordic-900/90 border border-slate-800 p-8 sm:p-10 shadow-2xl">
      <div class="text-xs uppercase tracking-widest text-amber-400 font-semibold">404 • Side ikke fundet</div>
      <h1 class="text-3xl sm:text-4xl font-bold text-white">This Page Has Vanished Into the Copenhagen Fog</h1>
      <p class="text-sm text-slate-300 font-serif-body leading-relaxed">
        The link you followed may have moved. Jump straight back into our books, free companion audio, daily easy news, or core Danish words:
      </p>
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2">
        <a href="/" class="px-4 py-3 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs min-h-[44px] inline-flex items-center justify-center">Home &amp; Book Catalog</a>
        <a href="/audio/" class="px-4 py-3 rounded-xl bg-nordic-800 hover:bg-nordic-700 border border-slate-700 text-slate-100 font-semibold text-xs min-h-[44px] inline-flex items-center justify-center">Free Audio Library</a>
        <a href="/news/" class="px-4 py-3 rounded-xl bg-nordic-800 hover:bg-nordic-700 border border-slate-700 text-slate-100 font-semibold text-xs min-h-[44px] inline-flex items-center justify-center">Easy Danish Daily News</a>
        <a href="/words/" class="px-4 py-3 rounded-xl bg-nordic-800 hover:bg-nordic-700 border border-slate-700 text-slate-100 font-semibold text-xs min-h-[44px] inline-flex items-center justify-center">Top 300 Core Words</a>
      </div>
    </div>
  </main>

{render_footer(site)}

  <script src="/js/site-nav.js"></script>
</body>
</html>
"""


def main() -> None:
    catalog = load_catalog()

    (SITE_ROOT / "index.html").write_text(build_homepage(catalog), encoding="utf-8")
    (SITE_ROOT / "audio").mkdir(parents=True, exist_ok=True)
    (SITE_ROOT / "audio" / "index.html").write_text(build_audio_hub(catalog), encoding="utf-8")

    for book in catalog["books"]:
        audio_dir = SITE_ROOT / "audio" / book["slug"]
        audio_dir.mkdir(parents=True, exist_ok=True)
        (audio_dir / "index.html").write_text(build_audio_portal(book, catalog), encoding="utf-8")

        book_dir = SITE_ROOT / "books" / book["book_slug"]
        book_dir.mkdir(parents=True, exist_ok=True)
        (book_dir / "index.html").write_text(build_book_landing_page(book, catalog), encoding="utf-8")

    (SITE_ROOT / "privacy.html").write_text(build_privacy_page(catalog), encoding="utf-8")
    (SITE_ROOT / "404.html").write_text(build_404_page(catalog), encoding="utf-8")

    urls = write_dynamic_sitemap(SITE_ROOT, catalog["site"]["base_url"])
    print(f"[✓] Built core site pages (index, /audio/, {len(catalog['books'])} audio portals, {len(catalog['books'])} /books/ pages, privacy, 404) + sitemap.xml ({len(urls)} URLs)")


if __name__ == "__main__":
    main()
