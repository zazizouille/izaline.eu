#!/usr/bin/env python3
"""
Shared HTML Partials, SEO/OG/CSP <head>, Navigation, Footer, Store Switcher,
Inline Signup Card, and Dynamic Sitemap Builder for Izaline Book Collection.
Single source of truth imported by build_site.py, build_news_site.py, and build_words_site.py.
"""

from __future__ import annotations

import datetime
import html
import json
from pathlib import Path
from typing import Any

SITE_ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = SITE_ROOT / "data" / "catalog.json"

CSP_CONTENT = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline' https://cloud.umami.is; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: https://izaline.eu https://media.izaline-studios.workers.dev https://media.izaline.eu; "
    "media-src 'self' https://media.izaline-studios.workers.dev https://media.izaline.eu; "
    "font-src 'self'; "
    "connect-src 'self' https://cloud.umami.is https://*.umami.is https://*.umami.dev https://formspree.io https://media.izaline-studios.workers.dev https://media.izaline.eu; "
    "form-action 'self' https://formspree.io; "
    "base-uri 'self'; "
    "object-src 'none'"
)


def load_catalog() -> dict[str, Any]:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def get_primary_asin(book: dict[str, Any], lang: str = "en") -> str:
    editions = book.get("editions") or {}
    ed = editions.get(lang) or next(iter(editions.values()), {})
    return str(ed.get("asin", ""))


def get_paperback_asin(book: dict[str, Any], lang: str = "en") -> str | None:
    editions = book.get("editions") or {}
    ed = editions.get(lang) or next(iter(editions.values()), {})
    return ed.get("paperback_asin")


def render_head(
    *,
    site: dict[str, Any],
    title: str,
    description: str,
    canonical_path: str,
    og_type: str = "website",
    og_image_path: str | None = None,
    keywords: list[str] | None = None,
    json_ld: list[dict[str, Any]] | None = None,
    noindex: bool = False,
) -> str:
    esc = html.escape
    base = site["base_url"].rstrip("/")
    canonical_url = f"{base}{canonical_path}" if canonical_path.startswith("/") else canonical_path
    og_img = og_image_path or site["og_image"]
    if og_img.startswith("/"):
        og_img = f"{base}{og_img}"

    kw_tag = (
        f'  <meta name="keywords" content="{esc(", ".join(keywords))}">\n'
        if keywords
        else ""
    )
    robots_tag = '  <meta name="robots" content="noindex,follow">\n' if noindex else ""

    ld_blocks = []
    for obj in json_ld or []:
        raw_json = json.dumps(obj, ensure_ascii=False, indent=2).replace("</", "<\\/")
        ld_blocks.append(f'  <script type="application/ld+json">\n{raw_json}\n  </script>')
    ld_html = ("\n" + "\n".join(ld_blocks)) if ld_blocks else ""

    return f"""  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="{esc(CSP_CONTENT)}">
  <meta name="referrer" content="strict-origin-when-cross-origin">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
{kw_tag}{robots_tag}  <link rel="canonical" href="{esc(canonical_url)}">
  <link rel="alternate" type="application/rss+xml" title="Izaline Easy Danish News" href="{base}/news/feed.xml">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="icon" href="/favicon.ico" sizes="any">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png">
  <meta name="theme-color" content="#0a0d14">

  <meta property="og:site_name" content="{esc(site['name'])}">
  <meta property="og:type" content="{esc(og_type)}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:url" content="{esc(canonical_url)}">
  <meta property="og:image" content="{esc(og_img)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(title)}">
  <meta name="twitter:description" content="{esc(description)}">
  <meta name="twitter:image" content="{esc(og_img)}">

  <link rel="stylesheet" href="/css/site.min.css">
  <script defer src="https://cloud.umami.is/script.js" data-website-id="{esc(site['umami_website_id'])}"></script>{ld_html}"""


def render_header(active: str = "home") -> str:
    def link_cls(key: str) -> str:
        if active == key:
            return "text-amber-400 font-semibold"
        return "text-slate-300 hover:text-amber-400 transition-colors"

    def aria_cur(key: str) -> str:
        return ' aria-current="page"' if active == key else ""

    return f"""  <a href="#main-content" class="skip-link">Skip to main content</a>
  <header class="border-b border-slate-800/80 bg-nordic-900/95 backdrop-blur-md sticky top-0 z-50">
    <div class="max-w-6xl mx-auto px-4 sm:px-6 h-16 sm:h-20 flex items-center justify-between gap-3">
      <a href="/" class="flex items-center gap-2.5 sm:gap-3 group shrink-0 min-w-0">
        <div class="w-9 h-9 sm:w-10 sm:h-10 rounded-lg bg-gradient-to-br from-amber-500 to-amber-700 flex items-center justify-center font-cinzel font-bold text-slate-950 text-lg sm:text-xl shadow-lg shadow-amber-500/10 group-hover:scale-105 transition-transform shrink-0" aria-hidden="true">
          I
        </div>
        <div class="leading-tight">
          <span class="font-cinzel text-base sm:text-lg tracking-wider font-bold text-slate-100 block whitespace-nowrap group-hover:text-amber-400 transition-colors">IZALINE</span>
          <span class="text-[9px] sm:text-[10px] tracking-widest uppercase text-slate-400 block whitespace-nowrap -mt-0.5">Book Collection</span>
        </div>
      </a>

      <nav class="hidden lg:flex items-center gap-6 text-sm font-medium" aria-label="Main navigation">
        <a href="/#books" class="{link_cls('books')}"{aria_cur('books')}>Original Series</a>
        <a href="/#classics" class="{link_cls('classics')}"{aria_cur('classics')}>Classics</a>
        <a href="/audio/" class="{link_cls('audio')} flex items-center gap-1.5"{aria_cur('audio')}>
          <svg class="w-4 h-4 text-amber-400" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15.536 8.464a5 5 0 010 7.072m2.828-9.9a9 9 0 010 12.728M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z"/></svg>
          <span>Free Audio</span>
        </a>
        <a href="/news/" class="{link_cls('news')}"{aria_cur('news')}>Daily News</a>
        <a href="/words/" class="{link_cls('words')}"{aria_cur('words')}>Core Words</a>
        <a href="/#about" class="text-slate-300 hover:text-amber-400 transition-colors">About</a>
      </nav>

      <div class="flex items-center gap-2 shrink-0">
        <a href="/audio/" class="px-3 sm:px-4 py-2 min-h-[40px] rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-950 font-semibold text-xs tracking-wide transition-all shadow-md shadow-amber-500/20 flex items-center gap-1.5 whitespace-nowrap">
          <svg class="w-3.5 h-3.5 shrink-0" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>
          <span>Listen Free</span>
        </a>
        <button type="button" id="mobile-nav-toggle" class="lg:hidden min-w-[44px] min-h-[44px] rounded-lg bg-nordic-800 hover:bg-nordic-700 border border-slate-700 text-slate-200 flex items-center justify-center transition-colors" aria-label="Toggle navigation menu" aria-expanded="false" aria-controls="mobile-nav-drawer">
          <svg id="mobile-nav-open-icon" class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16"/></svg>
          <svg id="mobile-nav-close-icon" class="w-5 h-5 hidden" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/></svg>
        </button>
      </div>
    </div>

    <!-- Unified Mobile Drawer -->
    <nav id="mobile-nav-drawer" class="hidden lg:hidden border-t border-slate-800 bg-nordic-950/95 px-4 py-4 space-y-1.5" aria-label="Mobile navigation">
      <a href="/#books" class="block px-3.5 py-2.5 rounded-xl text-sm font-medium {link_cls('books')} hover:bg-nordic-800">Original Series (A1–A2)</a>
      <a href="/#classics" class="block px-3.5 py-2.5 rounded-xl text-sm font-medium {link_cls('classics')} hover:bg-nordic-800">Graded Classics (B1+)</a>
      <a href="/audio/" class="block px-3.5 py-2.5 rounded-xl text-sm font-medium {link_cls('audio')} hover:bg-nordic-800">Free Audio Companion Library</a>
      <a href="/news/" class="block px-3.5 py-2.5 rounded-xl text-sm font-medium {link_cls('news')} hover:bg-nordic-800">Easy Danish Daily News</a>
      <a href="/words/" class="block px-3.5 py-2.5 rounded-xl text-sm font-medium {link_cls('words')} hover:bg-nordic-800">Top 300 Core Danish Words</a>
      <a href="/#about" class="block px-3.5 py-2.5 rounded-xl text-sm font-medium text-slate-300 hover:text-amber-400 hover:bg-nordic-800">About Izaline</a>
    </nav>
  </header>"""


def render_footer(site: dict[str, Any], extra_bottom_pad: bool = False) -> str:
    esc = html.escape
    s = site["socials"]
    pad_cls = "pb-36 sm:pb-32 pt-10" if extra_bottom_pad else "py-10"
    return f"""  <footer id="contact" class="border-t border-slate-800 bg-nordic-950 text-slate-400 text-xs {pad_cls} mt-auto">
    <div class="max-w-6xl mx-auto px-4 sm:px-6 space-y-6">
      <div class="flex flex-col md:flex-row items-center justify-between gap-6">
        <div class="space-y-1 text-center md:text-left">
          <div class="font-cinzel text-slate-100 font-bold text-sm tracking-wider">IZALINE BOOK COLLECTION</div>
          <div class="text-slate-400">© {site['copyright_year']} {esc(site['name'])}. {esc(site['dbc_note'])}.</div>
          <div class="text-slate-400">Daily Danish news &amp; learning reels on <span class="text-amber-400 font-medium">{esc(site['social_brand'])}</span>.</div>
        </div>

        <nav class="flex flex-wrap items-center justify-center gap-x-5 gap-y-2.5" aria-label="Footer navigation">
          <a href="/" class="hover:text-amber-400 transition-colors">Home</a>
          <a href="/#books" class="hover:text-amber-400 transition-colors">Books</a>
          <a href="/audio/" class="hover:text-amber-400 transition-colors">Audio Library</a>
          <a href="/news/" class="hover:text-amber-400 transition-colors">Daily News</a>
          <a href="/words/" class="hover:text-amber-400 transition-colors">Core Words</a>
          <a href="/news/feed.xml" class="hover:text-amber-400 transition-colors">RSS Feed</a>
          <a href="/privacy.html" class="hover:text-amber-400 transition-colors">Privacy Policy</a>
          <a href="mailto:{esc(site['contact_email'])}" class="hover:text-amber-400 transition-colors inline-flex items-center gap-1.5">
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"/></svg>
            {esc(site['contact_email'])}
          </a>
        </nav>

        <div class="flex items-center gap-3">
          <a href="{esc(s['facebook'])}" target="_blank" rel="noopener noreferrer" aria-label="Easy Danish Mysteries on Facebook" title="Facebook" data-umami-event="social-facebook" class="p-2 rounded-lg text-slate-400 hover:text-amber-400 hover:bg-nordic-900 transition-colors">
            <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path d="M22 12c0-5.523-4.477-10-10-10S2 6.477 2 12c0 4.991 3.657 9.128 8.438 9.878v-6.987h-2.54V12h2.54V9.797c0-2.506 1.492-3.89 3.777-3.89 1.094 0 2.238.195 2.238.195v2.46h-1.26c-1.243 0-1.63.771-1.63 1.562V12h2.773l-.443 2.89h-2.33v6.988C18.343 21.128 22 16.991 22 12z"/></svg>
          </a>
          <a href="{esc(s['instagram'])}" target="_blank" rel="noopener noreferrer" aria-label="Easy Danish Mysteries on Instagram" title="Instagram" data-umami-event="social-instagram" class="p-2 rounded-lg text-slate-400 hover:text-amber-400 hover:bg-nordic-900 transition-colors">
            <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zm0-2.163c-3.259 0-3.667.014-4.947.072-4.358.2-6.78 2.618-6.98 6.98-.059 1.281-.073 1.689-.073 4.948 0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98 1.281.058 1.689.072 4.948.072 3.259 0 3.668-.014 4.948-.072 4.354-.2 6.782-2.618 6.979-6.98.059-1.28.073-1.689.073-4.948 0-3.259-.014-3.667-.072-4.947-.196-4.354-2.617-6.78-6.979-6.98-1.281-.059-1.69-.073-4.949-.073zm0 5.838c-3.403 0-6.162 2.759-6.162 6.162s2.759 6.163 6.162 6.163 6.162-2.759 6.162-6.163c0-3.403-2.759-6.162-6.162-6.162zm0 10.162c-2.209 0-4-1.79-4-4 0-2.209 1.791-4 4-4s4 1.791 4 4c0 2.21-1.791 4-4 4zm6.406-11.845c-.796 0-1.441.645-1.441 1.44s.645 1.44 1.441 1.44c.795 0 1.439-.645 1.439-1.44s-.644-1.44-1.439-1.44z"/></svg>
          </a>
          <a href="{esc(s['tiktok'])}" target="_blank" rel="noopener noreferrer" aria-label="Easy Danish Mysteries on TikTok" title="TikTok" data-umami-event="social-tiktok" class="p-2 rounded-lg text-slate-400 hover:text-amber-400 hover:bg-nordic-900 transition-colors">
            <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path d="M19.59 6.69a4.83 4.83 0 01-3.77-4.25V2h-3.45v13.67a2.89 2.89 0 01-2.88 2.5 2.89 2.89 0 01-2.89-2.89 2.89 2.89 0 012.89-2.89c.28 0 .54.04.79.1v-3.5a6.37 6.37 0 00-.79-.05A6.34 6.34 0 003.15 15.2a6.34 6.34 0 006.34 6.34 6.34 6.34 0 006.34-6.34V8.81a8.26 8.26 0 004.76 1.5v-3.4a4.85 4.85 0 01-1-.22z"/></svg>
          </a>
          <a href="{esc(s['youtube'])}" target="_blank" rel="noopener noreferrer" aria-label="Easy Danish Mysteries on YouTube" title="YouTube" data-umami-event="social-youtube" class="p-2 rounded-lg text-slate-400 hover:text-amber-400 hover:bg-nordic-900 transition-colors">
            <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path d="M23.498 6.186a3.016 3.016 0 00-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 00.502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 002.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 002.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/></svg>
          </a>
        </div>
      </div>
    </div>
  </footer>"""


def render_book_picture(
    book: dict[str, Any],
    img_class: str = "w-full h-full object-cover",
    width: int = 480,
    height: int = 720,
    lazy: bool = True,
) -> str:
    esc = html.escape
    loading_attr = ' loading="lazy" decoding="async"' if lazy else ' decoding="async"'
    return (
        f'<picture>'
        f'<source srcset="{esc(book["cover_webp"])}" type="image/webp">'
        f'<img src="{esc(book["cover_jpg"])}" alt="{esc(book["cover_alt"])}" '
        f'width="{width}" height="{height}" class="{esc(img_class)}"{loading_attr}>'
        f'</picture>'
    )


def render_store_switcher_bar(select_id: str = "amazon-store-select") -> str:
    return f"""    <div class="rounded-2xl bg-nordic-800/80 border border-slate-700/70 px-4 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 text-xs">
      <div class="text-slate-300 leading-relaxed">
        <span class="font-semibold text-amber-400">Amazon Kindle Store:</span>
        <span>In Denmark? Pick the store where your Kindle account is registered (usually <strong class="text-white">.de</strong>, <strong class="text-white">.com</strong>, or <strong class="text-white">.co.uk</strong>).</span>
      </div>
      <div class="flex items-center gap-2 shrink-0">
        <label for="{select_id}" class="sr-only">Choose your Amazon Kindle marketplace</label>
        <select id="{select_id}" data-amazon-store-select class="bg-nordic-950 border border-slate-700 hover:border-amber-500/60 text-slate-100 text-xs font-medium rounded-lg px-3 py-2 min-h-[38px] cursor-pointer"></select>
      </div>
    </div>"""


def render_three_book_funnel_banner(
    books: list[dict[str, Any]],
    heading: str = "Ready for a Full Story in Easy Danish?",
    subtitle: str = "Choose the book that matches your level—every Kindle edition includes tap-to-translate glosses and a free full companion audiobook.",
) -> str:
    esc = html.escape
    cards = []
    for b in books:
        asin = get_primary_asin(b)
        pill_cls = (
            "bg-emerald-500/15 border-emerald-500/35 text-emerald-300"
            if b.get("accent") == "emerald"
            else "bg-amber-500/15 border-amber-500/35 text-amber-300"
        )
        cards.append(f"""        <div class="rounded-2xl bg-nordic-900/90 border border-slate-800 hover:border-amber-500/40 p-4 flex items-center gap-3.5 transition-all">
          <a href="{esc(b['book_page_path'])}" class="w-16 shrink-0 aspect-[2/3] rounded-lg overflow-hidden border border-slate-700 shadow-md block">
            {render_book_picture(b, "w-full h-full object-cover", 128, 192, lazy=True)}
          </a>
          <div class="min-w-0 flex-grow space-y-1.5">
            <span class="inline-block px-2 py-0.5 rounded-full border text-[10px] font-semibold {pill_cls}">{esc(b['cefr_badge'])}</span>
            <h3 class="text-sm font-bold text-white leading-snug">
              <a href="{esc(b['book_page_path'])}" class="hover:text-amber-400 transition-colors" lang="da">{esc(b['danish_title'])}</a>
            </h3>
            <p class="text-[11px] text-slate-400 truncate">{esc(b['english_title'])}</p>
            <div class="flex flex-wrap items-center gap-2 pt-0.5">
              <a href="https://www.amazon.com/dp/{esc(asin)}" data-amazon-asin="{esc(asin)}" target="_blank" rel="noopener noreferrer" class="px-2.5 py-1.5 rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-[11px] transition-all whitespace-nowrap">
                Read on Kindle
              </a>
              <a href="{esc(b['audio_page_path'])}" class="px-2.5 py-1.5 rounded-lg bg-nordic-950 hover:bg-nordic-800 border border-slate-700 text-slate-200 font-medium text-[11px] transition-all whitespace-nowrap">
                Free Audio
              </a>
            </div>
          </div>
        </div>""")

    return f"""    <section class="rounded-3xl bg-gradient-to-br from-nordic-800 to-nordic-900 border border-amber-500/30 p-6 sm:p-8 space-y-5 shadow-xl">
      <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div class="space-y-1.5 max-w-2xl">
          <div class="text-xs uppercase tracking-widest text-amber-400 font-semibold">Izaline Graded Readers</div>
          <h2 class="text-xl sm:text-2xl font-bold text-white">{esc(heading)}</h2>
          <p class="text-xs sm:text-sm text-slate-300 leading-relaxed">{esc(subtitle)}</p>
        </div>
        <a href="/audio/" class="text-xs font-semibold text-amber-400 hover:text-amber-300 whitespace-nowrap">Browse Audio Library →</a>
      </div>
      <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
{chr(10).join(cards)}
      </div>
      {render_store_switcher_bar("funnel-amazon-store-select")}
    </section>"""


def render_inline_signup_card(
    site: dict[str, Any],
    source_tag: str,
    heading: str = "Get New Danish Books & Free Audio Alerts",
    subcopy: str = "Be the first to know when Book 3 (Avisen) and the next Graded Classic launch. Zero spam — unsubscribe anytime.",
    section_id: str | None = None,
) -> str:
    esc = html.escape
    id_attr = f' id="{esc(section_id)}"' if section_id else ""
    form_id = f"signup-form-{source_tag}"
    email_id = f"signup-email-{source_tag}"
    status_id = f"signup-status-{source_tag}"
    return f"""    <section{id_attr} class="scroll-mt-24 rounded-3xl bg-nordic-800/70 border border-slate-700/80 p-6 sm:p-8 space-y-4">
      <div class="max-w-2xl space-y-1.5">
        <div class="text-xs uppercase tracking-widest text-amber-400 font-semibold">Reader List</div>
        <h2 class="text-xl sm:text-2xl font-bold text-white">{esc(heading)}</h2>
        <p class="text-xs sm:text-sm text-slate-300 leading-relaxed">{esc(subcopy)}</p>
      </div>
      <form id="{esc(form_id)}" action="{esc(site['formspree_endpoint'])}" method="POST" class="flex flex-col sm:flex-row gap-3 max-w-xl" data-izaline-signup="{esc(source_tag)}">
        <input type="hidden" name="_subject" value="Izaline Reader List ({esc(source_tag)})">
        <input type="hidden" name="source" value="{esc(source_tag)}">
        <label for="{esc(email_id)}" class="sr-only">Email address</label>
        <input id="{esc(email_id)}" name="email" type="email" required autocomplete="email" placeholder="you@example.com" class="flex-grow px-4 py-3 rounded-xl bg-nordic-950 border border-slate-700 text-sm text-white placeholder-slate-400 focus:border-amber-500 min-h-[44px]">
        <button type="submit" class="px-5 py-3 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs sm:text-sm tracking-wide transition-all shadow-lg shadow-amber-500/20 min-h-[44px] whitespace-nowrap">
          Notify Me
        </button>
      </form>
      <p id="{esc(status_id)}" class="text-xs text-slate-400" aria-live="polite">
        Processed via Formspree solely for Izaline release alerts. See our <a href="/privacy.html" class="text-amber-400 underline hover:text-amber-300">Privacy Policy</a>.
      </p>
    </section>"""


def render_signup_script() -> str:
    return """  <script>
    (function () {
      document.querySelectorAll('[data-izaline-signup]').forEach(function (form) {
        form.addEventListener('submit', function (e) {
          e.preventDefault();
          var source = form.getAttribute('data-izaline-signup') || 'site';
          var statusEl = document.getElementById('signup-status-' + source);
          var btn = form.querySelector('button[type="submit"]');
          if (btn) btn.disabled = true;
          if (statusEl) {
            statusEl.textContent = 'Sending...';
            statusEl.className = 'text-xs text-amber-300';
          }
          fetch(form.action, {
            method: 'POST',
            body: new FormData(form),
            headers: { Accept: 'application/json' }
          }).then(function (res) {
            if (!res.ok) throw new Error('HTTP ' + res.status);
            form.reset();
            if (statusEl) {
              statusEl.textContent = 'You are on the list! We will email you when the next Danish book & audio release drops.';
              statusEl.className = 'text-xs text-emerald-300 font-medium';
            }
            if (window.umami && typeof window.umami.track === 'function') {
              window.umami.track('waitlist-signup', { source: source, page: window.location.pathname || '/' });
            }
          }).catch(function () {
            if (statusEl) {
              statusEl.textContent = 'Could not submit right now. Please try again or email contact@izaline.eu.';
              statusEl.className = 'text-xs text-rose-300';
            }
          }).finally(function () {
            if (btn) btn.disabled = false;
          });
        });
      });
    })();
  </script>"""


def render_sample_excerpt_blocks(book: dict[str, Any], id_prefix: str) -> str:
    esc = html.escape
    excerpt = book.get("sample_excerpt") or {}
    lines = excerpt.get("lines") or []
    blocks = []
    for idx, line in enumerate(lines):
        panel_id = f"{id_prefix}-en-{idx}"
        gloss_chips = "".join(
            f'<span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-nordic-950 border border-slate-700 text-[11px]"><strong class="text-amber-300" lang="da">{esc(g["word"])}</strong><span class="text-slate-400">= {esc(g["meaning"])}</span></span>'
            for g in line.get("glosses") or []
        )
        blocks.append(f"""          <div class="p-4 rounded-xl bg-nordic-900/90 border border-slate-800 space-y-2">
            <p class="font-serif-body text-base text-slate-100 leading-relaxed" lang="da">{esc(line['da'])}</p>
            {f'<div class="flex flex-wrap gap-1.5 pt-0.5">{gloss_chips}</div>' if gloss_chips else ''}
            <button type="button" data-toggle-sample-en="{esc(panel_id)}" aria-expanded="false" class="text-[11px] font-semibold text-amber-400 hover:text-amber-300 transition-colors">
              Show English
            </button>
            <p id="{esc(panel_id)}" class="hidden text-xs sm:text-sm text-slate-300 pl-3 border-l-2 border-amber-500/40 leading-relaxed">{esc(line['en'])}</p>
          </div>""")
    return "\n".join(blocks)


def render_sample_modal(book: dict[str, Any], media_base_url: str) -> str:
    esc = html.escape
    asin = get_primary_asin(book)
    excerpt = book.get("sample_excerpt") or {}
    preview_url = f"{media_base_url.rstrip('/')}/{book['preview_track']}"
    return f"""  <div id="sample-modal-{esc(book['slug'])}" class="sample-modal-backdrop hidden fixed inset-0 z-50 bg-slate-950/85 backdrop-blur-sm p-4 flex items-center justify-center" role="dialog" aria-modal="true" aria-labelledby="sample-title-{esc(book['slug'])}">
    <div class="w-full max-w-2xl max-h-[88vh] overflow-y-auto rounded-3xl bg-nordic-950 border border-slate-700 shadow-2xl p-6 sm:p-8 space-y-5">
      <div class="flex items-start justify-between gap-4">
        <div class="space-y-1">
          <div class="text-xs uppercase tracking-widest text-amber-400 font-semibold">{esc(book['level_pill'])}</div>
          <h3 id="sample-title-{esc(book['slug'])}" class="text-xl sm:text-2xl font-bold text-white" lang="da">{esc(excerpt.get('chapter_title', book['danish_title']))}</h3>
          <p class="text-xs text-slate-400">{esc(excerpt.get('chapter_subtitle', book['english_title']))}</p>
        </div>
        <button type="button" data-close-sample class="min-w-[40px] min-h-[40px] rounded-xl bg-nordic-800 hover:bg-nordic-700 border border-slate-700 text-slate-200 flex items-center justify-center shrink-0" aria-label="Close sample preview">
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/></svg>
        </button>
      </div>

      <div class="flex flex-wrap items-center gap-2.5">
        <button type="button" data-preview-audio="{esc(preview_url)}" data-preview-book="{esc(book['slug'])}" data-preview-idle="Listen 45s Audio Preview" aria-pressed="false" class="px-4 py-2.5 rounded-xl bg-nordic-800 hover:bg-nordic-700 border border-amber-500/40 text-amber-300 font-semibold text-xs inline-flex items-center gap-2 min-h-[42px]">
          <svg class="w-4 h-4 shrink-0" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>
          <span data-preview-text>Listen 45s Audio Preview</span>
        </button>
        <a href="{esc(book['book_page_path'])}" class="text-xs font-semibold text-slate-300 hover:text-amber-400 underline">Full book details →</a>
      </div>

      <div class="space-y-3">
{render_sample_excerpt_blocks(book, f"modal-{book['slug']}")}
      </div>

      <div class="pt-3 border-t border-slate-800 flex flex-wrap items-center justify-between gap-3">
        <p class="text-xs text-slate-400">Could you follow that? You are ready for the full book.</p>
        <div class="flex flex-wrap gap-2">
          <a href="https://www.amazon.com/dp/{esc(asin)}" data-amazon-asin="{esc(asin)}" target="_blank" rel="noopener noreferrer" class="px-4 py-2.5 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs min-h-[42px] inline-flex items-center">
            Read on Kindle (<span data-amazon-store-label>Amazon</span>) →
          </a>
          <a href="{esc(book['audio_page_path'])}" class="px-4 py-2.5 rounded-xl bg-nordic-800 hover:bg-nordic-700 border border-slate-700 text-slate-200 font-semibold text-xs min-h-[42px] inline-flex items-center">
            Open Full Audio
          </a>
        </div>
      </div>
    </div>
  </div>"""


def write_dynamic_sitemap(site_dir: Path | None = None, base_url: str = "https://izaline.eu") -> list[str]:
    """
    Dynamically discover EVERY published HTML route under site_dir so no build script
    or Mac mini cron can ever drop /audio/, /books/, or a new title from sitemap.xml.
    """
    root = site_dir or SITE_ROOT
    base = base_url.rstrip("/")
    today = datetime.date.today().isoformat()
    entries: list[tuple[str, str, str, str]] = []

    def add(path: str, lastmod: str, freq: str, prio: str) -> None:
        entries.append((f"{base}{path}", lastmod, freq, prio))

    add("/", today, "weekly", "1.0")
    if (root / "audio" / "index.html").is_file():
        add("/audio/", today, "weekly", "0.9")
    for sub in sorted((root / "audio").iterdir()) if (root / "audio").is_dir() else []:
        if sub.is_dir() and (sub / "index.html").is_file():
            add(f"/audio/{sub.name}/", today, "monthly", "0.8")
    for sub in sorted((root / "books").iterdir()) if (root / "books").is_dir() else []:
        if sub.is_dir() and (sub / "index.html").is_file():
            add(f"/books/{sub.name}/", today, "monthly", "0.9")
    if (root / "words" / "index.html").is_file():
        add("/words/", today, "weekly", "0.9")
    if (root / "news" / "index.html").is_file():
        news_dirs = sorted(
            [p for p in (root / "news").iterdir() if p.is_dir() and (p / "index.html").is_file()],
            reverse=True,
        )
        latest_news = news_dirs[0].name[:10] if news_dirs and len(news_dirs[0].name) >= 10 else today
        add("/news/", latest_news, "daily", "0.9")
        for nd in news_dirs:
            d_str = nd.name[:10] if len(nd.name) >= 10 and nd.name[4] == "-" else today
            add(f"/news/{nd.name}/", d_str, "monthly", "0.8")
    if (root / "privacy.html").is_file():
        add("/privacy.html", today, "yearly", "0.3")

    url_blocks = [
        f"""  <url>
    <loc>{html.escape(loc)}</loc>
    <lastmod>{lastmod}</lastmod>
    <changefreq>{freq}</changefreq>
    <priority>{prio}</priority>
  </url>"""
        for loc, lastmod, freq, prio in entries
    ]
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(url_blocks)
        + "\n</urlset>\n"
    )
    (root / "sitemap.xml").write_text(xml, encoding="utf-8")
    return [e[0] for e in entries]
