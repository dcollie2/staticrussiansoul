#!/usr/bin/env python3
"""
Build script for the Big Russian Soul static site.

Reads the JSON dumps under assets/data/ and rewrites the dynamic regions in
index.html (current-month holidays, recent BRS News) at build time. This lets
the site render correctly even when opened via file:// (where fetch() is
blocked by most browsers).

Usage:
    python3 build.py [--month N]   # N is 1..12; defaults to current month
"""
from __future__ import annotations
import argparse, datetime, html, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / "assets" / "data"
INDEX = ROOT / "index.html"
QUIZ = ROOT / "your-soul" / "index.html"
RESULT = ROOT / "your-soul" / "result.html"
HOLIDAYS = ROOT / "holidays" / "index.html"
INTRODUCTION = ROOT / "introduction" / "index.html"
FAQS = ROOT / "faqs" / "index.html"
ARTICLES_INDEX = ROOT / "articles" / "index.html"
ARTICLES_DIR = ROOT / "articles"
ARTICLE_IMG_DIR = ROOT / "assets" / "img" / "articles"
STORAGE_ROOT = ROOT.parent  # BigRussianSoul2/, where storage/ lives
HOROSCOPES = ROOT / "horoscopes" / "index.html"

ZODIAC_ORDER = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]
ZODIAC_DATES = {
    "Aries":       "Mar 21 – Apr 19",
    "Taurus":      "Apr 20 – May 20",
    "Gemini":      "May 21 – Jun 20",
    "Cancer":      "Jun 21 – Jul 22",
    "Leo":         "Jul 23 – Aug 22",
    "Virgo":       "Aug 23 – Sep 22",
    "Libra":       "Sep 23 – Oct 22",
    "Scorpio":     "Oct 23 – Nov 21",
    "Sagittarius": "Nov 22 – Dec 21",
    "Capricorn":   "Dec 22 – Jan 19",
    "Aquarius":    "Jan 20 – Feb 18",
    "Pisces":      "Feb 19 – Mar 20",
}

MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


def strip_outer_p(s: str) -> str:
    s = (s or "").strip()
    s = re.sub(r"^<p>", "", s)
    s = re.sub(r"</p>\s*$", "", s)
    return s


def fix_cp1251_mojibake(s: str) -> str:
    """The 2018 dump's russian_title fields were cp1251 bytes that got
    interpreted as latin-1 on the way through pgdumplib. Re-decode."""
    if not isinstance(s, str) or not s:
        return s
    try:
        return s.encode("latin-1").decode("cp1251")
    except (UnicodeDecodeError, UnicodeEncodeError):
        return s


_ARTICLE_PAGES = None


def _article_pages() -> dict:
    """{article_id: 'NN-slug.html'} for every article that has its own page
    (active, with a long_description), matching write_article_pages()."""
    global _ARTICLE_PAGES
    if _ARTICLE_PAGES is None:
        articles = json.loads((DATA / "articles.json").read_text())
        _ARTICLE_PAGES = {
            int(a["id"]): f"{a['id']}-{slugify(a.get('title') or '')}.html"
            for a in articles
            if (a.get("state") or "").lower() == "active"
            and (a.get("long_description") or "").strip()
        }
    return _ARTICLE_PAGES


def rewrite_legacy_article_links(html_text: str, root_prefix: str) -> str:
    """Rich-text fields from the Rails site link to articles in its old URL
    format (e.g. href="../../articles/83"). Point them at the static page
    (articles/83-some-slug.html). root_prefix is the path from the rendered
    page back to the site root: "" for the root, "../" one level down.
    Links to articles without a static page are left alone."""
    pages = _article_pages()

    def fix(m):
        aid = int(m.group(3))
        if aid not in pages:
            print(f"  warning: no page for legacy article link {m.group(0)}")
            return m.group(0)
        return f"href={m.group(1)}{root_prefix}articles/{pages[aid]}{m.group(1)}"

    return re.sub(
        r'href=(["\'])((?:\.\./)*|/|https?://(?:www\.)?bigrussiansoul\.com/)'
        r'articles/(\d+)/?\1',
        fix,
        html_text or "",
        flags=re.I,
    )


def _holiday_card(h: dict, month_idx: int, holiday_images: dict = None,
                  root_prefix: str = "") -> str:
    """One holiday card. Click-targetable when long_description, russian_title,
    or a photo exists (gives the modal something extra to show)."""
    title = html.escape(h.get("title") or "")
    date = ""
    if h.get("day"):
        date = f'<span class="holiday-date">{MONTHS[month_idx-1]} {h["day"]}</span>'
    desc = rewrite_legacy_article_links(
        strip_outer_p(h.get("description") or ""), root_prefix)
    has_image = bool(holiday_images and holiday_images.get(int(h["id"])))
    has_more = bool(
        (h.get("long_description") or "").strip()
        or (h.get("russian_title") or "").strip()
        or has_image
    )
    cls = "holiday" + (" has-more" if has_more else "")
    attrs = f' data-holiday-id="{h["id"]}"' if has_more else ""
    role = ' role="button" tabindex="0"' if has_more else ""
    return (
        f'<div class="{cls}"{attrs}{role}>\n'
        f'  <div><span class="holiday-title">{title}</span>{date}</div>\n'
        f'  {f"<p>{desc}</p>" if desc else ""}\n'
        f'</div>'
    )


def render_holidays(month_idx: int, holiday_images: dict = None,
                    root_prefix: str = "") -> str:
    holidays = json.loads((DATA / "holidays.json").read_text())
    items = sorted(
        (h for h in holidays if (h.get("month") or 0) == month_idx),
        key=lambda h: (h.get("day") or 0, h.get("id") or 0),
    )
    if not items:
        return '<p class="empty">No holidays this month.</p>'
    return "\n".join(_holiday_card(h, month_idx, holiday_images, root_prefix) for h in items)


def render_month_tabs(current_month: int) -> str:
    parts = []
    for i, name in enumerate(MONTHS, start=1):
        cls = "month-tab" + (" current" if i == current_month else "")
        parts.append(
            f'<a class="{cls}" data-month="{i}" href="#{name.lower()}">{name}</a>'
        )
    return "\n".join(parts)


def render_month_panels(current_month: int, holiday_images: dict = None,
                        root_prefix: str = "../") -> str:
    holidays = json.loads((DATA / "holidays.json").read_text())
    panels = []
    for m, name in enumerate(MONTHS, start=1):
        items = sorted(
            (h for h in holidays if (h.get("month") or 0) == m),
            key=lambda h: (h.get("day") or 0, h.get("id") or 0),
        )
        hidden = "" if m == current_month else " hidden"
        if not items:
            cards = '<p class="empty">No holidays in this month.</p>'
        else:
            cards = "\n".join(_holiday_card(h, m, holiday_images, root_prefix) for h in items)
        panels.append(
            f'<section class="month-panel" data-month="{m}" id="{name.lower()}"{hidden}>\n'
            f'  <h3 class="month-heading">{name}</h3>\n'
            f'  <div class="month-holidays">\n{cards}\n  </div>\n'
            f'</section>'
        )
    return "\n".join(panels)


def render_holidays_data_script(holiday_images: dict, image_prefix: str,
                                root_prefix: str = "") -> str:
    """Inlined JSON keyed by holiday id. This is the *complete* holiday dataset,
    so the browser can render the current month's list at view time (see
    holidays.js) with no rebuild — the same client-resolves-the-month approach
    used for horoscopes. `has_more` flags which holidays open the detail modal
    (those with a long_description, a russian_title, or a photo)."""
    holidays = json.loads((DATA / "holidays.json").read_text())
    out = {}
    for h in holidays:
        hid = h["id"]
        img = holiday_images.get(int(hid))
        has_more = bool(
            (h.get("long_description") or "").strip()
            or (h.get("russian_title") or "").strip()
            or img
        )
        out[str(hid)] = {
            "id": hid,
            "title": h.get("title") or "",
            "russian_title": fix_cp1251_mojibake(h.get("russian_title") or ""),
            "month": h.get("month"),
            "day": h.get("day"),
            "week": h.get("week"),
            "day_of_week": h.get("day_of_week"),
            "description": rewrite_legacy_article_links(
                h.get("description") or "", root_prefix),
            "long_description": rewrite_legacy_article_links(
                h.get("long_description") or "", root_prefix),
            "image": (image_prefix + img) if img else "",
            "has_more": has_more,
        }
    payload = json.dumps(out, ensure_ascii=False)
    return (
        '<script type="application/json" id="holidays-data">'
        + payload
        + "</script>"
    )


def _copy_record_images(record_type: str, dst_dir: pathlib.Path) -> dict:
    """Generic image copier — copies Active Storage blobs of a given record_type
    out of BigRussianSoul2/storage/ into dst_dir as <id>.<ext>. Returns
    {record_id_int: filename_relative_to_dst_dir}.

    If the storage/ folder isn't reachable (because the static-site folder has
    been split off from its parent BigRussianSoul2 working folder), this falls
    back to whatever images are already on disk in dst_dir. The site can still
    be built and deployed; only the *fresh re-copy* is unavailable."""
    import shutil
    manifest_path = DATA / "image_manifest.json"
    if not manifest_path.exists():
        print(f"  no image_manifest.json — using existing {record_type} images on disk")
        return _existing_images_in(dst_dir)
    manifest = json.loads(manifest_path.read_text())
    ext_for = {
        "image/jpeg": ".jpg",
        "image/jpg":  ".jpg",
        "image/png":  ".png",
        "image/gif":  ".gif",
        "image/webp": ".webp",
    }
    dst_dir.mkdir(parents=True, exist_ok=True)
    by_id = {}
    copied = 0
    storage_available = (STORAGE_ROOT / "storage").exists()
    if not storage_available:
        # No live storage tree — fall back to what's already on disk in dst_dir
        existing = _existing_images_in(dst_dir)
        if existing:
            print(f"  no storage/ tree visible; using {len(existing)} existing {record_type} images on disk")
        return existing
    for entry in manifest:
        if entry.get("record_type") != record_type:
            continue
        rid = entry.get("record_id")
        src_rel = entry.get("on_disk_path")
        ct = entry.get("content_type") or ""
        if not (rid and src_rel and entry.get("exists_on_disk")):
            continue
        ext = ext_for.get(ct.lower())
        if not ext:
            orig = entry.get("original_filename") or ""
            m = re.match(r"^(.*?)(\.[^.]+)?$", orig)
            ext = (m.group(2) or "") if m else ""
            if not ext:
                continue
        src_path = STORAGE_ROOT / src_rel
        if not src_path.exists():
            continue
        dst_name = f"{rid}{ext}"
        shutil.copyfile(src_path, dst_dir / dst_name)
        by_id[int(rid)] = dst_name
        copied += 1
    print(f"  copied {copied} {record_type} images")
    return by_id


def _existing_images_in(dst_dir: pathlib.Path) -> dict:
    """Build a {record_id: filename} map from files already in dst_dir.
    Filenames are expected to be <id>.<ext>."""
    if not dst_dir.exists():
        return {}
    by_id = {}
    for p in dst_dir.iterdir():
        if not p.is_file():
            continue
        stem = p.stem
        if stem.isdigit():
            by_id[int(stem)] = p.name
    return by_id


def copy_article_images() -> dict:
    return _copy_record_images("Article", ROOT / "assets" / "img" / "articles")


def copy_holiday_images() -> dict:
    return _copy_record_images("Holiday", ROOT / "assets" / "img" / "holidays")


def slugify(s: str, maxlen: int = 60) -> str:
    s = re.sub(r"<[^>]+>", "", s or "")
    s = re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").lower()
    return s[:maxlen].strip("-") or "untitled"


def _article_card(a: dict, articles_prefix: str, images_prefix: str, images_by_id: dict,
                  root_prefix: str = "") -> str:
    """One article card. The title links to the per-article page if there's
    a long_description (more on our site); otherwise it links straight to
    the outbound URL. A small 'read more →' link is added when an internal
    page exists. A thumbnail is shown on the left when we have an image."""
    aid = a["id"]
    title = html.escape(a.get("title") or "Untitled")
    url = a.get("url") or ""
    cat = (a.get("category") or "").strip()
    desc = rewrite_legacy_article_links(
        strip_outer_p(a.get("description") or ""), root_prefix)
    long_desc = (a.get("long_description") or "").strip()
    img_name = images_by_id.get(int(aid))

    if long_desc:
        internal_url = f"{articles_prefix}{aid}-{slugify(a.get('title') or '')}.html"
        primary = f'<a class="article-title" href="{html.escape(internal_url, quote=True)}">{title}</a>'
        extras = ""
        if url:
            extras = (
                f' <a class="article-outlink" href="{html.escape(url, quote=True)}" '
                f'target="_blank" rel="noopener">source ↗</a>'
            )
    else:
        if url:
            primary = (
                f'<a class="article-title" href="{html.escape(url, quote=True)}" '
                f'target="_blank" rel="noopener">{title} ↗</a>'
            )
        else:
            primary = f'<span class="article-title">{title}</span>'
        extras = ""

    cat_html = f'<span class="article-cat">{html.escape(cat)}</span>' if cat else ""
    desc_html = f"<p>{desc}</p>" if desc else ""
    thumb_html = ""
    if img_name:
        thumb_url = f"{images_prefix}{img_name}"
        # Thumbnail wraps in the same link the title uses (internal page if available, else outbound)
        if long_desc:
            link_url = f"{articles_prefix}{aid}-{slugify(a.get('title') or '')}.html"
            link_ext = ""
        elif url:
            link_url = url
            link_ext = ' target="_blank" rel="noopener"'
        else:
            link_url = None
            link_ext = ""
        img_tag = f'<img class="article-thumb" src="{html.escape(thumb_url, quote=True)}" alt="" loading="lazy">'
        thumb_html = (
            f'<a class="article-thumb-link" href="{html.escape(link_url, quote=True)}"{link_ext}>{img_tag}</a>'
            if link_url else img_tag
        )

    return (
        '<article class="article">\n'
        f'  {thumb_html}\n'
        '  <div class="article-content">\n'
        f'    <div class="article-head">{primary}{extras}{cat_html}</div>\n'
        f'    {desc_html}\n'
        '  </div>\n'
        '</article>'
    )


def render_news(images_by_id: dict, limit: int = 5) -> str:
    """Recent-articles list for the home page (uses articles/ prefix)."""
    articles = json.loads((DATA / "articles.json").read_text())
    active = [a for a in articles if (a.get("state") or "").lower() == "active"]
    active.sort(key=lambda a: str(a.get("created_at") or ""), reverse=True)
    if not active:
        return '<p class="empty">No articles yet.</p>'
    return "\n".join(
        _article_card(a, "articles/", "assets/img/articles/", images_by_id, "")
        for a in active[:limit]
    )


def render_articles_list(images_by_id: dict) -> str:
    """Full article listing on /articles/index.html (same dir, no prefix)."""
    articles = json.loads((DATA / "articles.json").read_text())
    active = [a for a in articles if (a.get("state") or "").lower() == "active"]
    active.sort(key=lambda a: str(a.get("created_at") or ""), reverse=True)
    if not active:
        return '<p class="empty">No articles yet.</p>'
    return "\n".join(
        _article_card(a, "", "../assets/img/articles/", images_by_id, "../")
        for a in active
    )


def write_article_pages(images_by_id: dict):
    """One HTML page per active article that has a long_description."""
    articles = json.loads((DATA / "articles.json").read_text())
    active = [a for a in articles if (a.get("state") or "").lower() == "active"]
    written = 0
    for a in active:
        long_desc = (a.get("long_description") or "").strip()
        if not long_desc:
            continue
        aid = a["id"]
        slug = slugify(a.get("title") or "")
        path = ARTICLES_DIR / f"{aid}-{slug}.html"
        title = html.escape(a.get("title") or "Untitled")
        url = a.get("url") or ""
        cat = html.escape((a.get("category") or "").strip())
        long_desc_fixed = rewrite_legacy_article_links(
            rewrite_legacy_image_paths(long_desc, "../assets/img/"), "../")
        out_link = (
            f'<p class="article-source">Originally at: '
            f'<a href="{html.escape(url, quote=True)}" target="_blank" rel="noopener">{html.escape(url)}</a></p>'
            if url else ""
        )
        cat_line = f'<p class="article-cat-line">{cat}</p>' if cat else ""
        img_name = images_by_id.get(int(aid))
        photo_html = (
            f'<figure class="article-photo"><img src="../assets/img/articles/{img_name}" alt=""></figure>'
            if img_name else ""
        )
        page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} — BRS News</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Rye&family=Playfair+Display:ital,wght@1,500&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="../assets/css/site.css">
  <link rel="icon" href="../favicon.ico">
</head>
<body>
  <a class="skip-link" href="#main">Skip to content</a>
  <div class="page">

    <header class="brs-header" aria-label="Big Russian Soul">
      <div class="brs-logo">
        <img class="brs-troika" src="../assets/img/troika.png" alt="" aria-hidden="true">
        <div class="brs-wordmark">
          <h1 class="brs-name"><a href="../">BigRussianSoul</a></h1>
          <p class="brs-tagline">Bigger is better — and ours is bigger than yours</p>
        </div>
      </div>
      <div class="tally" aria-live="polite">
        <strong>3,300</strong> true souls identified.<br>
        <strong>2,828</strong> hopeless fakers shamed.
      </div>
    </header>

    <div class="stage">
      <nav class="main-nav" aria-label="Primary">
        <ul>
          <li><a href="../">Home</a></li>
          <li><a href="../introduction/">What is a BRS?</a></li>
          <li><a href="../your-soul/">Rate My BRS</a></li>
          <li><a href="../horoscopes/">Horoscope</a></li>
          <li><a href="./" class="current">BRS News</a></li>
          <li><a href="../faqs/">FAQ</a></li>
          <li><a href="../holidays/">Holidays!</a></li>
        </ul>
      </nav>

      <main class="main-content" id="main" tabindex="-1">
        <p class="article-back"><a href="./">← All BRS News</a></p>
        <h2 class="page-title">{title}</h2>
        {cat_line}
        {photo_html}
        <article class="page-body">
          {long_desc_fixed}
        </article>
        {out_link}
      </main>
    </div>

    <footer class="brs-footer"></footer>

  </div>
</body>
</html>
"""
        path.write_text(page)
        written += 1
    return written


def replace_region(html_text: str, marker_id: str, new_inner: str) -> str:
    """Replace the content between <!-- BUILD:marker_id --> fences.

    Idempotent across rebuilds (the fences stay; only the content between
    them is regenerated). Templates must include both fences inside the
    target element, e.g.:

        <div id="holidays-list">
          <!-- BUILD:holidays-list -->
          ...content...
          <!-- /BUILD:holidays-list -->
        </div>
    """
    start = f"<!-- BUILD:{marker_id} -->"
    end = f"<!-- /BUILD:{marker_id} -->"
    pattern = re.compile(
        re.escape(start) + r".*?" + re.escape(end),
        re.S,
    )
    if not pattern.search(html_text):
        raise SystemExit(
            f"build: fence markers for {marker_id!r} not found "
            f"(expected {start!r} ... {end!r})"
        )
    # Use a lambda replacement (rather than string) so backslash sequences
    # inside new_inner — e.g. JSON's `\n` escapes — are kept literal instead
    # of being interpreted by re.sub.
    replacement = start + "\n" + new_inner + "\n" + end
    return pattern.sub(lambda _m: replacement, html_text)


def render_quiz_questions() -> str:
    """Render the 16 quiz questions + their answers as fieldset/radio markup.
    The form's submit handler in quiz.js reads troikas values from an inlined
    answers-data JSON block (also injected here)."""
    questions = json.loads((DATA / "questions.json").read_text())
    answers = json.loads((DATA / "answers.json").read_text())
    by_qid = {}
    for a in answers:
        if a.get("question_id"):
            by_qid.setdefault(a["question_id"], []).append(a)
    # Sort questions by id (which matches their position in the original form)
    questions.sort(key=lambda q: q["id"])
    blocks = []
    for q in questions:
        qid = q["id"]
        choices = sorted(by_qid.get(qid, []), key=lambda a: a["id"])
        if not choices:
            continue
        items = []
        for a in choices:
            label = a.get("contents") or ""
            items.append(
                f'<li><label><input type="radio" name="question[{qid}]" '
                f'value="{a["id"]}"> {label}</label></li>'
            )
        text = q.get("contents") or ""
        blocks.append(
            f'<fieldset class="quiz-q">\n'
            f'  <legend>{text}</legend>\n'
            f'  <ul>\n    ' + "\n    ".join(items) + "\n  </ul>\n"
            f'</fieldset>'
        )
    # Append the inlined answers-data so quiz.js can score without fetch()
    answers_inline = json.dumps(
        [{"id": a["id"], "troikas": a.get("troikas") or 0} for a in answers],
        ensure_ascii=False,
    )
    blocks.append(
        f'<script type="application/json" id="answers-data">{answers_inline}</script>'
    )
    return "\n".join(blocks)


def rewrite_legacy_image_paths(html_text: str, asset_prefix: str) -> str:
    """The pages.json contents reference images from the original Rails layout
    (e.g. ../../../assets/oldmanwithsoul.jpg). Rewrite them to point at our
    static-site asset folder (asset_prefix = '../assets/img/' for a page one
    level down)."""
    return re.sub(
        r'src=(["\'])(?:\.\./)*assets/([^"\']+)\1',
        lambda m: f'src={m.group(1)}{asset_prefix}{m.group(2)}{m.group(1)}',
        html_text,
    )


def normalize_page_contents(s: str) -> str:
    """The 2018 dump stored some text fields with literal `\\r\\n` escape
    sequences instead of real line breaks. Convert them to real paragraph
    breaks if the content isn't already wrapped in HTML <p> tags."""
    s = (s or "").strip()
    if not s:
        return s
    # The string from JSON may contain literal '\r\n' (4 chars) sequences
    s = s.replace("\\r\\n", "\n").replace("\\n", "\n")
    # If content doesn't appear to be wrapped HTML, wrap it: split paragraphs on
    # blank lines and join with </p><p>.
    if not re.match(r"^\s*<(?:p|blockquote|div|h\d|ul|ol|figure|article|section)\b", s, re.I):
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", s) if p.strip()]
        s = "".join(f"<p>{p}</p>" for p in paragraphs)
    return s


def render_page(permalink: str, asset_prefix: str) -> str:
    """Find the page in pages.json by permalink and return its contents HTML,
    with legacy image paths rewritten and text-mode paragraphs normalized."""
    pages = json.loads((DATA / "pages.json").read_text())
    page = next((p for p in pages if (p.get("permalink") or "") == permalink), None)
    if page is None:
        return f'<p class="empty">Page {permalink!r} not found.</p>'
    content = normalize_page_contents(page.get("contents") or "")
    content = rewrite_legacy_article_links(content, "../")
    return rewrite_legacy_image_paths(content, asset_prefix)


def normalize_prediction(s: str) -> str:
    """Clean up a horoscope prediction: drop the leading 'Aries (Mar 21–...)'
    label some entries have, fix literal \\r\\n, wrap plain text in <p>."""
    s = (s or "").strip()
    if not s:
        return s
    # Strip leading "Sign (date-range)" prefix that some predictions embed
    s = re.sub(
        r"^(Aries|Taurus|Gemini|Cancer|Leo|Virgo|Libra|Scorpio|Sagittarius|Capricorn|Aquarius|Pisces)\s*\([^)]*\)\s*",
        "",
        s,
    )
    # \r\n -> real linebreaks; \xa0 -> regular space
    s = s.replace("\\r\\n", "\n").replace("\\n", "\n").replace(" ", " ")
    # Collapse runs of whitespace
    s = re.sub(r"[ \t]+", " ", s)
    s = s.strip()
    # If not wrapped in HTML, split on blank lines and paragraph it
    if not re.match(r"^\s*<(?:p|blockquote|div|ul|ol|h\d)\b", s, re.I):
        parts = [p.strip() for p in re.split(r"\n\s*\n", s) if p.strip()]
        if len(parts) > 1:
            s = "".join(f"<p>{p}</p>" for p in parts)
        else:
            s = f"<p>{s}</p>"
    return s


def render_horoscope_grid(grouped: dict) -> str:
    """Pre-rendered 12-card grid with one initial random pick per sign.

    This baked content is only the no-JS fallback; horoscopes.js repopulates
    each card with a current-month pick on load."""
    import random
    parts = []
    for sign in ZODIAC_ORDER:
        preds = grouped.get(sign) or []
        choice = random.choice(preds) if preds else None
        initial = choice["html"] if choice else "<p>No horoscope this cycle.</p>"
        icon = sign.lower()
        date = ZODIAC_DATES.get(sign, "")
        parts.append(
            f'<article class="horoscope-card" data-sign="{sign}">\n'
            f'  <header class="horoscope-head">\n'
            f'    <img class="horoscope-icon" src="../assets/img/horoscope/{icon}.gif" alt="" loading="lazy">\n'
            f'    <div>\n'
            f'      <h3 class="horoscope-sign">{sign}</h3>\n'
            f'      <p class="horoscope-dates">{date}</p>\n'
            f'    </div>\n'
            f'  </header>\n'
            f'  <div class="horoscope-text">{initial}</div>\n'
            f'</article>'
        )
    return "\n".join(parts)


def render_horoscope_data() -> str:
    """Group ALL predictions by sign and emit as inline JSON for re-roll.

    Each entry keeps its month as {"m": 1..12, "html": "..."} so the browser
    can filter to the current month on its own — the displayed horoscopes stay
    correct every month with no rebuild or redeploy."""
    horoscopes = json.loads((DATA / "horoscopes.json").read_text())
    grouped = {s: [] for s in ZODIAC_ORDER}
    for h in horoscopes:
        sign = h.get("sign")
        pred = rewrite_legacy_article_links(
            normalize_prediction(h.get("prediction") or ""), "../")
        month = h.get("month")
        m = MONTHS.index(month) + 1 if month in MONTHS else 0
        if sign in grouped and pred and m:
            grouped[sign].append({"m": m, "html": pred})
    payload = json.dumps(grouped, ensure_ascii=False)
    return (
        '<script type="application/json" id="horoscopes-data">'
        + payload
        + "</script>",
        grouped,
    )


def render_faqs(asset_prefix: str) -> str:
    """Render the 20 FAQ items as <details>/<summary> blocks.
    Order matches the original Rails view: `Faq.order(:created_at).all`,
    which gives a conversational flow that the id-order doesn't."""
    faqs = json.loads((DATA / "faqs.json").read_text())
    faqs.sort(key=lambda f: (str(f.get("created_at") or ""), f.get("id") or 0))
    out = []
    for f in faqs:
        q = (f.get("question") or "").strip()
        a = (f.get("answer") or "").strip()
        if not q:
            continue
        a = rewrite_legacy_image_paths(a, asset_prefix)
        a = rewrite_legacy_article_links(a, "../")
        out.append(
            '<details class="faq-item">\n'
            f'  <summary><span class="faq-q">{html.escape(q)}</span></summary>\n'
            f'  <div class="faq-a">{a}</div>\n'
            '</details>'
        )
    return "\n".join(out)


def render_ratings_script() -> str:
    """Build the <script> tag containing the ratings JSON.
    The fence markers in result.html (BUILD:ratings-data) wrap this tag
    so rebuilds remain idempotent and the JSON content stays clean."""
    ratings = json.loads((DATA / "ratings.json").read_text())
    payload = json.dumps(ratings, ensure_ascii=False)
    return (
        '<script type="application/json" id="ratings-data">'
        + payload
        + "</script>"
    )


def replace_header_label(html_text: str, month_idx: int) -> str:
    """Insert the current month name into the 'Upcoming Holidays' header so
    the panel matches what's rendered below."""
    # Match the bare heading OR one already suffixed with "— Month" from a prior
    # build, so re-running stays correct instead of freezing on the first month.
    return re.sub(
        r"<h1>Upcoming Holidays(?: — \w+)?</h1>",
        f"<h1>Upcoming Holidays — {MONTHS[month_idx-1]}</h1>",
        html_text,
        count=1,
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--month", type=int, default=datetime.date.today().month)
    args = p.parse_args()

    if not 1 <= args.month <= 12:
        raise SystemExit("--month must be in 1..12")

    print("build: copying record images...")
    images_by_id = copy_article_images()
    holiday_images = copy_holiday_images()

    src = INDEX.read_text()
    src = replace_region(src, "holidays-list", render_holidays(args.month, holiday_images, ""))
    src = replace_region(src, "news-list", render_news(images_by_id, limit=5))
    if "<!-- BUILD:holidays-data -->" in src:
        src = replace_region(src, "holidays-data",
                             render_holidays_data_script(holiday_images, "assets/img/holidays/", ""))
    # Only inject the month-label the first time we see the bare h1
    src = replace_header_label(src, args.month)
    INDEX.write_text(src)
    print(f"build: rendered index.html for month {args.month} ({MONTHS[args.month-1]})")

    if QUIZ.exists():
        quiz_src = QUIZ.read_text()
        quiz_src = replace_region(quiz_src, "quiz-questions", render_quiz_questions())
        QUIZ.write_text(quiz_src)
        print("build: rendered your-soul/index.html")

    if RESULT.exists():
        result_src = RESULT.read_text()
        result_src = replace_region(result_src, "ratings-data", render_ratings_script())
        RESULT.write_text(result_src)
        print("build: rendered your-soul/result.html")

    if HOLIDAYS.exists():
        hol_src = HOLIDAYS.read_text()
        hol_src = replace_region(hol_src, "month-tabs", render_month_tabs(args.month))
        hol_src = replace_region(hol_src, "month-panels",
                                 render_month_panels(args.month, holiday_images, "../"))
        hol_src = replace_region(hol_src, "holidays-data",
                                 render_holidays_data_script(holiday_images, "../assets/img/holidays/", "../"))
        HOLIDAYS.write_text(hol_src)
        print("build: rendered holidays/index.html")

    if INTRODUCTION.exists():
        intro_src = INTRODUCTION.read_text()
        intro_src = replace_region(
            intro_src, "page-introduction",
            render_page("introduction", "../assets/img/"),
        )
        INTRODUCTION.write_text(intro_src)
        print("build: rendered introduction/index.html")

    if FAQS.exists():
        faq_src = FAQS.read_text()
        faq_src = replace_region(faq_src, "page-faqs", render_page("faqs", "../assets/img/"))
        faq_src = replace_region(faq_src, "faqs-list", render_faqs("../assets/img/"))
        FAQS.write_text(faq_src)
        print("build: rendered faqs/index.html")

    if ARTICLES_INDEX.exists():
        a_src = ARTICLES_INDEX.read_text()
        a_src = replace_region(a_src, "page-articles", render_page("articles", "../assets/img/"))
        a_src = replace_region(a_src, "articles-list", render_articles_list(images_by_id))
        ARTICLES_INDEX.write_text(a_src)
        n = write_article_pages(images_by_id)
        print(f"build: rendered articles/index.html + {n} per-article pages")

    if HOROSCOPES.exists():
        h_src = HOROSCOPES.read_text()
        h_src = replace_region(h_src, "page-horoscopes", render_page("horoscopes", "../assets/img/"))
        data_script, grouped = render_horoscope_data()
        h_src = replace_region(h_src, "horoscope-grid", render_horoscope_grid(grouped))
        h_src = replace_region(h_src, "horoscopes-data", data_script)
        HOROSCOPES.write_text(h_src)
        print("build: rendered horoscopes/index.html")


if __name__ == "__main__":
    main()
