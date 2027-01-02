#!/usr/bin/env python3
"""
Unified Static Generator for Izaline Top 300 Core Danish Words (/words/).
Fixes all audited QA, UX, performance, XSS, and WCAG 2.1 AA defects:
  - Fixes #71 (071-drikke-noun -> 'en drik (drikke)') & #63 (063-finde -> 'at finde (finder)')
  - Cancels pending Sprint/Listen nextQTimeout on finish, lobby reset, or tab switch
  - Deduplicates Listen & Pick distractors by unique Danish lemma (prevents twin drikke/lys buttons)
  - Shows per-tier category counts & handles 0-word Top 100 categories cleanly (1-click Top 300 switch)
  - Adds two-step confirmation on Reset progress
  - Renders Danish study targets in natural-case Lora/Inter (never all-caps Cinzel) with lang="da"
  - Lazy-renders #words-grid from WORDS_DATA (shrinks words/index.html from 756 KB -> ~75 KB!)
  - Full WCAG 2.1 AA ARIA (role="tab", aria-selected, keyboard flashcards, aria-live, slate-400 contrast)
"""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from site_partials import (
    SITE_ROOT,
    get_primary_asin,
    load_catalog,
    render_footer,
    render_head,
    render_header,
    render_inline_signup_card,
    render_signup_script,
    render_three_book_funnel_banner,
    write_dynamic_sitemap,
)

WORDS_DATA_PATH = SITE_ROOT / "data" / "words_catalog.json"
DBS_WORDS_CATALOG = SITE_ROOT.parent / "Danish book series" / "docs" / "curriculum" / "words_catalog.json"
WORDS_OUT_DIR = SITE_ROOT / "words"


def load_and_clean_words() -> list[dict[str, Any]]:
    src = WORDS_DATA_PATH if WORDS_DATA_PATH.is_file() else DBS_WORDS_CATALOG
    raw = json.loads(src.read_text(encoding="utf-8"))
    words: list[dict[str, Any]] = raw["words"] if isinstance(raw, dict) else raw

    cleaned = []
    for w in words:
        item = dict(w)
        if item["id"] == "071-drikke-noun" or (item["lemma"] == "drikke" and item["pos"] == "noun"):
            item["display"] = "en drik (drikke)"
            item["en"] = "drink / beverage"
        elif item["id"] == "063-finde" or (item["lemma"] == "finde" and item["display"].startswith("finde (")):
            item["display"] = "at finde (finder)"
        cleaned.append(item)

    WORDS_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    WORDS_DATA_PATH.write_text(
        json.dumps({"version": 2, "tiers": [100, 300], "count": len(cleaned), "words": cleaned}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return cleaned


def render_words_page(words: list[dict[str, Any]], catalog: dict[str, Any]) -> str:
    esc = html.escape
    site = catalog["site"]
    base = site["base_url"].rstrip("/")
    books = catalog["books"]
    book1_asin = get_primary_asin(books[0])
    book2_asin = get_primary_asin(books[1])

    categories: list[str] = []
    seen_cats: set[str] = set()
    for w in words:
        if w["category"] not in seen_cats:
            seen_cats.add(w["category"])
            categories.append(w["category"])

    # Include compact Top 25 preview in DefinedTermSet JSON-LD for strong SEO even with lazy DOM cards
    schema_obj = {
        "@context": "https://schema.org",
        "@type": "DefinedTermSet",
        "name": "Top 300 Most Common Danish Words (with Audio & Flashcards)",
        "description": "Interactive Danish vocabulary trainer featuring the Top 100 and Top 300 core Danish words with native pronunciation audio, flashcards, and listening games.",
        "inLanguage": ["da", "en"],
        "url": f"{base}/words/",
        "publisher": {"@type": "Organization", "name": site["name"], "url": base},
        "hasDefinedTerm": [
            {"@type": "DefinedTerm", "name": w["display"], "description": w["en"], "termCode": str(w["rank"])}
            for w in words[:25]
        ],
    }

    words_json = json.dumps(words, ensure_ascii=False).replace("</", "<\\/")
    categories_json = json.dumps(categories, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="en" class="dark">
<head>
{render_head(
    site=site,
    title="Top 300 Most Common Danish Words (Audio, Flashcards & Games) | Izaline Book Collection",
    description="Master the Top 100 and Top 300 most common Danish words with native pronunciation audio, progress tracking, flashcards, and listening mini-games.",
    canonical_path="/words/",
    keywords=["most common danish words", "300 danish words", "learn danish vocabulary", "danish flashcards with audio"],
    json_ld=[schema_obj],
)}
</head>
<body class="bg-nordic-900 text-slate-100 antialiased min-h-screen flex flex-col selection:bg-amber-500/30 selection:text-amber-300">

{render_header(active="words")}

  <main id="main-content" class="flex-grow max-w-6xl w-full mx-auto px-4 sm:px-6 py-8 sm:py-10 space-y-8">
    <!-- Hero + Tier Selector + Progress -->
    <section class="rounded-3xl bg-gradient-to-br from-nordic-800 to-nordic-900 border border-slate-700/80 p-6 sm:p-8 space-y-6 shadow-2xl">
      <div class="flex flex-col lg:flex-row lg:items-end justify-between gap-6">
        <div class="space-y-3 max-w-2xl">
          <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs font-semibold">
            Interactive Danish Vocabulary Trainer • A1
          </div>
          <h1 class="text-3xl sm:text-4xl font-bold text-white leading-tight">Most Common Danish Words</h1>
          <p class="text-sm sm:text-base text-slate-300 font-serif-body leading-relaxed">
            Build your Danish foundation word by word with native Copenhagen audio, progress tracking, flashcards, and quick listening games. Start with the <strong class="text-white">Top 100</strong> or master all <strong class="text-white">300 core words</strong> behind <em lang="da">Vågn op!</em>.
          </p>
        </div>

        <div class="space-y-2 shrink-0">
          <div class="text-[11px] uppercase tracking-widest text-slate-400 font-semibold">Vocabulary Set</div>
          <div class="inline-flex flex-wrap gap-2" role="group" aria-label="Word list size selector">
            <button type="button" data-tier="100" aria-pressed="true" class="tier-btn px-3.5 py-2 min-h-[40px] rounded-xl bg-amber-500 text-slate-950 border border-amber-400 text-xs font-bold transition-all shadow-md shadow-amber-500/20">
              Top 100
            </button>
            <button type="button" data-tier="300" aria-pressed="false" class="tier-btn px-3.5 py-2 min-h-[40px] rounded-xl bg-nordic-950 border border-slate-700 text-slate-200 text-xs font-semibold hover:border-amber-400 transition-all">
              Top 300 (Book 1)
            </button>
            <button type="button" data-tier="500" aria-pressed="false" class="tier-btn px-3.5 py-2 min-h-[40px] rounded-xl bg-nordic-950/60 border border-slate-700 text-slate-300 text-xs font-medium hover:border-slate-500 transition-all">
              Top 580 <span class="text-[10px] text-amber-400 ml-1">Soon</span>
            </button>
          </div>
        </div>
      </div>

      <!-- Coming Soon Drawer for Book 2 Expanded Vocabulary -->
      <div id="tier-500-banner" class="hidden p-4 rounded-2xl bg-nordic-950/90 border border-amber-500/30 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div class="space-y-1">
          <div class="text-xs font-bold text-amber-300 uppercase tracking-wider">Expanding to Book 2's ~580 Core Words</div>
          <p class="text-xs sm:text-sm text-slate-300"><em lang="da">Det forkerte hjem</em> (Book 2) is live on Kindle! We're adding its ~280 additional core words to this trainer soon—practice the Top 300 below or dive straight into Book 2.</p>
        </div>
        <div class="flex flex-wrap gap-2 shrink-0">
          <a href="https://www.amazon.com/dp/{esc(book2_asin)}" data-amazon-asin="{esc(book2_asin)}" target="_blank" rel="noopener noreferrer" class="px-4 py-2 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs whitespace-nowrap">
            Read Book 2 on Kindle
          </a>
          <a href="/books/det-forkerte-hjem/" class="px-4 py-2 rounded-xl bg-nordic-800 hover:bg-nordic-700 border border-slate-700 text-slate-200 font-semibold text-xs whitespace-nowrap">
            Preview Book 2 →
          </a>
        </div>
      </div>

      <!-- Progress Bar & Milestone -->
      <div class="p-4 rounded-2xl bg-nordic-950/80 border border-slate-800 space-y-2.5">
        <div class="flex flex-wrap items-center justify-between gap-2 text-xs">
          <span class="font-semibold text-white" id="progress-label" aria-live="polite">You know 0 / 100 core words (0%)</span>
          <span class="text-amber-300 font-medium" id="milestone-label">Mark words you know as you go (saved in this browser)</span>
        </div>
        <div class="w-full h-2.5 rounded-full bg-slate-900 overflow-hidden">
          <div id="progress-bar" class="h-full bg-gradient-to-r from-amber-500 to-emerald-400 transition-all duration-300" style="width: 0%"></div>
        </div>
        <div id="milestone-card" class="hidden mt-3 p-4 rounded-xl bg-gradient-to-r from-emerald-950/70 to-nordic-900 border border-emerald-500/40 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div class="space-y-1">
            <div id="milestone-card-title" class="text-sm font-bold text-emerald-300">Top 100 Core Danish Words Mastered!</div>
            <p id="milestone-card-desc" class="text-xs text-slate-300">You know all 100 survival Danish words. Ready to level up to the full 300-word vocabulary of Vågn op?</p>
          </div>
          <div class="flex flex-wrap items-center gap-2 shrink-0">
            <button type="button" id="milestone-primary-btn" class="px-3.5 py-2 rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs transition-all">
              Unlock Top 300 →
            </button>
            <a id="milestone-book-link" href="https://www.amazon.com/dp/{esc(book1_asin)}" data-amazon-asin="{esc(book1_asin)}" target="_blank" rel="noopener noreferrer" class="hidden px-3.5 py-2 rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs transition-all">
              Read Vågn op on Kindle
            </a>
            <button type="button" id="milestone-share-btn" class="px-3 py-2 rounded-lg bg-nordic-950 hover:bg-nordic-800 border border-slate-700 text-slate-200 font-semibold text-xs transition-all">
              Share Result
            </button>
          </div>
        </div>
      </div>
    </section>

    <!-- Mode Tabs (WCAG ARIA tablist) -->
    <div class="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-4">
      <div class="inline-flex rounded-xl bg-nordic-950 p-1 border border-slate-800" role="tablist" aria-label="Study mode">
        <button type="button" role="tab" id="tab-games" aria-selected="true" aria-controls="panel-games" data-mode="games" class="mode-tab px-4 py-2 min-h-[38px] rounded-lg bg-amber-500 text-slate-950 font-bold text-xs transition-all">
          Mini-Games
        </button>
        <button type="button" role="tab" id="tab-flashcards" aria-selected="false" aria-controls="panel-flashcards" data-mode="flashcards" class="mode-tab px-4 py-2 min-h-[38px] rounded-lg text-slate-300 hover:text-white font-semibold text-xs transition-all">
          Flashcards
        </button>
        <button type="button" role="tab" id="tab-browse" aria-selected="false" aria-controls="panel-browse" data-mode="browse" class="mode-tab px-4 py-2 min-h-[38px] rounded-lg text-slate-300 hover:text-white font-semibold text-xs transition-all">
          Word List (100)
        </button>
      </div>
      <div class="text-xs text-slate-400" id="active-pool-count" aria-live="polite">100 words in active deck</div>
    </div>

    <!-- Dynamic Tier-Aware Category Filters -->
    <section class="space-y-2" aria-label="Word category filters">
      <div id="cat-pills-wrap" class="flex items-center gap-2 overflow-x-auto no-scrollbar pb-1 sm:flex-wrap sm:overflow-visible"></div>
      <div id="small-cat-notice" class="hidden rounded-xl bg-amber-500/10 border border-amber-500/30 px-4 py-2.5 text-xs text-amber-200 flex flex-wrap items-center justify-between gap-2">
        <span id="small-cat-notice-text"></span>
        <button type="button" id="switch-to-300-btn" class="px-3 py-1 rounded-lg bg-amber-500 text-slate-950 font-bold text-xs">Switch to Top 300</button>
      </div>
    </section>

    <!-- MODE 1: MINI-GAMES -->
    <section id="panel-games" role="tabpanel" aria-labelledby="tab-games" class="max-w-2xl mx-auto space-y-6 py-2">
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <button type="button" data-game="sprint" aria-pressed="true" class="game-select-btn p-4 rounded-2xl bg-amber-500/15 border border-amber-500 text-left space-y-1 transition-all">
          <div class="text-sm font-bold text-amber-300"><span aria-hidden="true">⚡ </span>60-Second Word Sprint</div>
          <div class="text-xs text-slate-300">Match Danish words to English before the timer hits zero.</div>
        </button>
        <button type="button" data-game="listen" aria-pressed="false" class="game-select-btn p-4 rounded-2xl bg-nordic-800/70 border border-slate-700 text-left space-y-1 transition-all">
          <div class="text-sm font-bold text-white"><span aria-hidden="true">🎧 </span>Listen &amp; Pick (10 Rounds)</div>
          <div class="text-xs text-slate-300">Hear spoken Danish and pick the exact word you heard.</div>
        </button>
      </div>

      <div class="rounded-3xl bg-nordic-800/80 border border-slate-700/80 p-6 sm:p-8 space-y-5 shadow-xl">
        <div class="flex flex-wrap items-center justify-between gap-3 text-xs">
          <div class="flex items-center gap-2.5">
            <span id="game-stat-1" class="px-3 py-1 rounded-full bg-nordic-950 border border-slate-700 text-amber-300 font-semibold">Ready</span>
            <span id="game-stat-2" class="px-3 py-1 rounded-full bg-nordic-950 border border-slate-700 text-slate-300 font-semibold">Streak: 0</span>
          </div>
          <div class="flex items-center gap-4">
            <label class="inline-flex items-center gap-1.5 text-slate-300 cursor-pointer select-none">
              <input id="game-unknown-only" type="checkbox" class="rounded border-slate-600 bg-nordic-950 text-amber-500">
              <span>Only words I'm learning</span>
            </label>
            <span id="game-best" class="text-slate-400 font-mono">Best: 0</span>
          </div>
        </div>

        <div id="game-stage" class="space-y-5 text-center"></div>
        <div id="game-feedback" class="hidden min-h-[24px] text-xs font-semibold text-center pt-3 border-t border-slate-800/70" aria-live="polite"></div>
      </div>
    </section>

    <!-- MODE 2: FLASHCARDS -->
    <section id="panel-flashcards" role="tabpanel" aria-labelledby="tab-flashcards" class="hidden max-w-xl mx-auto space-y-5 py-4">
      <div class="flex items-center justify-between text-xs text-slate-400">
        <span id="fc-counter">Card 1 of 100</span>
        <label class="inline-flex items-center gap-2 cursor-pointer">
          <input id="fc-unknown-only" type="checkbox" class="rounded border-slate-600 bg-nordic-950 text-amber-500">
          <span>Only words I'm learning</span>
        </label>
      </div>

      <div id="fc-card" role="button" tabindex="0" aria-label="Flashcard — press Enter or click to flip" class="rounded-3xl bg-gradient-to-br from-nordic-800 to-nordic-950 border border-slate-700 p-8 sm:p-10 min-h-[270px] flex flex-col items-center justify-center text-center space-y-4 cursor-pointer shadow-2xl select-none">
        <div class="flex items-center gap-2 text-xs text-slate-400">
          <span id="fc-rank" class="font-mono text-amber-400">#1</span>
          <span aria-hidden="true">•</span>
          <span id="fc-cat">Essentials</span>
        </div>
        <div id="fc-front" class="space-y-3">
          <div id="fc-danish" lang="da" class="text-3xl sm:text-4xl font-bold text-white font-serif-body">være</div>
          <div class="text-xs text-slate-400">Tap card (or press Space) to reveal English</div>
        </div>
        <div id="fc-back" class="hidden space-y-2 pt-3 border-t border-slate-800 w-full">
          <div id="fc-english" class="text-xl sm:text-2xl font-semibold text-amber-300">to be</div>
          <div id="fc-meta" class="text-xs text-slate-400">Verb</div>
        </div>
      </div>

      <div class="flex flex-wrap items-center justify-center gap-3">
        <button type="button" id="fc-audio-btn" class="px-4 py-2.5 min-h-[44px] rounded-xl bg-nordic-800 hover:bg-nordic-700 border border-slate-700 text-amber-300 text-xs font-semibold flex items-center gap-2">
          <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 9v6h4l5 5V4L7 9H3zm13.5 3c0-1.77-1.02-3.29-2.5-4.03v8.05c1.48-.73 2.5-2.25 2.5-4.02z"/></svg>
          <span>Listen</span>
        </button>
        <button type="button" id="fc-flip-btn" class="px-4 py-2.5 min-h-[44px] rounded-xl bg-nordic-800 hover:bg-nordic-700 border border-slate-700 text-slate-200 text-xs font-semibold">
          Flip Card
        </button>
        <button type="button" id="fc-skip-btn" class="px-4 py-2.5 min-h-[44px] rounded-xl bg-nordic-950 hover:bg-nordic-800 border border-slate-700 text-slate-200 text-xs font-semibold">
          Next →
        </button>
        <button type="button" id="fc-know-btn" class="px-4 py-2.5 min-h-[44px] rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold">
          Got It ✓
        </button>
      </div>
    </section>

    <!-- MODE 3: WORD LIST & TRACKER (lazy-rendered from WORDS_DATA -> 10x smaller HTML!) -->
    <section id="panel-browse" role="tabpanel" aria-labelledby="tab-browse" class="hidden space-y-6">
      <div class="flex flex-col sm:flex-row gap-3 items-stretch sm:items-center justify-between">
        <div class="flex-grow max-w-md">
          <label for="word-search" class="sr-only">Search Danish or English word</label>
          <input id="word-search" type="search" placeholder="Search Danish or English word..." class="w-full px-4 py-2.5 min-h-[42px] rounded-xl bg-nordic-950 border border-slate-700 text-sm text-white placeholder-slate-400 focus:border-amber-400">
        </div>
        <div class="flex items-center gap-4">
          <label class="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer select-none">
            <input id="hide-known-toggle" type="checkbox" class="rounded border-slate-600 bg-nordic-950 text-amber-500">
            <span>Hide known words</span>
          </label>
          <button type="button" id="reset-progress-btn" class="text-xs text-slate-400 hover:text-rose-300 underline py-1">Reset progress</button>
        </div>
      </div>

      <h2 class="sr-only">Danish Core Word Cards</h2>
      <div id="words-grid" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4"></div>
      <div id="empty-search-msg" class="hidden p-8 text-center rounded-2xl bg-nordic-800/40 border border-slate-800 text-sm text-slate-300">
        No matching words in this filter. Try clearing your search or switching to Top 300.
      </div>
    </section>

{render_three_book_funnel_banner(
    books,
    heading="See These Words in Real Danish Stories",
    subtitle="Start with Book 1 (Vågn op!) built around these exact 300 words, continue with Book 2 (~580 words), or stretch into Sherlock Holmes (B1+).",
)}

{render_inline_signup_card(
    site,
    source_tag="words",
    heading="Get Notified When Book 2's Top 580 Words & Book 3 Launch",
    subcopy="Free release alerts for new Danish vocabulary decks, mysteries, and graded classics.",
)}
  </main>

{render_footer(site)}

  <audio id="word-audio-player" preload="none"></audio>

  <script>
    const WORDS_DATA = {words_json};
    const ALL_CATEGORIES = {categories_json};
    const STORAGE_KEY = 'izaline_known_words_v1';
    const HITS_KEY = 'izaline_word_hits_v1';
    const HIGHSCORE_KEY = 'izaline_words_highscores_v1';

    let activeTier = 100;
    let activeCategory = 'ALL';
    let activeMode = 'games';
    let resetArmed = false;
    let resetArmTimer = null;

    let knownSet = new Set();
    try {{
      const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
      if (Array.isArray(saved)) knownSet = new Set(saved);
    }} catch (_) {{}}

    let wordHits = {{}};
    try {{
      const savedHits = JSON.parse(localStorage.getItem(HITS_KEY) || '{{}}');
      if (savedHits && typeof savedHits === 'object') wordHits = savedHits;
    }} catch (_) {{}}

    let highScores = {{ sprint: 0, listen: 0 }};
    try {{
      const hs = JSON.parse(localStorage.getItem(HIGHSCORE_KEY) || '{{}}');
      if (hs && typeof hs === 'object') highScores = {{ sprint: hs.sprint || 0, listen: hs.listen || 0 }};
    }} catch (_) {{}}

    const audioPlayer = document.getElementById('word-audio-player');
    const wordById = new Map(WORDS_DATA.map(w => [w.id, w]));

    function saveKnown() {{ try {{ localStorage.setItem(STORAGE_KEY, JSON.stringify([...knownSet])); }} catch (_) {{}} }}
    function saveWordHits() {{ try {{ localStorage.setItem(HITS_KEY, JSON.stringify(wordHits)); }} catch (_) {{}} }}
    function saveHighScores() {{ try {{ localStorage.setItem(HIGHSCORE_KEY, JSON.stringify(highScores)); }} catch (_) {{}} }}

    function playWordAudio(wordId, btnEl) {{
      const w = wordById.get(wordId);
      if (!w) return;
      document.querySelectorAll('.play-word-btn.ring-2').forEach(b => b.classList.remove('ring-2', 'ring-amber-400', 'scale-105'));
      if (btnEl) btnEl.classList.add('ring-2', 'ring-amber-400', 'scale-105');
      audioPlayer.pause();
      audioPlayer.currentTime = 0;
      audioPlayer.src = '/words/' + w.audio;
      audioPlayer.onended = () => {{ if (btnEl) btnEl.classList.remove('ring-2', 'ring-amber-400', 'scale-105'); }};
      audioPlayer.play().catch(() => {{
        if (btnEl) btnEl.classList.remove('ring-2', 'ring-amber-400', 'scale-105');
        if ('speechSynthesis' in window) {{
          const u = new SpeechSynthesisUtterance(w.lemma);
          u.lang = 'da-DK';
          u.rate = 0.85;
          window.speechSynthesis.speak(u);
        }}
      }});
    }}

    function getTierPool() {{
      return WORDS_DATA.filter(w => w.tier <= activeTier);
    }}

    function getFilteredPool() {{
      return getTierPool().filter(w => activeCategory === 'ALL' || w.category === activeCategory);
    }}

    function renderCategoryPills() {{
      const wrap = document.getElementById('cat-pills-wrap');
      const pool = getTierPool();
      const counts = {{}};
      pool.forEach(w => {{ counts[w.category] = (counts[w.category] || 0) + 1; }});

      if (activeCategory !== 'ALL' && !counts[activeCategory]) {{
        activeCategory = 'ALL';
      }}

      wrap.textContent = '';

      function addPill(catKey, label, disabled) {{
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.dataset.cat = catKey;
        const active = activeCategory === catKey;
        btn.setAttribute('aria-pressed', String(active));
        btn.textContent = label;
        if (disabled) {{
          btn.disabled = true;
          btn.title = 'Available in Top 300';
          btn.className = 'word-cat-pill shrink-0 px-3 py-1.5 min-h-[36px] rounded-full bg-nordic-950/50 border border-slate-800 text-slate-500 text-xs cursor-not-allowed';
        }} else {{
          btn.className = active
            ? 'word-cat-pill shrink-0 px-3 py-1.5 min-h-[36px] rounded-full bg-amber-500 text-slate-950 font-bold text-xs transition-all'
            : 'word-cat-pill shrink-0 px-3 py-1.5 min-h-[36px] rounded-full bg-nordic-800 hover:bg-nordic-700 border border-slate-700 text-slate-200 text-xs font-medium transition-all';
          btn.addEventListener('click', () => {{
            activeCategory = catKey;
            renderCategoryPills();
            updateSmallCategoryNotice();
            renderWordList();
            if (activeMode === 'flashcards') rebuildFlashcards();
            if (activeMode === 'games') showGameLobby();
          }});
        }}
        wrap.appendChild(btn);
      }}

      addPill('ALL', `All Categories (${{pool.length}})`, false);
      ALL_CATEGORIES.forEach(cat => {{
        const n = counts[cat] || 0;
        if (n === 0 && activeTier === 100) return; // Hide empty categories in Top 100 cleanly
        addPill(cat, `${{cat}} (${{n}})`, n === 0);
      }});
      updateSmallCategoryNotice();
    }}

    function updateSmallCategoryNotice() {{
      const notice = document.getElementById('small-cat-notice');
      const txt = document.getElementById('small-cat-notice-text');
      const filtered = getFilteredPool();
      if (activeTier === 100 && activeCategory !== 'ALL' && filtered.length < 4) {{
        txt.textContent = `"${{activeCategory}}" has only ${{filtered.length}} word(s) in Top 100. Mini-Games need 4+ words, so switch to Top 300 for the full topic deck.`;
        notice.classList.remove('hidden');
      }} else {{
        notice.classList.add('hidden');
      }}
    }}

    document.getElementById('switch-to-300-btn').addEventListener('click', () => {{
      const btn300 = document.querySelector('.tier-btn[data-tier="300"]');
      if (btn300) btn300.click();
    }});

    function updateProgressUI() {{
      const pool = getTierPool();
      const knownInPool = pool.filter(w => knownSet.has(w.id)).length;
      const pct = pool.length ? Math.round((knownInPool / pool.length) * 100) : 0;
      document.getElementById('progress-label').textContent = `You know ${{knownInPool}} / ${{pool.length}} core words (${{pct}}%)`;
      document.getElementById('progress-bar').style.width = `${{pct}}%`;

      const msEl = document.getElementById('milestone-label');
      if (knownInPool >= 150) {{
        msEl.textContent = '150+ words mastered! You are ready to read Book 1: Vågn op!';
      }} else if (activeTier === 100 && knownInPool >= 80) {{
        msEl.textContent = 'Top 100 nearly complete! Switch to Top 300 when ready.';
      }} else if (knownInPool >= 40) {{
        msEl.textContent = '40+ words mastered! Try reading Easy Danish Daily News.';
      }} else {{
        msEl.textContent = 'Mark words you know as you go (saved in this browser)';
      }}

      const browseTab = document.getElementById('tab-browse');
      if (browseTab) browseTab.textContent = `Word List (${{pool.length}})`;

      const msCard = document.getElementById('milestone-card');
      if (msCard) {{
        const completed = pool.length > 0 && knownInPool >= pool.length;
        msCard.classList.toggle('hidden', !completed);
        if (completed) {{
          const titleEl = document.getElementById('milestone-card-title');
          const descEl = document.getElementById('milestone-card-desc');
          const primaryBtn = document.getElementById('milestone-primary-btn');
          const bookLink = document.getElementById('milestone-book-link');
          if (activeTier === 100) {{
            titleEl.textContent = 'Top 100 Core Danish Words Mastered!';
            descEl.textContent = 'You know all 100 survival Danish words. Ready to level up to the full 300-word vocabulary of Vågn op?';
            primaryBtn.classList.remove('hidden');
            bookLink.classList.add('hidden');
          }} else {{
            titleEl.textContent = 'All 300 Core Words Mastered!';
            descEl.textContent = 'You now know every core word behind Book 1 (Vågn op!). Start reading the full Copenhagen mystery.';
            primaryBtn.classList.add('hidden');
            bookLink.classList.remove('hidden');
          }}
        }}
      }}
    }}

    function createWordCardEl(w) {{
      const isKnown = knownSet.has(w.id);
      const art = document.createElement('article');
      art.className = 'word-card rounded-2xl bg-nordic-800/70 border border-slate-800 hover:border-amber-500/40 p-4 flex flex-col justify-between gap-3 transition-all';

      const top = document.createElement('div');
      top.className = 'space-y-2';

      const row1 = document.createElement('div');
      row1.className = 'flex items-center justify-between gap-2';
      const rank = document.createElement('span');
      rank.className = 'text-[11px] font-mono text-slate-400';
      rank.textContent = '#' + w.rank;
      row1.appendChild(rank);

      const badges = document.createElement('div');
      badges.className = 'flex items-center gap-1.5 flex-wrap justify-end';
      if (w.chapter) {{
        const ch = document.createElement('span');
        ch.className = 'text-[10px] px-2 py-0.5 rounded-full bg-nordic-950 border border-slate-700 text-cyan-300';
        ch.textContent = 'Vågn op ' + w.chapter;
        badges.appendChild(ch);
      }}
      const tier = document.createElement('span');
      tier.className = w.tier === 100
        ? 'text-[10px] px-2 py-0.5 rounded-full border font-semibold bg-amber-500/15 text-amber-300 border-amber-500/30'
        : 'text-[10px] px-2 py-0.5 rounded-full border font-semibold bg-slate-800 text-slate-300 border-slate-700';
      tier.textContent = w.tier === 100 ? 'Top 100' : 'Top 300';
      badges.appendChild(tier);
      row1.appendChild(badges);
      top.appendChild(row1);

      const row2 = document.createElement('div');
      row2.className = 'flex items-start justify-between gap-2';
      const txtWrap = document.createElement('div');
      const h3 = document.createElement('h3');
      h3.className = 'text-lg font-bold text-white font-serif-body leading-snug';
      h3.setAttribute('lang', 'da');
      h3.textContent = w.display;
      const enDiv = document.createElement('div');
      enDiv.className = 'text-sm text-amber-300/95 font-medium';
      enDiv.textContent = w.en;
      txtWrap.appendChild(h3);
      txtWrap.appendChild(enDiv);

      const playBtn = document.createElement('button');
      playBtn.type = 'button';
      playBtn.className = 'play-word-btn w-10 h-10 rounded-full bg-nordic-950 hover:bg-amber-500 text-amber-400 hover:text-slate-950 border border-slate-700 hover:border-amber-400 flex items-center justify-center shrink-0 transition-all';
      playBtn.dataset.audioId = w.id;
      playBtn.setAttribute('aria-label', 'Listen to ' + w.lemma);
      playBtn.innerHTML = '<svg class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 9v6h4l5 5V4L7 9H3zm13.5 3c0-1.77-1.02-3.29-2.5-4.03v8.05c1.48-.73 2.5-2.25 2.5-4.02z"/></svg>';

      row2.appendChild(txtWrap);
      row2.appendChild(playBtn);
      top.appendChild(row2);

      const foot = document.createElement('div');
      foot.className = 'pt-2 border-t border-slate-800/80 flex items-center justify-between gap-2 text-[11px]';
      const meta = document.createElement('span');
      meta.className = 'text-slate-400 capitalize';
      meta.textContent = `${{w.pos}} • ${{w.category}}`;
      const knowBtn = document.createElement('button');
      knowBtn.type = 'button';
      knowBtn.dataset.knowId = w.id;
      knowBtn.textContent = isKnown ? 'Known ✓' : 'Mark Known';
      knowBtn.className = isKnown
        ? 'know-btn px-2.5 py-1.5 rounded-lg bg-emerald-950/80 border border-emerald-500/60 text-emerald-300 font-semibold transition-all'
        : 'know-btn px-2.5 py-1.5 rounded-lg bg-nordic-950 border border-slate-700 text-slate-300 hover:border-emerald-500/60 hover:text-emerald-300 font-medium transition-all';
      foot.appendChild(meta);
      foot.appendChild(knowBtn);

      art.appendChild(top);
      art.appendChild(foot);
      return art;
    }}

    function renderWordList() {{
      const pool = getFilteredPool();
      const countEl = document.getElementById('active-pool-count');
      if (activeMode !== 'browse') {{
        countEl.textContent = `${{pool.length}} words in active deck`;
        return;
      }}
      const q = (document.getElementById('word-search').value || '').trim().toLowerCase();
      const hideKnown = document.getElementById('hide-known-toggle').checked;
      const matches = pool.filter(w => {{
        if (hideKnown && knownSet.has(w.id)) return false;
        if (!q) return true;
        return (`${{w.lemma}} ${{w.display}} ${{w.en}}`).toLowerCase().includes(q);
      }});

      const grid = document.getElementById('words-grid');
      grid.textContent = '';
      const frag = document.createDocumentFragment();
      matches.forEach(w => frag.appendChild(createWordCardEl(w)));
      grid.appendChild(frag);

      document.getElementById('empty-search-msg').classList.toggle('hidden', matches.length > 0);
      countEl.textContent = `Showing ${{matches.length}} of ${{pool.length}} words`;
    }}

    // Tier Buttons
    document.querySelectorAll('.tier-btn').forEach(btn => {{
      btn.addEventListener('click', () => {{
        const chosen = Number(btn.dataset.tier);
        const banner500 = document.getElementById('tier-500-banner');
        if (chosen === 500) {{
          banner500.classList.toggle('hidden');
          return;
        }}
        banner500.classList.add('hidden');
        activeTier = chosen;
        document.querySelectorAll('.tier-btn').forEach(b => {{
          const t = Number(b.dataset.tier);
          if (t === 500) return;
          const active = t === activeTier;
          b.setAttribute('aria-pressed', String(active));
          b.className = active
            ? 'tier-btn px-3.5 py-2 min-h-[40px] rounded-xl bg-amber-500 text-slate-950 border border-amber-400 text-xs font-bold transition-all shadow-md shadow-amber-500/20'
            : 'tier-btn px-3.5 py-2 min-h-[40px] rounded-xl bg-nordic-950 border border-slate-700 text-slate-200 text-xs font-semibold hover:border-amber-400 transition-all';
        }});
        renderCategoryPills();
        updateProgressUI();
        renderWordList();
        if (activeMode === 'flashcards') rebuildFlashcards();
        if (activeMode === 'games') showGameLobby();
      }});
    }});

    // Mode Tabs
    document.querySelectorAll('.mode-tab').forEach(tab => {{
      tab.addEventListener('click', () => {{
        cancelGameTimers();
        activeMode = tab.dataset.mode;
        document.querySelectorAll('.mode-tab').forEach(t => {{
          const active = t.dataset.mode === activeMode;
          t.setAttribute('aria-selected', String(active));
          t.className = active
            ? 'mode-tab px-4 py-2 min-h-[38px] rounded-lg bg-amber-500 text-slate-950 font-bold text-xs transition-all'
            : 'mode-tab px-4 py-2 min-h-[38px] rounded-lg text-slate-300 hover:text-white font-semibold text-xs transition-all';
        }});
        document.getElementById('panel-browse').classList.toggle('hidden', activeMode !== 'browse');
        document.getElementById('panel-flashcards').classList.toggle('hidden', activeMode !== 'flashcards');
        document.getElementById('panel-games').classList.toggle('hidden', activeMode !== 'games');
        renderWordList();
        if (activeMode === 'flashcards') rebuildFlashcards();
        if (activeMode === 'games') showGameLobby();
      }});
    }});

    // Browse Interactions
    document.getElementById('words-grid').addEventListener('click', e => {{
      const playBtn = e.target.closest('.play-word-btn');
      if (playBtn) {{
        playWordAudio(playBtn.dataset.audioId, playBtn);
        return;
      }}
      const knowBtn = e.target.closest('.know-btn');
      if (knowBtn) {{
        const id = knowBtn.dataset.knowId;
        if (knownSet.has(id)) {{
          knownSet.delete(id);
          delete wordHits[id];
        }} else {{
          knownSet.add(id);
          wordHits[id] = 2;
        }}
        saveKnown();
        saveWordHits();
        updateProgressUI();
        renderWordList();
      }}
    }});

    document.getElementById('word-search').addEventListener('input', renderWordList);
    document.getElementById('hide-known-toggle').addEventListener('change', renderWordList);

    // Two-step confirmation on Reset progress (prevents accidental wipe)
    const resetBtn = document.getElementById('reset-progress-btn');
    resetBtn.addEventListener('click', () => {{
      if (!resetArmed) {{
        resetArmed = true;
        resetBtn.textContent = 'Click again to confirm reset';
        resetBtn.className = 'text-xs text-rose-300 font-bold underline py-1';
        if (resetArmTimer) clearTimeout(resetArmTimer);
        resetArmTimer = setTimeout(() => {{
          resetArmed = false;
          resetBtn.textContent = 'Reset progress';
          resetBtn.className = 'text-xs text-slate-400 hover:text-rose-300 underline py-1';
        }}, 4000);
        return;
      }}
      resetArmed = false;
      if (resetArmTimer) clearTimeout(resetArmTimer);
      resetBtn.textContent = 'Reset progress';
      resetBtn.className = 'text-xs text-slate-400 hover:text-rose-300 underline py-1';
      knownSet.clear();
      wordHits = {{}};
      saveKnown();
      saveWordHits();
      updateProgressUI();
      renderWordList();
    }});

    // Flashcards
    let fcDeck = [];
    let fcIndex = 0;
    let fcFlipped = false;

    function shuffle(arr) {{
      const copy = arr.slice();
      for (let i = copy.length - 1; i > 0; i--) {{
        const j = Math.floor(Math.random() * (i + 1));
        [copy[i], copy[j]] = [copy[j], copy[i]];
      }}
      return copy;
    }}

    function rebuildFlashcards() {{
      const unknownOnly = document.getElementById('fc-unknown-only').checked;
      const basePool = getFilteredPool();
      const pool = unknownOnly ? basePool.filter(w => !knownSet.has(w.id)) : basePool;
      fcDeck = shuffle(pool);
      fcIndex = 0;
      renderFlashcard(basePool.length === 0);
    }}

    function renderFlashcard(categoryEmpty) {{
      const counter = document.getElementById('fc-counter');
      const danishEl = document.getElementById('fc-danish');
      const enEl = document.getElementById('fc-english');
      const metaEl = document.getElementById('fc-meta');
      const rankEl = document.getElementById('fc-rank');
      const catEl = document.getElementById('fc-cat');
      const backEl = document.getElementById('fc-back');

      fcFlipped = false;
      backEl.classList.add('hidden');

      if (!fcDeck.length) {{
        counter.textContent = '0 cards';
        rankEl.textContent = categoryEmpty ? '—' : '✓';
        catEl.textContent = categoryEmpty ? 'Empty Category' : 'Complete';
        danishEl.textContent = categoryEmpty ? 'No words in this tier' : 'All words known!';
        enEl.textContent = categoryEmpty
          ? 'Switch to Top 300 or select All Categories to study these words.'
          : 'Switch category or uncheck "Only words I\'m learning".';
        metaEl.textContent = '';
        backEl.classList.remove('hidden');
        return;
      }}

      const card = fcDeck[fcIndex];
      counter.textContent = `Card ${{fcIndex + 1}} of ${{fcDeck.length}}`;
      rankEl.textContent = `#${{card.rank}}`;
      catEl.textContent = card.category;
      danishEl.textContent = card.display;
      enEl.textContent = card.en;
      metaEl.textContent = `${{card.pos}}${{card.chapter ? ' • Vågn op ' + card.chapter : ''}}`;
    }}

    function flipFlashcard() {{
      if (!fcDeck.length) return;
      fcFlipped = !fcFlipped;
      document.getElementById('fc-back').classList.toggle('hidden', !fcFlipped);
    }}

    const fcCardEl = document.getElementById('fc-card');
    fcCardEl.addEventListener('click', flipFlashcard);
    fcCardEl.addEventListener('keydown', e => {{
      if (e.key === 'Enter' || e.key === ' ') {{
        e.preventDefault();
        flipFlashcard();
      }}
    }});
    document.getElementById('fc-flip-btn').addEventListener('click', flipFlashcard);
    document.getElementById('fc-audio-btn').addEventListener('click', () => {{
      if (fcDeck.length) playWordAudio(fcDeck[fcIndex].id);
    }});
    document.getElementById('fc-skip-btn').addEventListener('click', () => {{
      if (!fcDeck.length) return;
      fcIndex = (fcIndex + 1) % fcDeck.length;
      renderFlashcard(false);
    }});
    document.getElementById('fc-know-btn').addEventListener('click', () => {{
      if (!fcDeck.length) return;
      const wid = fcDeck[fcIndex].id;
      knownSet.add(wid);
      wordHits[wid] = 2;
      saveKnown();
      saveWordHits();
      updateProgressUI();
      if (document.getElementById('fc-unknown-only').checked) {{
        fcDeck.splice(fcIndex, 1);
        if (fcIndex >= fcDeck.length) fcIndex = 0;
      }} else {{
        fcIndex = (fcIndex + 1) % fcDeck.length;
      }}
      renderFlashcard(false);
    }});
    document.getElementById('fc-unknown-only').addEventListener('change', rebuildFlashcards);

    // Mini-Games (with clean timer cancellation + unique-lemma Listen & Pick deduplication)
    let activeGame = 'sprint';
    let sprintTimer = null;
    let nextQTimeout = null;
    let gameActive = false;
    let gameScore = 0;
    let gameStreak = 0;
    let gameRounds = 0;
    let gameTimeLeft = 60;
    let newlyMasteredCount = 0;

    function cancelGameTimers() {{
      if (sprintTimer) {{ clearInterval(sprintTimer); sprintTimer = null; }}
      if (nextQTimeout) {{ clearTimeout(nextQTimeout); nextQTimeout = null; }}
      gameActive = false;
    }}

    function updateGameHeader() {{
      document.getElementById('game-stat-1').textContent = activeGame === 'sprint'
        ? `${{gameTimeLeft}}s • Score: ${{gameScore}}`
        : `Round ${{Math.min(gameRounds + 1, 10)}} / 10 • Score: ${{gameScore}}`;
      document.getElementById('game-stat-2').textContent = `Streak: ${{gameStreak}}`;
      document.getElementById('game-best').textContent = `Best: ${{highScores[activeGame] || 0}}`;
    }}

    function showGameLobby() {{
      cancelGameTimers();
      gameScore = 0;
      gameStreak = 0;
      gameRounds = 0;
      gameTimeLeft = 60;
      newlyMasteredCount = 0;
      updateGameHeader();
      const fb = document.getElementById('game-feedback');
      if (fb) {{ fb.classList.add('hidden'); fb.textContent = ''; }}

      const stage = document.getElementById('game-stage');
      stage.textContent = '';
      const isSprint = activeGame === 'sprint';
      const wrap = document.createElement('div');
      wrap.className = 'space-y-2 py-4';
      const h2 = document.createElement('h2');
      h2.className = 'text-2xl font-bold text-white';
      h2.textContent = isSprint ? '60-Second Word Sprint' : 'Listen & Pick (10 Rounds)';
      const p = document.createElement('p');
      p.className = 'text-sm text-slate-300';
      p.textContent = isSprint
        ? 'Match Danish words quickly. Get a word right twice to mark it Known.'
        : 'Hear spoken Danish and pick the exact word. Get a word right twice to mark it Known.';
      wrap.appendChild(h2);
      wrap.appendChild(p);
      stage.appendChild(wrap);

      const startBtn = document.createElement('button');
      startBtn.type = 'button';
      startBtn.id = 'game-start-btn';
      startBtn.className = 'px-6 py-3 min-h-[44px] rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-sm shadow-lg shadow-amber-500/20 transition-all';
      startBtn.textContent = 'Start Game';
      startBtn.addEventListener('click', startGame);
      stage.appendChild(startBtn);
    }}

    document.querySelectorAll('.game-select-btn').forEach(btn => {{
      btn.addEventListener('click', () => {{
        activeGame = btn.dataset.game;
        document.querySelectorAll('.game-select-btn').forEach(b => {{
          const active = b.dataset.game === activeGame;
          b.setAttribute('aria-pressed', String(active));
          b.className = active
            ? 'game-select-btn p-4 rounded-2xl bg-amber-500/15 border border-amber-500 text-left space-y-1 transition-all'
            : 'game-select-btn p-4 rounded-2xl bg-nordic-800/70 border border-slate-700 text-left space-y-1 transition-all';
        }});
        showGameLobby();
      }});
    }});

    function startGame() {{
      cancelGameTimers();
      let pool = getFilteredPool();
      if (pool.length < 4) pool = getTierPool();
      gameActive = true;
      gameScore = 0;
      gameStreak = 0;
      gameRounds = 0;
      gameTimeLeft = 60;
      newlyMasteredCount = 0;
      updateGameHeader();
      const fb = document.getElementById('game-feedback');
      if (fb) {{ fb.classList.add('hidden'); fb.textContent = ''; }}

      if (activeGame === 'sprint') {{
        sprintTimer = setInterval(() => {{
          gameTimeLeft--;
          updateGameHeader();
          if (gameTimeLeft <= 0) {{
            cancelGameTimers();
            finishGame();
          }}
        }}, 1000);
      }}
      nextGameQuestion(pool);
    }}

    function nextGameQuestion(pool) {{
      if (!gameActive || activeMode !== 'games') return;
      if (activeGame === 'sprint' && gameTimeLeft <= 0) return;
      if (activeGame === 'listen' && gameRounds >= 10) {{
        cancelGameTimers();
        finishGame();
        return;
      }}

      const unknownOnly = document.getElementById('game-unknown-only').checked;
      const unknownTargets = unknownOnly ? pool.filter(w => !knownSet.has(w.id)) : pool;
      const targetPool = unknownTargets.length > 0 ? unknownTargets : pool;
      const target = targetPool[Math.floor(Math.random() * targetPool.length)];

      // Deduplicate distractors cleanly (unique lemma for Listen & Pick, unique English for Sprint)
      const distractors = [];
      const usedEn = new Set([target.en.toLowerCase()]);
      const usedLemma = new Set([target.lemma.toLowerCase()]);
      for (const cand of shuffle(pool)) {{
        if (cand.id === target.id) continue;
        if (activeGame === 'listen') {{
          if (usedLemma.has(cand.lemma.toLowerCase())) continue;
          usedLemma.add(cand.lemma.toLowerCase());
        }} else {{
          if (usedEn.has(cand.en.toLowerCase())) continue;
          usedEn.add(cand.en.toLowerCase());
        }}
        distractors.push(cand);
        if (distractors.length === 3) break;
      }}

      const options = shuffle([target, ...distractors]);
      const stage = document.getElementById('game-stage');
      stage.textContent = '';

      const promptBox = document.createElement('div');
      promptBox.className = 'space-y-3';
      const eyebrow = document.createElement('div');
      eyebrow.className = 'text-xs uppercase tracking-widest text-slate-400';

      if (activeGame === 'sprint') {{
        eyebrow.textContent = 'What does this Danish word mean?';
        const wordDiv = document.createElement('div');
        wordDiv.className = 'text-3xl font-bold text-white font-serif-body';
        wordDiv.setAttribute('lang', 'da');
        wordDiv.textContent = target.display;
        promptBox.appendChild(eyebrow);
        promptBox.appendChild(wordDiv);
      }} else {{
        eyebrow.textContent = 'Listen carefully and pick the Danish word';
        const replayBtn = document.createElement('button');
        replayBtn.type = 'button';
        replayBtn.id = 'replay-game-audio';
        replayBtn.className = 'px-5 py-2.5 min-h-[42px] rounded-xl bg-amber-500/15 hover:bg-amber-500/25 border border-amber-500/40 text-amber-300 font-semibold text-xs inline-flex items-center gap-2';
        replayBtn.innerHTML = '<svg class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 9v6h4l5 5V4L7 9H3zm13.5 3c0-1.77-1.02-3.29-2.5-4.03v8.05c1.48-.73 2.5-2.25 2.5-4.02z"/></svg><span>Play Again</span>';
        replayBtn.addEventListener('click', () => playWordAudio(target.id));
        promptBox.appendChild(eyebrow);
        promptBox.appendChild(replayBtn);
        playWordAudio(target.id);
      }}
      stage.appendChild(promptBox);

      const optsEl = document.createElement('div');
      optsEl.className = 'grid grid-cols-1 sm:grid-cols-2 gap-3 text-left';
      optsEl.id = 'game-opts';
      stage.appendChild(optsEl);

      const feedbackEl = document.getElementById('game-feedback');
      let locked = false;

      options.forEach(opt => {{
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'px-4 py-3 min-h-[46px] rounded-xl bg-nordic-950 hover:bg-nordic-700 border border-slate-700 text-sm text-slate-100 font-medium transition-all';
        btn.dataset.wordId = opt.id;
        if (activeGame === 'listen') btn.setAttribute('lang', 'da');
        btn.textContent = activeGame === 'sprint' ? opt.en : opt.lemma;
        btn.addEventListener('click', () => {{
          if (locked || !gameActive) return;
          locked = true;
          const ok = opt.id === target.id;
          if (ok) {{
            gameScore += 1;
            gameStreak += 1;
            btn.className = 'px-4 py-3 min-h-[46px] rounded-xl bg-emerald-950 border border-emerald-500 text-sm text-emerald-200 font-bold';
            if (knownSet.has(target.id)) {{
              feedbackEl.className = 'min-h-[24px] text-xs font-semibold text-center pt-3 border-t border-slate-800/70 text-emerald-300';
              feedbackEl.textContent = `✓ "${{target.lemma}}" — Already Known`;
            }} else {{
              const hits = (wordHits[target.id] || 0) + 1;
              wordHits[target.id] = hits;
              if (hits >= 2) {{
                knownSet.add(target.id);
                saveKnown();
                saveWordHits();
                updateProgressUI();
                newlyMasteredCount += 1;
                feedbackEl.className = 'min-h-[24px] text-xs font-semibold text-center pt-3 border-t border-slate-800/70 text-emerald-300';
                feedbackEl.textContent = `"${{target.lemma}}" — Mastery 2/2, marked Known!`;
              }} else {{
                saveWordHits();
                feedbackEl.className = 'min-h-[24px] text-xs font-semibold text-center pt-3 border-t border-slate-800/70 text-amber-300';
                feedbackEl.textContent = `"${{target.lemma}}" — Mastery 1/2 (1 more to mark Known)`;
              }}
            }}
          }} else {{
            gameStreak = 0;
            btn.className = 'px-4 py-3 min-h-[46px] rounded-xl bg-rose-950 border border-rose-500 text-sm text-rose-200';
            const rightBtn = optsEl.querySelector(`[data-word-id="${{target.id}}"]`);
            if (rightBtn) rightBtn.className = 'px-4 py-3 min-h-[46px] rounded-xl bg-emerald-950/50 border border-emerald-500/70 text-sm text-emerald-200 font-semibold';
            if (!knownSet.has(target.id) && wordHits[target.id]) {{
              wordHits[target.id] = 0;
              saveWordHits();
            }}
            feedbackEl.className = 'min-h-[24px] text-xs font-semibold text-center pt-3 border-t border-slate-800/70 text-rose-300';
            feedbackEl.textContent = `Missed — "${{target.lemma}}" = ${{target.en}} (0/2)`;
          }}
          gameRounds += 1;
          updateGameHeader();
          const delayMs = activeGame === 'sprint' ? (ok ? 450 : 900) : (ok ? 750 : 1200);
          nextQTimeout = setTimeout(() => {{
            nextQTimeout = null;
            nextGameQuestion(pool);
          }}, delayMs);
        }});
        optsEl.appendChild(btn);
      }});
    }}

    function shareTextResult(text, btnEl) {{
      if (window.umami && typeof window.umami.track === 'function') {{
        window.umami.track('words-share-click', {{ tier: activeTier, mode: activeMode }});
      }}
      if (navigator.share) {{
        navigator.share({{ title: 'Izaline — Core Danish Words', text: text, url: 'https://izaline.eu/words/' }}).catch(() => {{}});
        return;
      }}
      if (navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(`${{text}} https://izaline.eu/words/`).then(() => {{
          if (btnEl) {{
            const orig = btnEl.textContent;
            btnEl.textContent = 'Copied ✓';
            setTimeout(() => {{ btnEl.textContent = orig; }}, 1800);
          }}
        }}).catch(() => {{}});
      }}
    }}

    document.getElementById('milestone-primary-btn').addEventListener('click', () => {{
      const btn300 = document.querySelector('.tier-btn[data-tier="300"]');
      if (btn300) btn300.click();
    }});

    document.getElementById('milestone-share-btn').addEventListener('click', function () {{
      const poolLen = getTierPool().length;
      shareTextResult(`I just mastered ${{poolLen}}/${{poolLen}} core Danish words on Izaline! Try the interactive trainer:`, this);
    }});

    function finishGame() {{
      cancelGameTimers();
      if (gameScore > (highScores[activeGame] || 0)) {{
        highScores[activeGame] = gameScore;
        saveHighScores();
      }}
      updateGameHeader();
      const fb = document.getElementById('game-feedback');
      if (fb) {{ fb.classList.add('hidden'); fb.textContent = ''; }}
      if (window.umami && typeof window.umami.track === 'function') {{
        window.umami.track('words-game-complete', {{ mode: activeGame, score: gameScore, tier: activeTier, mastered: newlyMasteredCount }});
      }}

      const stage = document.getElementById('game-stage');
      stage.textContent = '';
      const box = document.createElement('div');
      box.className = 'space-y-3 py-2';
      const label = document.createElement('div');
      label.className = 'text-xs uppercase tracking-widest text-amber-400 font-semibold';
      label.textContent = 'Round Complete';
      const scoreEl = document.createElement('div');
      scoreEl.className = 'text-3xl font-bold text-white';
      scoreEl.textContent = `Score: ${{gameScore}}${{activeGame === 'listen' ? ' / 10' : ''}}`;
      box.appendChild(label);
      box.appendChild(scoreEl);

      if (newlyMasteredCount > 0) {{
        const ms = document.createElement('div');
        ms.className = 'text-xs font-semibold text-emerald-300';
        ms.textContent = `Marked ${{newlyMasteredCount}} new word${{newlyMasteredCount > 1 ? 's' : ''}} as Known in your progress bar!`;
        box.appendChild(ms);
      }}

      const p = document.createElement('p');
      p.className = 'text-sm text-slate-300';
      p.textContent = 'Ready to see these words in a real Danish mystery? Try Book 1 (Vågn op!) or read Easy Danish Daily News.';
      box.appendChild(p);

      const actions = document.createElement('div');
      actions.className = 'flex flex-wrap justify-center gap-2.5 pt-2';

      const againBtn = document.createElement('button');
      againBtn.type = 'button';
      againBtn.className = 'px-5 py-2.5 min-h-[42px] rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs';
      againBtn.textContent = 'Play Again';
      againBtn.addEventListener('click', startGame);

      const shareBtn = document.createElement('button');
      shareBtn.type = 'button';
      shareBtn.className = 'px-4 py-2.5 min-h-[42px] rounded-xl bg-nordic-950 hover:bg-nordic-700 border border-slate-700 text-slate-200 font-semibold text-xs';
      shareBtn.textContent = 'Share Score';
      shareBtn.addEventListener('click', function () {{
        const lbl = activeGame === 'sprint'
          ? `${{gameScore}} in the 60s Danish Word Sprint (Top ${{activeTier}})`
          : `${{gameScore}}/10 in Danish Listen & Pick (Top ${{activeTier}})`;
        shareTextResult(`I scored ${{lbl}} on Izaline! Can you beat it?`, this);
      }});

      const newsLink = document.createElement('a');
      newsLink.href = '/news/';
      newsLink.className = 'px-4 py-2.5 min-h-[42px] rounded-xl bg-nordic-950 hover:bg-nordic-700 border border-slate-700 text-slate-200 font-semibold text-xs inline-flex items-center';
      newsLink.textContent = 'Daily News →';

      actions.appendChild(againBtn);
      actions.appendChild(shareBtn);
      actions.appendChild(newsLink);
      box.appendChild(actions);
      stage.appendChild(box);
    }}

    // Initialize
    renderCategoryPills();
    updateProgressUI();
    showGameLobby();
    renderWordList();
  </script>
  <script src="/js/site-nav.js"></script>
  <script src="/js/amazon-router.js"></script>
{render_signup_script()}
</body>
</html>
"""


def main() -> None:
    catalog = load_catalog()
    words = load_and_clean_words()
    WORDS_OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = WORDS_OUT_DIR / "index.html"
    out.write_text(render_words_page(words, catalog), encoding="utf-8")
    urls = write_dynamic_sitemap(SITE_ROOT, catalog["site"]["base_url"])
    print(f"[✓] Built {out} ({out.stat().st_size / 1024:.1f} KB, {len(words)} words) + sitemap.xml ({len(urls)} URLs)")


if __name__ == "__main__":
    main()
