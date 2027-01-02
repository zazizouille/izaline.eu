#!/usr/bin/env python3
"""
Unified Static Site Generator for Izaline Easy Danish Daily News (/news/).
Lives inside izaline-site/scripts/ so Bazzite and the Mac mini cron ALWAYS
run the exact same templates, 3-book funnel, WebP image pipeline, RSS podcast
enclosures, and auto-discovered sitemap.xml.
"""

from __future__ import annotations

import argparse
import datetime
import email.utils
import html
import json
import re
import shutil
import unicodedata
from pathlib import Path
from typing import Any

from PIL import Image

from site_partials import (
    SITE_ROOT,
    load_catalog,
    render_footer,
    render_head,
    render_header,
    render_inline_signup_card,
    render_signup_script,
    render_three_book_funnel_banner,
    write_dynamic_sitemap,
)

NEWS_OUT_DIR = SITE_ROOT / "news"

DEFAULT_NEWS_SRC_CANDIDATES = [
    SITE_ROOT.parent / "Danish book series" / "dist" / "daily_news",
    Path.home() / "danish_mysteries" / "dist" / "daily_news",
]

CANONICAL_BUCKETS: list[tuple[str, tuple[str, ...]]] = [
    ("Security & Tech", ("SIKKERHED", "CYBER", "TEKNOLOGI", "DIGITAL", "CHIP", "MOBIL", "FORSVAR", "EFTERRETNING", "DRONE", "AI")),
    ("Mysteries & Crime", ("MYSTERI", "POLITI", "KRIMI", "EFTERFORSK", "TYVERI", "HVIDVASK", "SVINDEL", "SKANDALE", "GÅDE", "GAADE", "STRID", "DOM", "RET")),
    ("Culture & History", ("KULTUR", "HISTORI", "KUNST", "MUSEUM", "MUSIK", "TRADITION", "ARKÆO", "VIKING", "SPROG", "JULE", "FILM", "BOG", "BØGER", "SPIL")),
    ("Science & Nature", ("NATUR", "VIDENSKAB", "DYR", "FUGL", "FORSK", "SUNDHED", "MAD", "HAV", "MILJØ", "KLIMA", "VEJR", "ENERGI", "ELNET", "ØSTERS")),
    ("Business & Economy", ("ERHVERV", "ØKONOMI", "BANK", "MÆRSK", "LEGO", "SELSKAB", "FORBRUG", "HANDEL", "ARBEJDE")),
    ("Everyday Denmark", ("BYLIV", "TRAFIK", "KØBENHAVN", "NABO", "SAMFUND", "DANMARK")),
]


def resolve_news_src(explicit: str | None) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    for cand in DEFAULT_NEWS_SRC_CANDIDATES:
        if cand.is_dir():
            return cand
    return DEFAULT_NEWS_SRC_CANDIDATES[0]


def map_canonical_category(raw_cat: str, headline: str = "") -> str:
    hay = f"{raw_cat} {headline}".upper()
    # First check raw category strongly
    cat_u = raw_cat.upper()
    for bucket, keywords in CANONICAL_BUCKETS:
        if any(k in cat_u for k in keywords):
            return bucket
    for bucket, keywords in CANONICAL_BUCKETS:
        if any(k in hay for k in keywords):
            return bucket
    return "Everyday Denmark"


def clean_discussion_prompt(question: str) -> str:
    """Strip social-media-only comment calls (e.g. 'Skriv JA eller NEJ 👇') for clean web prose."""
    text = (question or "").strip()
    if not text:
        return ""
    text = re.sub(r"\s*Skriv\b[^?!.]*[?!.]*\s*👇?\s*$", "", text, flags=re.IGNORECASE).strip()
    text = text.replace("👇", "").strip()
    return text


def slugify_danish(text: str, max_words: int = 6) -> str:
    replacements = {
        "æ": "ae", "Æ": "ae",
        "ø": "o", "Ø": "o",
        "å": "aa", "Å": "aa",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower()
    if ":" in text:
        parts = [p.strip() for p in text.split(":", 1)]
        if len(parts[1]) >= 12:
            text = parts[1]
    words = re.findall(r"[a-z0-9]+", text)
    stop_words = {"i", "og", "en", "et", "til", "fra", "for", "pa", "paa", "af", "kan", "at", "om"}
    filtered = [w for w in words if w not in stop_words]
    chosen = (filtered if len(filtered) >= 3 else words)[:max_words]
    return "-".join(chosen) or "story"


def split_sentences(text: str) -> list[str]:
    protected = text.strip()
    protected = re.sub(r"\b(f\.eks|ca|bl\.a|dvs|dr|kl)\.", lambda m: m.group(1) + "<DOT>", protected, flags=re.IGNORECASE)
    parts = re.split(r"(?<=[.!?])\s+", protected)
    return [p.replace("<DOT>", ".").strip() for p in parts if p.strip()]


def format_display_date(date_str: str) -> str:
    dt = datetime.date.fromisoformat(date_str)
    return dt.strftime("%-d %b %Y")


def rfc822_date(date_str: str) -> str:
    dt = datetime.datetime.fromisoformat(f"{date_str}T08:30:00+01:00")
    return email.utils.format_datetime(dt)


def optimize_hero_image(src_path: Path, dst_jpg: Path, dst_webp: Path, target_w: int = 800, target_h: int = 500) -> bool:
    """
    Smart top-biased 16:10 crop + resize so 9:16 portrait Reel backgrounds render cleanly
    in landscape cards and OG previews without cutting off subjects or wasting 85% bandwidth.
    """
    if not src_path.exists():
        return False
    dst_jpg.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src_path) as img:
        rgb = img.convert("RGB")
        w, h = rgb.size
        target_ratio = target_w / target_h
        cur_ratio = w / h
        if cur_ratio < target_ratio:
            crop_h = int(round(w / target_ratio))
            # Top-biased crop (25% down instead of 50%) preserves heads/subjects in vertical scenes
            top = max(0, min(h - crop_h, int(round((h - crop_h) * 0.25))))
            rgb = rgb.crop((0, top, w, top + crop_h))
        elif cur_ratio > target_ratio:
            crop_w = int(round(h * target_ratio))
            left = max(0, (w - crop_w) // 2)
            rgb = rgb.crop((left, 0, left + crop_w, h))

        resized = rgb.resize((target_w, target_h), Image.Resampling.LANCZOS)
        resized.save(dst_webp, format="WEBP", quality=82, method=6)
        resized.save(dst_jpg, format="JPEG", quality=82, optimize=True, progressive=True)
    return True


def load_stories(
    news_src_dir: Path,
    base_url: str,
    target_dates: list[str] | None,
    days: int | None,
    as_of: datetime.date,
    include_future: bool,
    min_date: datetime.date | None = None,
) -> list[dict[str, Any]]:
    candidates: list[tuple[str, Path]] = []
    if not news_src_dir.exists():
        return []

    for child in sorted(news_src_dir.iterdir(), reverse=True):
        if not child.is_dir():
            continue
        try:
            folder_date = datetime.date.fromisoformat(child.name)
        except ValueError:
            continue
        if min_date is not None and folder_date < min_date:
            continue
        if not include_future and folder_date > as_of:
            continue
        if target_dates is not None and child.name not in target_dates:
            continue
        if (child / "story_today.json").exists():
            candidates.append((child.name, child))

    if target_dates is None and days is not None:
        candidates = candidates[:days]

    stories: list[dict[str, Any]] = []
    for date_str, folder in candidates:
        data = json.loads((folder / "story_today.json").read_text(encoding="utf-8"))
        extras_path = folder / "web_extras.json"
        if extras_path.exists():
            data.update(json.loads(extras_path.read_text(encoding="utf-8")))

        headline_da = data.get("danish_headline", "").strip()
        slug = f"{date_str}-{slugify_danish(headline_da)}"
        sentences = data.get("web_story_sentences") or split_sentences(data.get("story_text", ""))
        translations = data.get("web_translations") or data.get("translations", [])
        raw_cat = data.get("category", "DANMARK").strip()
        bucket = map_canonical_category(raw_cat, headline_da)

        stories.append({
            "date": date_str,
            "display_date": format_display_date(date_str),
            "slug": slug,
            "url_path": f"/news/{slug}/",
            "canonical_url": f"{base_url.rstrip('/')}/news/{slug}/",
            "source_dir": folder,
            "raw_category": raw_cat,
            "category": bucket,
            "danish_headline": headline_da,
            "english_headline": data.get("english_headline", "").strip(),
            "sentences": sentences,
            "translations": translations,
            "vocabulary": data.get("vocabulary", []),
            "quiz_questions": data.get("quiz_questions", []),
            "question": clean_discussion_prompt(data.get("question", "")),
            "source_attribution": data.get("source_attribution", ""),
            "source_url": data.get("source_url", ""),
            "source_date": data.get("source_date", date_str),
            "seo_description": data.get("seo_description") or (
                f"Easy Danish reading & listening practice: {data.get('english_headline', headline_da)}. "
                "Includes English translation, slow Danish audio, vocabulary notes, and quiz."
            ),
            "grammar_spotlight": data.get("grammar_spotlight"),
            "cultural_context": data.get("cultural_context"),
            "keywords": data.get("keywords", ["easy danish news", "learn danish reading"]),
        })
    return stories


def render_article_page(
    story: dict[str, Any],
    catalog: dict[str, Any],
    prev_story: dict[str, Any] | None,
    next_story: dict[str, Any] | None,
    has_hero: bool,
    has_audio: bool,
) -> str:
    esc = html.escape
    site = catalog["site"]
    base = site["base_url"].rstrip("/")
    hero_jpg_path = f"{story['url_path']}hero.jpg" if has_hero else site["og_image"]

    article_schema: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": ["NewsArticle", "LearningResource"],
        "headline": f"{story['danish_headline']} ({story['english_headline']})",
        "description": story["seo_description"],
        "datePublished": story["date"],
        "dateModified": story["date"],
        "inLanguage": ["da", "en"],
        "learningResourceType": "Graded News Reader",
        "educationalLevel": "Elementary to Intermediate (A2-B1)",
        "image": f"{base}{hero_jpg_path}",
        "author": {"@type": "Organization", "name": site["name"], "url": base},
        "publisher": {"@type": "Organization", "name": site["name"], "url": base},
        "mainEntityOfPage": story["canonical_url"],
    }
    if has_audio:
        article_schema["audio"] = {
            "@type": "AudioObject",
            "contentUrl": f"{story['canonical_url']}audio.mp3",
            "encodingFormat": "audio/mpeg",
            "inLanguage": "da",
            "name": f"Slow Danish Audio — {story['danish_headline']}",
        }

    breadcrumb_schema = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{base}/"},
            {"@type": "ListItem", "position": 2, "name": "Easy Danish News", "item": f"{base}/news/"},
            {"@type": "ListItem", "position": 3, "name": story["danish_headline"], "item": story["canonical_url"]},
        ],
    }

    sentence_blocks = []
    translations = story["translations"]
    for idx, sent in enumerate(story["sentences"]):
        trans = translations[idx] if idx < len(translations) else ""
        trans_btn = ""
        trans_panel = ""
        if trans:
            trans_btn = f"""<button type="button" onclick="toggleSentence({idx})" class="mt-2 inline-flex items-center gap-1.5 text-xs font-medium text-amber-400 hover:text-amber-300 transition-colors py-1" aria-expanded="false" id="btn-sent-{idx}">
                  <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 5h12M9 3v2m1.048 9.5A18.022 18.022 0 016.412 9m6.088 9h7M11 21l5-10 5 10M12.751 5C11.783 10.77 8.07 15.61 3 18.129"/></svg>
                  <span>Show English</span>
                </button>"""
            trans_panel = f"""<div id="trans-sent-{idx}" class="translation-panel hidden mt-2 pl-3 border-l-2 border-amber-500/40 text-sm text-slate-300 leading-relaxed">
                  {esc(trans)}
                </div>"""
        sentence_blocks.append(f"""<div class="p-4 rounded-xl bg-nordic-900/70 border border-slate-800/90 hover:border-slate-700/80 transition-colors">
                <p class="font-serif-body text-base sm:text-lg text-slate-100 leading-relaxed" lang="da">{esc(sent)}</p>
                {trans_btn}
                {trans_panel}
              </div>""")

    if len(translations) > len(story["sentences"]):
        extra_trans = " ".join(translations[len(story["sentences"]):])
        sentence_blocks.append(f"""<div class="p-3 rounded-xl bg-nordic-900/40 border border-slate-800 text-xs text-slate-400">{esc(extra_trans)}</div>""")

    audio_html = ""
    if has_audio:
        audio_html = """<section class="rounded-2xl bg-nordic-800/80 border border-slate-700/70 p-5 sm:p-6 space-y-4 shadow-lg">
          <div class="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div class="text-[11px] uppercase tracking-widest text-amber-400 font-semibold">Slow Danish Audio</div>
              <div class="text-sm font-semibold text-white">Listen at a slow, clear pace</div>
            </div>
            <div class="flex items-center gap-1.5" role="group" aria-label="Playback speed">
              <button type="button" onclick="setSpeed(0.85, this)" class="speed-pill px-3 py-1.5 min-h-[36px] rounded-lg bg-nordic-900 border border-slate-700 text-xs font-mono text-slate-300 hover:border-amber-500 transition-colors">0.85×</button>
              <button type="button" onclick="setSpeed(1.0, this)" class="speed-pill px-3 py-1.5 min-h-[36px] rounded-lg bg-amber-500 text-slate-950 font-bold border border-amber-400 text-xs font-mono transition-colors">1.0×</button>
              <button type="button" onclick="setSpeed(1.2, this)" class="speed-pill px-3 py-1.5 min-h-[36px] rounded-lg bg-nordic-900 border border-slate-700 text-xs font-mono text-slate-300 hover:border-amber-500 transition-colors">1.2×</button>
            </div>
          </div>

          <div class="flex flex-col sm:flex-row sm:items-center gap-3">
            <div class="flex items-center gap-2 shrink-0">
              <button type="button" id="story-play-btn" onclick="toggleStoryAudio()" class="w-11 h-11 rounded-full bg-amber-500 hover:bg-amber-400 text-slate-950 flex items-center justify-center shrink-0 shadow-lg shadow-amber-500/20 transition-all" aria-label="Play or pause story audio" aria-pressed="false">
                <svg id="story-play-icon" class="w-5 h-5 translate-x-0.5" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>
                <svg id="story-pause-icon" class="w-5 h-5 hidden" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/></svg>
              </button>
              <button type="button" onclick="skipAudio(-5)" class="min-w-[42px] min-h-[40px] rounded-lg bg-nordic-900 border border-slate-700 text-xs font-mono text-slate-300 hover:text-white transition-colors" aria-label="Back 5 seconds" title="Back 5 seconds">-5s</button>
              <button type="button" onclick="skipAudio(5)" class="min-w-[42px] min-h-[40px] rounded-lg bg-nordic-900 border border-slate-700 text-xs font-mono text-slate-300 hover:text-white transition-colors" aria-label="Forward 5 seconds" title="Forward 5 seconds">+5s</button>
            </div>
            <div class="w-full sm:flex-grow flex items-center gap-2 text-xs font-mono text-slate-400 min-w-0">
              <span id="story-cur-time" class="shrink-0">0:00</span>
              <input type="range" id="story-seek" value="0" min="0" max="100" step="0.1" class="flex-grow min-w-0 w-full py-2 bg-transparent cursor-pointer accent-amber-500" aria-label="Story audio progress">
              <span id="story-dur-time" class="shrink-0">0:00</span>
            </div>
          </div>
          <p id="story-audio-err" class="hidden text-xs text-rose-300" role="alert">Audio could not load. Please check your connection and tap Play again.</p>
          <audio id="story-audio" src="audio.mp3" preload="metadata"></audio>
        </section>"""

    vocab_cards = []
    for item in story["vocabulary"]:
        vocab_cards.append(f"""<div class="p-4 rounded-xl bg-nordic-900/90 border border-slate-800 space-y-1">
              <div class="flex items-baseline justify-between gap-2">
                <span class="text-base font-bold text-amber-400" lang="da">{esc(item.get('word', ''))}</span>
                <span class="text-sm font-medium text-white">{esc(item.get('trans', ''))}</span>
              </div>
              {f'<div class="text-xs text-slate-400">{esc(item["note"])}</div>' if item.get("note") else ''}
            </div>""")

    grammar_html = ""
    gs = story.get("grammar_spotlight")
    if gs:
        grammar_html = f"""<section class="rounded-2xl bg-gradient-to-br from-nordic-800/90 to-nordic-900 border border-amber-500/25 p-6 space-y-3">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <span class="text-xs uppercase tracking-widest text-amber-400 font-semibold">Language Spotlight</span>
            <code class="text-[11px] px-2.5 py-0.5 rounded-full bg-nordic-950 border border-slate-700 text-amber-300" lang="da">{esc(gs.get('pattern', ''))}</code>
          </div>
          <h2 class="text-xl font-bold text-white">{esc(gs.get('title', ''))}</h2>
          <p class="text-sm text-slate-300 leading-relaxed">{esc(gs.get('explanation', ''))}</p>
          <div class="p-3.5 rounded-xl bg-nordic-950/80 border border-slate-800 space-y-1">
            <div class="text-sm font-serif-body text-amber-300" lang="da">“{esc(gs.get('example_da', ''))}”</div>
            <div class="text-xs text-slate-400">{esc(gs.get('example_en', ''))}</div>
          </div>
        </section>"""

    culture_html = ""
    if story.get("cultural_context"):
        culture_html = f"""<section class="rounded-2xl bg-nordic-800/50 border border-slate-800 p-6 space-y-2.5">
          <span class="text-xs uppercase tracking-widest text-cyan-400 font-semibold">Cultural Context</span>
          <h2 class="text-xl font-bold text-white">Why This Matters in Denmark</h2>
          <p class="text-sm text-slate-300 leading-relaxed">{esc(story['cultural_context'])}</p>
        </section>"""

    quiz_data_json = json.dumps(story["quiz_questions"], ensure_ascii=False).replace("</", "<\\/")
    quiz_html = ""
    if story["quiz_questions"]:
        quiz_html = f"""<section class="rounded-2xl bg-nordic-800/70 border border-slate-700/80 p-6 space-y-5">
          <div class="flex flex-wrap items-center justify-between gap-3">
            <div>
              <span class="text-xs uppercase tracking-widest text-amber-400 font-semibold">Comprehension Check</span>
              <h2 class="text-xl font-bold text-white">Quick {len(story['quiz_questions'])}-Word Quiz</h2>
            </div>
            <div class="flex items-center gap-3">
              <span id="quiz-score-badge" class="px-3 py-1 rounded-full bg-nordic-950 border border-slate-700 text-xs font-semibold text-slate-200" aria-live="polite">
                Score: 0 / {len(story['quiz_questions'])}
              </span>
              <button type="button" onclick="renderQuiz()" class="text-xs text-slate-300 hover:text-amber-400 underline py-1">Reset</button>
            </div>
          </div>
          <div id="quiz-container" class="space-y-4"></div>
        </section>"""

    nav_cards = []
    if prev_story:
        nav_cards.append(f"""<a href="{esc(prev_story['url_path'])}" class="p-4 rounded-xl bg-nordic-800/60 hover:bg-nordic-800 border border-slate-800 hover:border-amber-500/40 transition-all group block">
            <div class="text-[11px] uppercase tracking-wider text-slate-400">← Older Story ({esc(prev_story['display_date'])})</div>
            <div class="text-sm font-semibold text-white group-hover:text-amber-400 transition-colors mt-1" lang="da">{esc(prev_story['danish_headline'])}</div>
          </a>""")
    else:
        nav_cards.append("<div></div>")

    if next_story:
        nav_cards.append(f"""<a href="{esc(next_story['url_path'])}" class="p-4 rounded-xl bg-nordic-800/60 hover:bg-nordic-800 border border-slate-800 hover:border-amber-500/40 transition-all group block text-right">
            <div class="text-[11px] uppercase tracking-wider text-slate-400">Newer Story ({esc(next_story['display_date'])}) →</div>
            <div class="text-sm font-semibold text-white group-hover:text-amber-400 transition-colors mt-1" lang="da">{esc(next_story['danish_headline'])}</div>
          </a>""")
    else:
        nav_cards.append("<div></div>")

    source_link_html = ""
    if story["source_url"]:
        source_link_html = f'<a href="{esc(story["source_url"])}" target="_blank" rel="noopener noreferrer" class="text-amber-400 hover:text-amber-300 underline">Original Danish source ({esc(story["source_date"])})</a>'

    hero_img_html = ""
    if has_hero:
        hero_img_html = f"""<div class="rounded-2xl overflow-hidden border border-slate-800 shadow-2xl bg-nordic-950 aspect-[16/10]">
        <picture>
          <source srcset="hero.webp" type="image/webp">
          <img src="hero.jpg" alt="{esc(story['english_headline'])}" width="800" height="500" class="w-full h-full object-cover" decoding="async">
        </picture>
      </div>"""

    discussion_html = ""
    if story["question"]:
        discussion_html = f"""<section class="rounded-2xl bg-nordic-950/80 border border-slate-800 p-5 space-y-2">
      <div class="text-xs uppercase tracking-widest text-amber-400 font-semibold">Think in Danish</div>
      <p class="text-sm sm:text-base font-serif-body text-slate-200" lang="da">{esc(story['question'])}</p>
      <p class="text-xs text-slate-400">Practice your Danish answer in the comments on <a href="{esc(site['socials']['instagram'])}" target="_blank" rel="noopener noreferrer" class="text-amber-400 hover:text-amber-300 underline">{esc(site['social_brand'])}</a> or <a href="{esc(site['socials']['facebook'])}" target="_blank" rel="noopener noreferrer" class="text-amber-400 hover:text-amber-300 underline">Facebook</a>.</p>
    </section>"""

    return f"""<!DOCTYPE html>
<html lang="en" class="dark">
<head>
{render_head(
    site=site,
    title=f"{story['danish_headline']} — Easy Danish News | Izaline Book Collection",
    description=story["seo_description"],
    canonical_path=story["url_path"],
    og_type="article",
    og_image_path=hero_jpg_path,
    keywords=story["keywords"],
    json_ld=[article_schema, breadcrumb_schema],
)}
</head>
<body class="bg-nordic-900 text-slate-100 antialiased min-h-screen flex flex-col selection:bg-amber-500/30 selection:text-amber-300">

{render_header(active="news")}

  <main id="main-content" class="flex-grow max-w-3xl w-full mx-auto px-4 sm:px-6 py-8 sm:py-10 space-y-8">
    <nav class="flex flex-wrap items-center gap-2 text-xs text-slate-400" aria-label="Breadcrumb">
      <a href="/" class="hover:text-amber-400 transition-colors">Home</a>
      <span aria-hidden="true">/</span>
      <a href="/news/" class="hover:text-amber-400 transition-colors">Easy Danish News</a>
      <span aria-hidden="true">/</span>
      <span class="text-amber-400">{esc(story['category'])}</span>
    </nav>

    <header class="space-y-3">
      <div class="flex flex-wrap items-center gap-2 text-xs">
        <span class="px-2.5 py-1 rounded-full bg-amber-500/15 border border-amber-500/35 text-amber-300 font-semibold">{esc(story['category'])}</span>
        <span class="px-2.5 py-1 rounded-full bg-nordic-800 border border-slate-700 text-slate-300">{esc(story['display_date'])}</span>
        <span class="px-2.5 py-1 rounded-full bg-nordic-800 border border-slate-700 text-slate-300">A2–B1 • Clear, Slow Danish</span>
      </div>
      <h1 class="text-3xl sm:text-4xl font-bold text-white leading-tight" lang="da">{esc(story['danish_headline'])}</h1>
      <p class="text-base sm:text-lg text-slate-300 font-serif-body">{esc(story['english_headline'])}</p>
    </header>

    {hero_img_html}

    {audio_html}

    <section class="space-y-4">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <h2 class="text-xl font-bold text-white">Read the Story</h2>
        <button type="button" id="toggle-all-btn" onclick="toggleAllTranslations()" class="px-3.5 py-2 rounded-lg bg-nordic-800 hover:bg-nordic-700 border border-slate-700 text-xs font-medium text-amber-300 transition-colors min-h-[38px]">
          Show All English
        </button>
      </div>
      <p class="text-xs text-slate-400">Try reading each Danish sentence first, then tap <em>Show English</em> below any line to check your understanding.</p>
      <div class="space-y-3">
        {chr(10).join(sentence_blocks)}
      </div>
      <div class="pt-1 text-xs text-slate-400 flex flex-wrap items-center gap-2">
        <span>{esc(story['source_attribution'])}</span>
        {source_link_html}
      </div>
    </section>

    <section class="space-y-4">
      <div class="flex flex-wrap items-end justify-between gap-2">
        <div>
          <span class="text-xs uppercase tracking-widest text-amber-400 font-semibold">Key Words</span>
          <h2 class="text-xl font-bold text-white">Story Vocabulary ({len(story['vocabulary'])} Words)</h2>
        </div>
        <a href="/words/" class="text-xs font-semibold text-amber-400 hover:text-amber-300">Drill Top 300 Core Words →</a>
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {chr(10).join(vocab_cards)}
      </div>
    </section>

    {grammar_html}

    {culture_html}

    {quiz_html}

    {discussion_html}

{render_three_book_funnel_banner(catalog["books"])}

{render_inline_signup_card(
    site,
    source_tag="news-article",
    heading="Get New Danish Stories & Book Release Alerts",
    subcopy="Receive notifications when new graded mysteries, classics, and free Danish study packs launch.",
)}

    <nav class="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2" aria-label="Story navigation">
      {nav_cards[0]}
      {nav_cards[1]}
    </nav>
  </main>

{render_footer(site)}

  <script>
    let allShown = false;
    function toggleSentence(idx) {{
      const panel = document.getElementById('trans-sent-' + idx);
      const btn = document.getElementById('btn-sent-' + idx);
      if (!panel || !btn) return;
      const isHidden = panel.classList.contains('hidden');
      panel.classList.toggle('hidden', !isHidden);
      btn.setAttribute('aria-expanded', String(isHidden));
      btn.querySelector('span').textContent = isHidden ? 'Hide English' : 'Show English';
    }}

    function toggleAllTranslations() {{
      allShown = !allShown;
      document.querySelectorAll('.translation-panel').forEach(panel => {{
        panel.classList.toggle('hidden', !allShown);
        const sentIdx = panel.id.replace('trans-sent-', '');
        const btn = document.getElementById('btn-sent-' + sentIdx);
        if (btn) {{
          btn.setAttribute('aria-expanded', String(allShown));
          btn.querySelector('span').textContent = allShown ? 'Hide English' : 'Show English';
        }}
      }});
      const masterBtn = document.getElementById('toggle-all-btn');
      if (masterBtn) masterBtn.textContent = allShown ? 'Hide All English' : 'Show All English';
    }}

    const audioEl = document.getElementById('story-audio');
    const playBtn = document.getElementById('story-play-btn');
    const playIcon = document.getElementById('story-play-icon');
    const pauseIcon = document.getElementById('story-pause-icon');
    const seekInput = document.getElementById('story-seek');
    const curTimeEl = document.getElementById('story-cur-time');
    const durTimeEl = document.getElementById('story-dur-time');
    const errEl = document.getElementById('story-audio-err');

    function fmtTime(sec) {{
      if (!isFinite(sec)) return '0:00';
      const m = Math.floor(sec / 60);
      const s = Math.floor(sec % 60);
      return m + ':' + String(s).padStart(2, '0');
    }}

    function syncPlayState(playing) {{
      if (playIcon) playIcon.classList.toggle('hidden', playing);
      if (pauseIcon) pauseIcon.classList.toggle('hidden', !playing);
      if (playBtn) playBtn.setAttribute('aria-pressed', String(playing));
    }}

    if (audioEl) {{
      audioEl.addEventListener('loadedmetadata', () => {{
        durTimeEl.textContent = fmtTime(audioEl.duration);
      }});
      audioEl.addEventListener('timeupdate', () => {{
        if (audioEl.duration) {{
          seekInput.value = (audioEl.currentTime / audioEl.duration) * 100;
          curTimeEl.textContent = fmtTime(audioEl.currentTime);
        }}
      }});
      audioEl.addEventListener('play', () => syncPlayState(true));
      audioEl.addEventListener('pause', () => syncPlayState(false));
      audioEl.addEventListener('ended', () => syncPlayState(false));
      audioEl.addEventListener('error', () => {{
        syncPlayState(false);
        if (errEl) errEl.classList.remove('hidden');
      }});
      seekInput.addEventListener('input', () => {{
        if (audioEl.duration) {{
          audioEl.currentTime = (seekInput.value / 100) * audioEl.duration;
        }}
      }});
    }}

    function toggleStoryAudio() {{
      if (!audioEl) return;
      if (errEl) errEl.classList.add('hidden');
      if (audioEl.paused) {{
        audioEl.play().then(() => {{
          syncPlayState(true);
          if (window.umami && typeof window.umami.track === 'function') {{
            window.umami.track('news-audio-play', {{ date: '{story["date"]}' }});
          }}
        }}).catch(() => {{
          syncPlayState(false);
          if (errEl) errEl.classList.remove('hidden');
        }});
      }} else {{
        audioEl.pause();
      }}
    }}

    function skipAudio(sec) {{
      if (audioEl && audioEl.duration) {{
        audioEl.currentTime = Math.max(0, Math.min(audioEl.duration, audioEl.currentTime + sec));
      }}
    }}

    function setSpeed(rate, btnEl) {{
      if (audioEl) audioEl.playbackRate = rate;
      document.querySelectorAll('.speed-pill').forEach(el => {{
        el.className = 'speed-pill px-3 py-1.5 min-h-[36px] rounded-lg bg-nordic-900 border border-slate-700 text-xs font-mono text-slate-300 hover:border-amber-500 transition-colors';
      }});
      if (btnEl) {{
        btnEl.className = 'speed-pill px-3 py-1.5 min-h-[36px] rounded-lg bg-amber-500 text-slate-950 font-bold border border-amber-400 text-xs font-mono transition-colors';
      }}
    }}

    // Safe DOM-only interactive quiz (zero innerHTML with external JSON strings)
    const quizQuestions = {quiz_data_json};
    let answeredState = {{}};

    function shuffleArray(arr) {{
      const copy = arr.slice();
      for (let i = copy.length - 1; i > 0; i--) {{
        const j = Math.floor(Math.random() * (i + 1));
        [copy[i], copy[j]] = [copy[j], copy[i]];
      }}
      return copy;
    }}

    function renderQuiz() {{
      const container = document.getElementById('quiz-container');
      if (!container || !quizQuestions.length) return;
      answeredState = {{}};
      updateScore();
      container.textContent = '';

      quizQuestions.forEach((q, qIdx) => {{
        const options = shuffleArray([
          {{ text: q.correct, isCorrect: true }},
          ...q.distractors.map(d => ({{ text: d, isCorrect: false }}))
        ]);
        const card = document.createElement('div');
        card.className = 'p-4 rounded-xl bg-nordic-900/90 border border-slate-800 space-y-2.5';

        const title = document.createElement('div');
        title.className = 'text-sm font-semibold text-white';
        const numSpan = document.createElement('span');
        numSpan.className = 'text-amber-400 mr-1.5';
        numSpan.textContent = (qIdx + 1) + '.';
        const wordSpan = document.createElement('span');
        wordSpan.className = 'text-amber-300 font-bold';
        wordSpan.setAttribute('lang', 'da');
        wordSpan.textContent = q.word;
        title.appendChild(numSpan);
        title.appendChild(document.createTextNode('What does '));
        title.appendChild(wordSpan);
        title.appendChild(document.createTextNode(' mean?'));
        card.appendChild(title);

        const optsWrap = document.createElement('div');
        optsWrap.className = 'grid grid-cols-1 gap-2';

        options.forEach(opt => {{
          const btn = document.createElement('button');
          btn.type = 'button';
          btn.className = 'quiz-opt text-left px-3.5 py-2.5 min-h-[42px] rounded-lg bg-nordic-950/90 hover:bg-nordic-800 border border-slate-700/80 text-xs sm:text-sm text-slate-200 transition-all';
          btn.textContent = opt.text;
          btn.dataset.correct = String(opt.isCorrect);
          btn.onclick = () => selectQuizOption(qIdx, btn, optsWrap);
          optsWrap.appendChild(btn);
        }});

        card.appendChild(optsWrap);
        container.appendChild(card);
      }});
    }}

    function selectQuizOption(qIdx, clickedBtn, optsWrap) {{
      if (qIdx in answeredState) return;
      const isCorrect = clickedBtn.dataset.correct === 'true';
      answeredState[qIdx] = isCorrect;

      optsWrap.querySelectorAll('.quiz-opt').forEach(btn => {{
        btn.disabled = true;
        if (btn.dataset.correct === 'true') {{
          btn.className = 'quiz-opt text-left px-3.5 py-2.5 min-h-[42px] rounded-lg bg-emerald-950/70 border border-emerald-500 text-xs sm:text-sm text-emerald-200 font-semibold';
        }} else if (btn === clickedBtn && !isCorrect) {{
          btn.className = 'quiz-opt text-left px-3.5 py-2.5 min-h-[42px] rounded-lg bg-rose-950/70 border border-rose-500 text-xs sm:text-sm text-rose-200';
        }} else {{
          btn.className = 'quiz-opt text-left px-3.5 py-2.5 min-h-[42px] rounded-lg bg-nordic-950/50 border border-slate-800 text-xs sm:text-sm text-slate-400';
        }}
      }});

      updateScore();
      if (Object.keys(answeredState).length === quizQuestions.length && window.umami && typeof window.umami.track === 'function') {{
        const totalCorrect = Object.values(answeredState).filter(Boolean).length;
        window.umami.track('news-quiz-complete', {{ date: '{story["date"]}', score: totalCorrect }});
      }}
    }}

    function updateScore() {{
      const badge = document.getElementById('quiz-score-badge');
      if (!badge) return;
      const correctCount = Object.values(answeredState).filter(Boolean).length;
      badge.textContent = `Score: ${{correctCount}} / ${{quizQuestions.length}}`;
    }}

    renderQuiz();
  </script>
  <script src="/js/site-nav.js"></script>
  <script src="/js/amazon-router.js"></script>
{render_signup_script()}
</body>
</html>
"""


def render_news_index(stories: list[dict[str, Any]], catalog: dict[str, Any]) -> str:
    esc = html.escape
    site = catalog["site"]
    base = site["base_url"].rstrip("/")

    # Count stories per canonical bucket (preserving bucket order)
    counts: dict[str, int] = {}
    for s in stories:
        counts[s["category"]] = counts.get(s["category"], 0) + 1
    ordered_cats = [b for b, _ in CANONICAL_BUCKETS if counts.get(b, 0) > 0]

    latest = stories[0] if stories else None
    featured_html = ""
    if latest:
        excerpt = " ".join(latest["sentences"][:2])
        featured_html = f"""<section class="rounded-3xl bg-gradient-to-br from-nordic-800 to-nordic-900 border border-slate-700/80 overflow-hidden shadow-2xl grid grid-cols-1 lg:grid-cols-12 items-center">
        <div class="lg:col-span-5 bg-nordic-950 aspect-[16/10] lg:aspect-auto lg:h-full">
          <picture>
            <source srcset="{esc(latest['url_path'])}hero.webp" type="image/webp">
            <img src="{esc(latest['url_path'])}hero.jpg" alt="{esc(latest['english_headline'])}" width="800" height="500" class="w-full h-full object-cover" decoding="async">
          </picture>
        </div>
        <div class="lg:col-span-7 p-6 sm:p-8 flex flex-col justify-between space-y-5">
          <div class="space-y-2.5">
            <div class="flex flex-wrap items-center gap-2 text-xs">
              <span class="px-2.5 py-1 rounded-full bg-amber-500/15 border border-amber-500/40 text-amber-300 font-semibold">Latest Story • {esc(latest['display_date'])}</span>
              <span class="text-slate-300 font-medium">{esc(latest['category'])}</span>
            </div>
            <h2 class="text-2xl sm:text-3xl font-bold text-white leading-snug" lang="da">{esc(latest['danish_headline'])}</h2>
            <p class="text-sm text-amber-300/95">{esc(latest['english_headline'])}</p>
            <p class="text-sm text-slate-300 font-serif-body leading-relaxed" lang="da">{esc(excerpt)}</p>
          </div>
          <div class="flex flex-wrap items-center gap-3 pt-1">
            <a href="{esc(latest['url_path'])}" class="px-5 py-2.5 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs tracking-wide transition-all shadow-lg shadow-amber-500/20 min-h-[42px] inline-flex items-center">
              Read, Listen &amp; Take Quiz →
            </a>
            <span class="text-xs text-slate-400">{len(latest['vocabulary'])} vocab words • Slow audio included</span>
          </div>
        </div>
      </section>"""

    filter_buttons = [
        f'<button type="button" data-filter="ALL" aria-pressed="true" class="cat-pill shrink-0 px-3.5 py-2 rounded-full bg-amber-500 text-slate-950 font-bold text-xs transition-all min-h-[38px]">All Stories ({len(stories)})</button>'
    ]
    for cat in ordered_cats:
        filter_buttons.append(
            f'<button type="button" data-filter="{esc(cat)}" aria-pressed="false" class="cat-pill shrink-0 px-3.5 py-2 rounded-full bg-nordic-800 hover:bg-nordic-700 border border-slate-700 text-slate-200 text-xs font-medium transition-all min-h-[38px]">{esc(cat)} ({counts[cat]})</button>'
        )

    cards_html = []
    for idx, s in enumerate(stories):
        excerpt = s["sentences"][0] if s["sentences"] else ""
        search_blob = f"{s['danish_headline']} {s['english_headline']} {s['category']} {s['raw_category']}".lower()
        is_feat = "true" if idx == 0 else "false"
        cards_html.append(f"""<article class="story-card rounded-2xl bg-nordic-800/60 border border-slate-800 hover:border-amber-500/40 overflow-hidden flex flex-col transition-all group" data-category="{esc(s['category'])}" data-featured="{is_feat}" data-search="{esc(search_blob)}">
          <a href="{esc(s['url_path'])}" class="block aspect-[16/10] bg-nordic-950 overflow-hidden">
            <picture>
              <source srcset="{esc(s['url_path'])}hero.webp" type="image/webp">
              <img src="{esc(s['url_path'])}hero.jpg" alt="{esc(s['english_headline'])}" width="800" height="500" class="w-full h-full object-cover group-hover:scale-[1.03] transition-transform duration-300" loading="lazy" decoding="async">
            </picture>
          </a>
          <div class="p-5 flex-grow flex flex-col justify-between space-y-4">
            <div class="space-y-2">
              <div class="flex items-center justify-between gap-2 text-[11px]">
                <span class="text-amber-400 font-semibold">{esc(s['category'])}</span>
                <span class="text-slate-400">{esc(s['display_date'])}</span>
              </div>
              <h3 class="text-lg font-bold text-white group-hover:text-amber-400 transition-colors leading-snug">
                <a href="{esc(s['url_path'])}" lang="da">{esc(s['danish_headline'])}</a>
              </h3>
              <p class="text-xs text-slate-400">{esc(s['english_headline'])}</p>
              <p class="text-xs text-slate-300 font-serif-body line-clamp-2 pt-1" lang="da">{esc(excerpt)}</p>
            </div>
            <div class="pt-2 border-t border-slate-800/80 flex items-center justify-between text-xs">
              <span class="text-slate-400">Audio + Quiz + Grammar</span>
              <a href="{esc(s['url_path'])}" class="text-amber-400 font-semibold hover:text-amber-300">Read Story →</a>
            </div>
          </div>
        </article>""")

    collection_schema = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Easy Danish News & Stories for Learners | Izaline Book Collection",
        "url": f"{base}/news/",
        "description": "Free daily Danish reading and listening practice with sentence-by-sentence English translations, slow audio, grammar spotlights, and quizzes.",
    }

    return f"""<!DOCTYPE html>
<html lang="en" class="dark">
<head>
{render_head(
    site=site,
    title="Easy Danish News & Stories for Learners (with Audio) | Izaline Book Collection",
    description="Read real Danish news and cultural stories in easy Danish with sentence-by-sentence English translations, slow native audio, grammar spotlights, and quizzes.",
    canonical_path="/news/",
    keywords=["easy danish news", "danish news for learners", "learn danish listening", "slow danish audio"],
    json_ld=[collection_schema],
)}
</head>
<body class="bg-nordic-900 text-slate-100 antialiased min-h-screen flex flex-col selection:bg-amber-500/30 selection:text-amber-300">

{render_header(active="news")}

  <main id="main-content" class="flex-grow max-w-6xl w-full mx-auto px-4 sm:px-6 py-10 sm:py-12 space-y-10">
    <section class="max-w-3xl space-y-3">
      <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs font-semibold">
        Free Daily Reading &amp; Listening Practice • A2–B1
      </div>
      <h1 class="text-3xl sm:text-5xl font-bold text-white leading-tight">Easy Danish News &amp; Cultural Stories</h1>
      <p class="text-base sm:text-lg text-slate-300 font-serif-body leading-relaxed">
        Short, engaging stories from Denmark written for learners—complete with slow audio, tap-to-reveal English translations, grammar spotlights, and quick vocabulary quizzes.
      </p>
    </section>

    {featured_html}

    <section class="space-y-6">
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <h2 class="text-2xl font-bold text-white">Story Archive</h2>
        <div class="w-full md:w-72">
          <label for="news-search" class="sr-only">Search Danish news stories</label>
          <input id="news-search" type="search" placeholder="Search topic, headline, or word..." class="w-full px-3.5 py-2.5 rounded-xl bg-nordic-950 border border-slate-700 text-xs sm:text-sm text-white placeholder-slate-400 focus:border-amber-500 min-h-[40px]">
        </div>
      </div>

      <div class="flex items-center gap-2 overflow-x-auto no-scrollbar sm:flex-wrap pb-1" role="group" aria-label="Filter stories by topic">
        {"".join(filter_buttons)}
      </div>

      <div id="news-grid" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {"".join(cards_html)}
      </div>

      <div id="news-empty-msg" class="hidden p-8 text-center rounded-2xl bg-nordic-800/50 border border-slate-800 text-sm text-slate-300">
        No stories matched that filter. Try clearing your search or selecting All Stories.
      </div>

      <div id="news-load-more-wrap" class="text-center pt-2 hidden">
        <button type="button" id="news-load-more-btn" class="px-5 py-3 rounded-xl bg-nordic-800 hover:bg-nordic-700 border border-slate-700 text-amber-300 font-semibold text-xs min-h-[44px]">
          Load More Stories
        </button>
      </div>
    </section>

{render_three_book_funnel_banner(catalog["books"])}

{render_inline_signup_card(
    site,
    source_tag="news-hub",
    heading="Get New Danish Releases & Weekly Study Highlights",
    subcopy="Join the Izaline Reader List for Book 3 (Avisen), upcoming Graded Classics, and new free listening tools.",
)}
  </main>

{render_footer(site)}

  <script>
    (function () {{
      var activeCat = 'ALL';
      var pageLimit = 12;
      var cards = Array.prototype.slice.call(document.querySelectorAll('.story-card'));
      var searchInput = document.getElementById('news-search');
      var emptyMsg = document.getElementById('news-empty-msg');
      var loadWrap = document.getElementById('news-load-more-wrap');
      var loadBtn = document.getElementById('news-load-more-btn');

      function applyFilters() {{
        var q = (searchInput && searchInput.value ? searchInput.value : '').trim().toLowerCase();
        var matching = [];
        for (var i = 0; i < cards.length; i++) {{
          var card = cards[i];
          var isFeatured = card.dataset.featured === 'true';
          // Hide duplicate featured story when viewing All Stories without search
          if (activeCat === 'ALL' && !q && isFeatured) {{
            card.classList.add('hidden');
            continue;
          }}
          var catOk = activeCat === 'ALL' || card.dataset.category === activeCat;
          var qOk = !q || (card.dataset.search || '').indexOf(q) !== -1;
          if (catOk && qOk) {{
            matching.push(card);
          }} else {{
            card.classList.add('hidden');
          }}
        }}

        var cap = q || activeCat !== 'ALL' ? matching.length : pageLimit;
        for (var j = 0; j < matching.length; j++) {{
          matching[j].classList.toggle('hidden', j >= cap);
        }}

        if (emptyMsg) emptyMsg.classList.toggle('hidden', matching.length > 0);
        if (loadWrap && loadBtn) {{
          var remaining = matching.length - cap;
          loadWrap.classList.toggle('hidden', remaining <= 0);
          if (remaining > 0) {{
            loadBtn.textContent = 'Load More Stories (' + remaining + ' remaining)';
          }}
        }}
      }}

      document.querySelectorAll('.cat-pill').forEach(function (btn) {{
        btn.addEventListener('click', function () {{
          activeCat = btn.dataset.filter || 'ALL';
          document.querySelectorAll('.cat-pill').forEach(function (b) {{
            var active = b === btn;
            b.setAttribute('aria-pressed', String(active));
            b.className = active
              ? 'cat-pill shrink-0 px-3.5 py-2 rounded-full bg-amber-500 text-slate-950 font-bold text-xs transition-all min-h-[38px]'
              : 'cat-pill shrink-0 px-3.5 py-2 rounded-full bg-nordic-800 hover:bg-nordic-700 border border-slate-700 text-slate-200 text-xs font-medium transition-all min-h-[38px]';
          }});
          applyFilters();
        }});
      }});

      if (searchInput) searchInput.addEventListener('input', applyFilters);
      if (loadBtn) {{
        loadBtn.addEventListener('click', function () {{
          pageLimit += 12;
          applyFilters();
        }});
      }}

      applyFilters();
    }})();
  </script>
  <script src="/js/site-nav.js"></script>
  <script src="/js/amazon-router.js"></script>
{render_signup_script()}
</body>
</html>
"""


def write_rss_feed(stories: list[dict[str, Any]], out_path: Path, site: dict[str, Any]) -> None:
    esc = html.escape
    base = site["base_url"].rstrip("/")
    items = []
    for s in stories[:20]:
        audio_file = NEWS_OUT_DIR / s["slug"] / "audio.mp3"
        enclosure = ""
        if audio_file.is_file():
            enclosure = f'\n      <enclosure url="{esc(s["canonical_url"])}audio.mp3" length="{audio_file.stat().st_size}" type="audio/mpeg"/>'
        items.append(f"""    <item>
      <title>{esc(s['danish_headline'])} — {esc(s['english_headline'])}</title>
      <link>{esc(s['canonical_url'])}</link>
      <guid isPermaLink="true">{esc(s['canonical_url'])}</guid>
      <pubDate>{rfc822_date(s['date'])}</pubDate>
      <category>{esc(s['category'])}</category>
      <description>{esc(s['seo_description'])}</description>{enclosure}
    </item>""")

    rss = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>Izaline — Easy Danish News &amp; Stories</title>
    <link>{base}/news/</link>
    <description>Real Danish news stories in clear, slow Danish with English translations, audio, grammar notes, and quizzes.</description>
    <language>da</language>
    <atom:link href="{base}/news/feed.xml" rel="self" type="application/rss+xml"/>
{chr(10).join(items)}
  </channel>
</rss>
"""
    out_path.write_text(rss, encoding="utf-8")


def update_homepage_latest_news(stories: list[dict[str, Any]]) -> bool:
    index_path = SITE_ROOT / "index.html"
    if not index_path.exists() or not stories:
        return False
    content = index_path.read_text(encoding="utf-8")
    start_marker = "<!-- LATEST_NEWS_START -->"
    end_marker = "<!-- LATEST_NEWS_END -->"
    if start_marker not in content or end_marker not in content:
        return False

    esc = html.escape
    cards = []
    for s in stories[:3]:
        cards.append(f"""          <a href="{esc(s['url_path'])}" class="rounded-2xl bg-nordic-900/90 border border-slate-800 hover:border-amber-500/40 overflow-hidden flex flex-col transition-all group">
            <div class="aspect-[16/10] bg-nordic-950 overflow-hidden">
              <picture>
                <source srcset="{esc(s['url_path'])}hero.webp" type="image/webp">
                <img src="{esc(s['url_path'])}hero.jpg" alt="{esc(s['english_headline'])}" width="800" height="500" class="w-full h-full object-cover group-hover:scale-[1.03] transition-transform duration-300" loading="lazy" decoding="async">
              </picture>
            </div>
            <div class="p-5 space-y-2 flex-grow flex flex-col justify-between">
              <div class="space-y-1.5">
                <div class="flex items-center justify-between gap-2 text-[11px]">
                  <span class="text-amber-400 font-semibold">{esc(s['category'])}</span>
                  <span class="text-slate-400">{esc(s['display_date'])}</span>
                </div>
                <h3 class="text-base font-bold text-white group-hover:text-amber-400 transition-colors leading-snug" lang="da">{esc(s['danish_headline'])}</h3>
                <p class="text-xs text-slate-400">{esc(s['english_headline'])}</p>
              </div>
              <div class="pt-2 text-xs font-semibold text-amber-400">Read + Audio + Quiz →</div>
            </div>
          </a>""")

    block = f"""{start_marker}
        <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
{chr(10).join(cards)}
        </div>
        {end_marker}"""

    pattern = re.compile(re.escape(start_marker) + r".*?" + re.escape(end_marker), re.DOTALL)
    index_path.write_text(pattern.sub(lambda _: block, content, count=1), encoding="utf-8")
    return True


def build_news_portal(
    news_src_dir: Path,
    days: int | None = None,
    target_dates: list[str] | None = None,
    as_of: datetime.date | None = None,
    min_date: datetime.date | None = None,
    include_future: bool = False,
    clean: bool = False,
) -> list[dict[str, Any]]:
    catalog = load_catalog()
    site = catalog["site"]
    cutoff = as_of or datetime.date.today()
    stories = load_stories(
        news_src_dir=news_src_dir,
        base_url=site["base_url"],
        target_dates=target_dates,
        days=days,
        as_of=cutoff,
        include_future=include_future,
        min_date=min_date,
    )
    if not stories:
        print(f"[!] No matching stories found in {news_src_dir}")
        return []

    if clean and NEWS_OUT_DIR.exists():
        shutil.rmtree(NEWS_OUT_DIR)
    NEWS_OUT_DIR.mkdir(parents=True, exist_ok=True)

    for idx, story in enumerate(stories):
        article_dir = NEWS_OUT_DIR / story["slug"]
        article_dir.mkdir(parents=True, exist_ok=True)

        has_hero = optimize_hero_image(
            story["source_dir"] / "hero_bg.jpg",
            article_dir / "hero.jpg",
            article_dir / "hero.webp",
        )
        audio_src = story["source_dir"] / "reel_audio.mp3"
        has_audio = audio_src.exists()
        if has_audio:
            shutil.copy2(audio_src, article_dir / "audio.mp3")

        newer_story = stories[idx - 1] if idx > 0 else None
        older_story = stories[idx + 1] if idx + 1 < len(stories) else None

        page_html = render_article_page(
            story,
            catalog,
            prev_story=older_story,
            next_story=newer_story,
            has_hero=has_hero,
            has_audio=has_audio,
        )
        (article_dir / "index.html").write_text(page_html, encoding="utf-8")

    (NEWS_OUT_DIR / "index.html").write_text(render_news_index(stories, catalog), encoding="utf-8")
    write_rss_feed(stories, NEWS_OUT_DIR / "feed.xml", site)
    update_homepage_latest_news(stories)
    urls = write_dynamic_sitemap(SITE_ROOT, site["base_url"])
    print(f"[✓] Built /news/ hub + {len(stories)} WebP story pages + podcast RSS + sitemap.xml ({len(urls)} URLs)")
    return stories


def main() -> None:
    parser = argparse.ArgumentParser(description="Build static Easy Danish News section inside izaline-site")
    parser.add_argument("--news-src", type=str, default=None, help="Directory containing YYYY-MM-DD story packages")
    parser.add_argument("--days", type=int, default=None)
    parser.add_argument("--dates", type=str, default=None)
    parser.add_argument("--as-of", type=str, default=None)
    parser.add_argument("--min-date", type=str, default="2026-11-27")
    parser.add_argument("--include-future", action="store_true")
    parser.add_argument("--clean", action="store_true")
    args = parser.parse_args()

    news_src = resolve_news_src(args.news_src)
    as_of = datetime.date.fromisoformat(args.as_of) if args.as_of else datetime.date.today()
    min_date = datetime.date.fromisoformat(args.min_date) if args.min_date else None
    target_dates = [d.strip() for d in args.dates.split(",") if d.strip()] if args.dates else None

    build_news_portal(
        news_src_dir=news_src,
        days=args.days,
        target_dates=target_dates,
        as_of=as_of,
        min_date=min_date,
        include_future=args.include_future,
        clean=args.clean,
    )


if __name__ == "__main__":
    main()
