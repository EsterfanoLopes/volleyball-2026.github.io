#!/usr/bin/env python3
"""Build the Volley 2026 season wrap-up static site.

Reads the markdown wrap-up and the fee-sharing CSV from the parent folder,
then writes a self-contained GitHub Pages friendly site (index.html + assets).
Only the Python standard library is required.

Usage:
    python3 build.py
"""
from __future__ import annotations

import csv
import html
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent
MD_PATH = ROOT / "Volley 2026 Season Wrap-up.md"
CSV_PATH = ROOT / "Volley Fee Sharing - 2026.csv"
OUT_PATH = SITE / "index.html"


# ---------------------------------------------------------------------------
# Markdown parsing (just the small subset used by the wrap-up)
# ---------------------------------------------------------------------------

@dataclass
class Block:
    kind: str
    text: str = ""
    items: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)


def parse_markdown(md: str) -> list[Block]:
    lines = md.splitlines()
    blocks: list[Block] = []
    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.strip()
        if not line:
            i += 1
            continue
        if line.startswith("# "):
            blocks.append(Block("h1", line[2:].strip()))
            i += 1
            continue
        if line.startswith("## "):
            blocks.append(Block("h2", line[3:].strip()))
            i += 1
            continue
        if line.startswith("### "):
            blocks.append(Block("h3", line[4:].strip()))
            i += 1
            continue
        if line == "---":
            blocks.append(Block("hr"))
            i += 1
            continue
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                rows.append(cells)
                i += 1
            blocks.append(Block("table", rows=rows))
            continue
        if line.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(lines[i].strip()[2:].strip())
                i += 1
            blocks.append(Block("list", items=items))
            continue
        para = [line]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if not nxt or nxt.startswith(("#", "- ", "|", "---")):
                break
            para.append(nxt)
            i += 1
        blocks.append(Block("p", " ".join(para)))
    return blocks


def inline(text: str) -> str:
    """Escape and convert the small inline markdown subset to HTML."""
    s = html.escape(text, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", s)
    return s


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text or "section"


def is_separator_row(cells: list[str]) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", c.strip()) for c in cells)


# ---------------------------------------------------------------------------
# Section metadata
# ---------------------------------------------------------------------------

META = {
    "headlines": dict(
        icon="🏆", title="The Quick Headlines", nav="Headlines",
        eyebrow="the season in four bites",
    ),
    "roll-call": dict(
        icon="🌟", title="The Roll Call — The Whole Crew", nav="The Crew",
        eyebrow="every player, one big shout-out",
    ),
    "days": dict(
        icon="🗓️", title="Saturdays, Sundays & Bonus Days", nav="Days",
        eyebrow="when the sand was busiest",
    ),
    "locations": dict(
        icon="📍", title="Lovely Locations", nav="Locations",
        eyebrow="four courts, one home",
    ),
    "money": dict(
        icon="💶", title="The Money Story", nav="Money",
        eyebrow="the fee-sharing bit",
    ),
    "superlatives": dict(
        icon="🌟", title="Session Superlatives", nav="Superlatives",
        eyebrow="big days, small days, best stories",
    ),
    "buy": dict(
        icon="🏖️", title="What €1,929.66 Could Buy in Beach Volleyball",
        nav="Wish list", eyebrow="the fun maths",
    ),
    "insights": dict(
        icon="📊", title="Insights at a Glance", nav="Insights",
        eyebrow="every number in one place",
    ),
    "ranking": dict(
        icon="🏅", title="The Full Attendance Ranking", nav="Ranking",
        eyebrow="most sessions to least",
    ),
}


def classify_section(title: str) -> str:
    if "Quick Headlines" in title:
        return "headlines"
    if "Roll Call" in title:
        return "roll-call"
    if "Saturdays, Sundays" in title:
        return "days"
    if "Lovely Locations" in title:
        return "locations"
    if "Money Story" in title:
        return "money"
    if "Session Superlatives" in title:
        return "superlatives"
    if "What €1,929.66" in title or "Could Buy" in title:
        return "buy"
    if "Insights at a Glance" in title:
        return "insights"
    return slugify(title)


# ---------------------------------------------------------------------------
# HTML rendering helpers
# ---------------------------------------------------------------------------

FACT_ICONS = {
    "headlines": ["🏐", "🥇", "💪", "💶"],
    "days": ["🗓️", "☀️", "🌅", "🎉"],
    "locations": ["📍", "🌊", "🏐", "🏖️", "🧭"],
    "money": ["💶", "📊", "↔️", "💸", "🪙", "🧾", "⏱️", "🏷️", "📈", "📉", "🗓️"],
    "superlatives": ["🏐", "🐚", "📊", "🏁"],
    "buy": ["🏐", "🥅", "🏆", "🔁", "⏳", "🍹", "🏖️", "🧴"],
}


def initials(name: str) -> str:
    main = re.sub(r"\(.*?\)", "", name).strip()
    words = re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9]+", main)
    paren = re.search(r"\((.*?)\)", name)
    if len(words) >= 2:
        return (words[0][0] + words[-1][0]).upper()
    if words:
        first = words[0]
        out = first[:2].upper()
        if paren:
            pw = re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9]+", paren.group(1))
            if pw:
                out = first[0].upper() + pw[0][0].upper()
        return out
    return "🏐"


def render_person(item: str, index: int) -> str:
    m = re.match(r"^\*\*(.+?)\*\*\s+[—–-]\s+(.*)$", item)
    if m:
        name, detail = m.group(1), m.group(2)
    else:
        name, detail = item, ""
    variant = index % 6
    delay = min(index * 30, 420)
    return f"""<li class="person person--c{variant}" style="--d:{delay}ms">
  <span class="person__avatar" aria-hidden="true">{html.escape(initials(name))}</span>
  <div class="person__text">
    <h4>{inline(name)}</h4>
    <p>{inline(detail)}</p>
  </div>
</li>"""


def render_roster_note(text: str) -> str:
    matches = [m for m in re.finditer(r"\*\*(.+?)\*\*", text) if not m.group(1)[:1].isdigit()]
    if not matches:
        return f'<div class="roster-note"><p class="roster-note__intro">{inline(text)}</p></div>'

    intro = text[: matches[0].start()].rstrip()
    outro = text[matches[-1].end() :].lstrip(" ,.")
    names = "".join(f"<li>{inline(match.group(1))}</li>" for match in matches)
    return f"""<div class="roster-note">
  <p class="roster-note__intro">{inline(intro)}</p>
  <ul class="roster-names">{names}</ul>
  <p class="roster-note__outro">{inline(outro)}</p>
</div>"""


def render_list(items: list[str], section: str, subheading: str | None) -> str:
    if section == "roll-call":
        return '<ul class="people-grid">\n' + "\n".join(
            render_person(item, i) for i, item in enumerate(items)
        ) + "\n</ul>"

    if section == "headlines":
        lis = []
        for i, item in enumerate(items, 1):
            lis.append(
                f'<li class="headline-card"><span class="headline-card__num" aria-hidden="true">{i:02d}</span>'
                f'<p>{inline(item)}</p></li>'
            )
        return '<ul class="headline-grid">\n' + "\n".join(lis) + "\n</ul>"

    if section == "buy":
        icons = FACT_ICONS["buy"]
        lis = []
        for i, item in enumerate(items):
            icon = icons[i] if i < len(icons) else "🌊"
            lis.append(
                f'<li class="buy-card"><span class="buy-card__icon" aria-hidden="true">{icon}</span>'
                f'<div class="buy-card__text">{inline(item)}</div></li>'
            )
        return '<ul class="buy-grid">\n' + "\n".join(lis) + "\n</ul>"

    icons = FACT_ICONS.get(section, [])
    lis = []
    for i, item in enumerate(items):
        icon = icons[i] if i < len(icons) else "💠"
        lis.append(
            f'<li class="fact"><span class="fact__icon" aria-hidden="true">{icon}</span>'
            f'<p>{inline(item)}</p></li>'
        )
    return '<ul class="fact-list">\n' + "\n".join(lis) + "\n</ul>"


def render_table(rows: list[list[str]], section: str) -> str:
    if not rows:
        return ""
    sep_index = 1 if len(rows) > 1 and is_separator_row(rows[1]) else None
    header = rows[0]
    body = rows[2:] if sep_index is not None else rows[1:]

    table_class = {
        "locations": "location-table",
        "insights": "insights-table",
    }.get(section, "data-table")

    caption = {
        "locations": "Sessions, attendance, costs and average fees per beach volleyball location.",
        "insights": "All 60 season insights in one searchable table.",
    }.get(section, "Season data table.")

    wrap_class = "table-wrap table-wrap--tall" if section == "insights" else "table-wrap"
    table_id = ' id="insights-table"' if section == "insights" else ""

    toolbar = ""
    if section == "insights":
        toolbar = f"""<div class="table-tools">
  <label class="search">
    <span class="search__icon" aria-hidden="true">🔎</span>
    <span class="sr-only">Search the insights</span>
    <input type="search" id="insights-search" placeholder="Find an insight…" autocomplete="off">
  </label>
  <div class="chips" id="insights-chips" role="group" aria-label="Filter insights by category"></div>
  <p class="table-status" id="insights-status" role="status" aria-live="polite">Showing all {len(body)} insights.</p>
</div>"""

    out = [toolbar, f'<div class="{wrap_class}">', f'<table class="{table_class}"{table_id}>',
           f'<caption class="sr-only">{caption}</caption>', "<thead><tr>"]
    for cell in header:
        out.append(f'<th scope="col">{inline(cell)}</th>')
    out.append("</tr></thead><tbody>")

    for row in body:
        if not any(row):
            continue
        if section == "insights":
            category = row[1] if len(row) > 1 else ""
            cat_slug = slugify(category)
            cells = []
            for i, cell in enumerate(row):
                if i == 1:
                    cells.append(f'<td><span class="category cat--{cat_slug}">{inline(cell)}</span></td>')
                elif i == 0:
                    cells.append(f'<td class="insight-num">{inline(cell)}</td>')
                else:
                    cells.append(f"<td>{inline(cell)}</td>")
            out.append(
                f'<tr class="insight-row" data-category="{html.escape(category, quote=True)}">'
                + "".join(cells) + "</tr>"
            )
        else:
            cells = []
            for cell in row:
                cells.append(f"<td>{inline(cell)}</td>")
            out.append("<tr>" + "".join(cells) + "</tr>")

    out.append("</tbody></table></div>")
    return "\n".join(out)


def render_section(title: str, blocks: list[Block]) -> str:
    slug = classify_section(title)
    meta = META.get(slug, dict(icon="🌊", title=title, nav=title, eyebrow=""))
    body_parts: list[str] = []
    subheading: str | None = None

    for index, block in enumerate(blocks):
        if block.kind == "hr":
            continue
        if block.kind == "h3":
            subheading = block.text
            count_html = ""
            if slug == "roll-call":
                nxt = blocks[index + 1] if index + 1 < len(blocks) else None
                count = None
                if nxt and nxt.kind == "list":
                    count = len(nxt.items)
                elif nxt and nxt.kind == "p" and "Roster" in block.text:
                    bold = re.findall(r"\*\*(.+?)\*\*", nxt.text)
                    count = len([name for name in bold if not name[:1].isdigit()])
                if count is not None:
                    label = "names" if "Roster" in block.text else "players"
                    count_html = f' <span class="subheading__count">{count} {label}</span>'
            sub_id = slugify(block.text)
            body_parts.append(
                f'<h3 class="subheading" id="{sub_id}">{inline(block.text)}{count_html}'
                f'<a class="heading-anchor" href="#{sub_id}" aria-hidden="true" tabindex="-1">#</a></h3>'
            )
            continue
        if block.kind == "list":
            body_parts.append(render_list(block.items, slug, subheading))
            continue
        if block.kind == "table":
            body_parts.append(render_table(block.rows, slug))
            continue
        if block.kind == "p":
            if "Roster Crew" in (subheading or ""):
                body_parts.append(render_roster_note(block.text))
            else:
                body_parts.append(f'<p class="section__lead">{inline(block.text)}</p>')
            continue
        if block.kind == "h2":
            continue
        if block.kind == "h1":
            continue

    extra_class = " section--dark" if slug == "money" else ""
    return f"""<section class="section section--{slug}{extra_class} reveal" id="{slug}" aria-labelledby="{slug}-title" data-watermark="{meta['icon']}">
  <div class="section__head">
    <span class="section__icon" aria-hidden="true">{meta['icon']}</span>
    <div>
      <p class="section__eyebrow">{meta['eyebrow']}</p>
      <h2 id="{slug}-title">{meta['title']}<a class="heading-anchor" href="#{slug}" aria-hidden="true" tabindex="-1">#</a></h2>
    </div>
  </div>
  <div class="section__body">
    {''.join(body_parts)}
  </div>
</section>"""


# ---------------------------------------------------------------------------
# Ranking table
# ---------------------------------------------------------------------------

def money_value(raw: str) -> float:
    raw = raw.strip()
    if not raw:
        return 0.0
    return float(raw.replace("€", "").replace(".", "").replace(",", "."))


def fmt_money(value: float) -> str:
    return f"€{value:,.2f}"


def read_players(md_text: str) -> list[dict]:
    """Read players from the sheet, keeping only names the wrap-up mentions.

    The wrap-up deliberately leaves out one person from the sheet. Deriving the
    ranking names from the markdown means the site can never reintroduce a name
    the wrap-up does not use.
    """
    mentioned = {match.group(1).strip() for match in re.finditer(r"\*\*(.+?)\*\*", md_text)}

    with CSV_PATH.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh))
    players = []
    for row in rows[1:]:
        if not row or not row[0].strip() or row[0].strip() == "Where?":
            break
        name = row[0].strip()
        if name not in mentioned:
            continue
        days = int(row[28])
        total = money_value(row[29])
        players.append({"name": name, "days": days, "total": total})
    return players


def render_ranking(md_text: str) -> str:
    players = read_players(md_text)
    active = sorted(
        [p for p in players if p["days"] > 0],
        key=lambda p: (-p["days"], -p["total"], p["name"]),
    )
    waiting = sorted([p for p in players if p["days"] == 0], key=lambda p: p["name"])
    medals = ["🥇", "🥈", "🥉"]

    active_rows = []
    for rank, player in enumerate(active, 1):
        name = html.escape(player["name"])
        avg = player["total"] / player["days"] if player["days"] else 0
        medal = medals[rank - 1] if rank <= 3 else ""
        rank_html = f'<span class="rank-medal" aria-hidden="true">{medal}</span>{rank}' if medal else str(rank)
        pct = min(player["days"] / 27 * 100, 100)
        top_class = f" top-{rank}" if rank <= 3 else ""
        active_rows.append(
            f'<tr class="ranking-row{top_class}" data-name="{html.escape(player["name"], quote=True)}" data-played="1">'
            f'<td class="rank">{rank_html}</td>'
            f'<td class="player-cell">{name}</td>'
            f'<td class="sessions-cell"><span class="sessions-num">{player["days"]}</span>'
            f'<span class="meter" aria-hidden="true"><span style="width:{pct:.1f}%"></span></span></td>'
            f'<td class="money">{fmt_money(player["total"])}</td>'
            f'<td class="money">{fmt_money(avg)}</td>'
            f"</tr>"
        )

    waiting_rows = []
    for player in waiting:
        waiting_rows.append(
            f'<tr class="ranking-row is-zero" data-name="{html.escape(player["name"], quote=True)}" data-played="0">'
            f'<td class="rank">—</td>'
            f'<td class="player-cell">{html.escape(player["name"])}</td>'
            f'<td class="waiting-cell"><span class="zero-pill">Yet to debut</span></td>'
            f'<td class="money">€0.00</td>'
            f'<td class="money">—</td>'
            f"</tr>"
        )

    total_count = len(active) + len(waiting)
    return f"""<section class="section section--ranking reveal" id="ranking" aria-labelledby="ranking-title" data-watermark="🏅">
  <div class="section__head">
    <span class="section__icon" aria-hidden="true">🏅</span>
    <div>
      <p class="section__eyebrow">{META['ranking']['eyebrow']}</p>
      <h2 id="ranking-title">The Full Attendance Ranking<a class="heading-anchor" href="#ranking" aria-hidden="true" tabindex="-1">#</a></h2>
    </div>
  </div>
  <div class="section__body">
    <p class="section__lead">Every player named in this wrap-up, sorted by sessions attended. Ties are broken by total spent, then alphabetically. The names still waiting for a debut are at the bottom — the sand is ready when you are.</p>
    <div class="table-tools">
      <label class="search">
        <span class="search__icon" aria-hidden="true">🔎</span>
        <span class="sr-only">Search the ranking</span>
        <input type="search" id="ranking-search" placeholder="Find a name…" autocomplete="off">
      </label>
      <div class="chips" id="ranking-chips" role="group" aria-label="Filter ranking">
        <button class="chip is-active" data-mode="all" aria-pressed="true">All <span>{total_count}</span></button>
        <button class="chip" data-mode="played" aria-pressed="false">Played <span>{len(active)}</span></button>
        <button class="chip" data-mode="waiting" aria-pressed="false">Yet to play <span>{len(waiting)}</span></button>
      </div>
      <p class="table-status" id="ranking-status" role="status" aria-live="polite">Showing all {total_count} names.</p>
    </div>
    <div class="table-wrap table-wrap--tall">
      <table class="ranking-table" id="ranking-table">
        <caption class="sr-only">Full attendance ranking by sessions played, with total spent and average fee per session.</caption>
        <thead><tr>
          <th scope="col">#</th>
          <th scope="col">Player</th>
          <th scope="col">Sessions</th>
          <th scope="col">Total spent</th>
          <th scope="col">Avg / session</th>
        </tr></thead>
        <tbody id="ranking-played">{''.join(active_rows)}</tbody>
        <tbody id="ranking-waiting">
          <tr class="group-row" data-group="1">
            <td colspan="5"><span>🌊 Still waiting for a debut</span><small>{len(waiting)} names · 0 sessions · €0.00 so far</small></td>
          </tr>
          {''.join(waiting_rows)}
        </tbody>
      </table>
    </div>
  </div>
</section>"""


# ---------------------------------------------------------------------------
# Assemble page
# ---------------------------------------------------------------------------

def build_sections(md_blocks: list[Block]) -> tuple[str, str, str]:
    """Return (intro_html, sections_html, notes_html)."""
    intro_paragraph = ""
    notes = ""
    sections: list[tuple[str, list[Block]]] = []
    current: tuple[str, list[Block]] | None = None

    for block in md_blocks:
        if block.kind == "h2":
            if current:
                sections.append(current)
            current = (block.text, [])
            continue
        if block.kind == "p" and block.text.startswith("*Notes:"):
            notes = block.text
            continue
        if current is not None:
            current[1].append(block)
        else:
            if block.kind == "p" and block.text.startswith("What a season!"):
                intro_paragraph = block.text

    if current:
        sections.append(current)

    sections_html = "\n".join(render_section(title, blocks) for title, blocks in sections)
    intro_html = f"""<section class="intro" aria-label="Introduction">
  <p class="intro__script">what a season!</p>
  <p class="intro__text">{inline(intro_paragraph)}</p>
</section>"""

    notes_html = ""
    if notes:
        notes_html = f"""<aside class="source-note reveal">
  <span class="source-note__icon" aria-hidden="true">🐚</span>
  <p>{inline(notes)}</p>
</aside>"""

    return intro_html, sections_html, notes_html


def build_nav() -> str:
    order = ["headlines", "roll-call", "days", "locations", "money", "superlatives", "buy", "insights", "ranking"]
    return "\n".join(
        f'<a href="#{slug}">{META[slug]["nav"]}</a>' for slug in order
    )


def build_stats() -> str:
    stats = [
        ("🏐", "27", "sessions", "0", ""),
        ("👟", "269", "player-sessions", "0", ""),
        ("📝", "58", "names on the sheet", "0", ""),
        ("🙌", "36", "played at least once", "0", ""),
        ("💶", "1929.66", "in the pot", "2", "€"),
        ("✨", "4.66", "left over", "2", "€"),
    ]
    cards = []
    for icon, value, label, decimals, prefix in stats:
        cards.append(
            f'<div class="stat">'
            f'<span class="stat__icon" aria-hidden="true">{icon}</span>'
            f'<span class="stat__value">{prefix}<span data-count="{value}" data-decimals="{decimals}">{value}</span></span>'
            f'<span class="stat__label">{label}</span>'
            f"</div>"
        )
    return '<div class="stats-band">' + "".join(cards) + "</div>"


def build_page(md_text: str) -> str:
    blocks = parse_markdown(md_text)
    intro_html, sections_html, notes_html = build_sections(blocks)
    ranking_html = render_ranking(md_text)

    page = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Volley 2026 — Season Wrap-Up 🏐</title>
  <meta name="description" content="A beach-volleyball season wrap-up: 27 sessions, 4 courts, one whole roster and €1,929.66 of sand, serves and shared fees.">
  <meta name="theme-color" content="#ffcf70">
  <meta property="og:title" content="Volley 2026 — Season Wrap-Up">
  <meta property="og:description" content="27 sessions, 4 courts, one whole crew. The 2026 beach volleyball season in numbers and stories.">
  <meta property="og:type" content="website">
  <link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Anton&family=Caveat:wght@600;700&family=Outfit:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="assets/style.css">
  <script>document.documentElement.classList.add('js');</script>
</head>
<body>
  <a class="skip-link" href="#main">Skip to content</a>
  <div class="scroll-progress" aria-hidden="true"><span id="scroll-progress"></span></div>

  <header class="site-header" id="site-header">
    <div class="site-header__inner">
      <a class="brand" href="#top" aria-label="Volley 2026 — back to top">
        <span class="brand__ball" aria-hidden="true">🏐</span>
        <span class="brand__text">Volley <em>2026</em></span>
      </a>
      <button class="nav-toggle" type="button" aria-controls="site-nav" aria-expanded="false">
        <span class="sr-only">Open menu</span>
        <span class="nav-toggle__bars" aria-hidden="true"><span></span><span></span><span></span></span>
      </button>
      <nav class="site-nav" id="site-nav" aria-label="Sections">
        __NAV__
      </nav>
    </div>
  </header>

  <main id="main">
    <section class="hero" id="top">
      <div class="hero__scene" aria-hidden="true">
        <div class="sun"></div>
        <div class="cloud cloud--1"></div>
        <div class="cloud cloud--2"></div>
        <div class="cloud cloud--3"></div>
        <svg class="bird bird--1" viewBox="0 0 70 24"><path d="M3 16 Q18 3 35 15 Q52 3 67 16" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"/></svg>
        <svg class="bird bird--2" viewBox="0 0 70 24"><path d="M3 16 Q18 3 35 15 Q52 3 67 16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>
        <div class="ball-wrap">
          <svg class="volleyball" viewBox="0 0 220 220" role="img" aria-label="Beach volleyball">
            <defs>
              <radialGradient id="ballShine" cx="34%" cy="26%" r="78%">
                <stop offset="0" stop-color="#fffef8"/>
                <stop offset=".68" stop-color="#fff4d8"/>
                <stop offset="1" stop-color="#efd6a4"/>
              </radialGradient>
              <clipPath id="ballClip"><circle cx="110" cy="110" r="101"/></clipPath>
            </defs>
            <circle cx="110" cy="110" r="102" fill="url(#ballShine)" stroke="#0b3c5d" stroke-width="3"/>
            <g clip-path="url(#ballClip)">
              <path d="M-30 76 Q110 8 250 76" fill="none" stroke="#00b4d8" stroke-width="30" opacity=".92"/>
              <path d="M-30 150 Q110 218 250 150" fill="none" stroke="#ffb703" stroke-width="26" opacity=".95"/>
              <path d="M58 -20 Q18 110 58 240" fill="none" stroke="#ff6b5f" stroke-width="17" opacity=".9"/>
              <path d="M170 -20 Q214 110 170 240" fill="none" stroke="#023e8a" stroke-width="9" opacity=".82"/>
              <circle cx="72" cy="58" r="23" fill="#fff" opacity=".28"/>
            </g>
          </svg>
          <span class="ball-shadow" aria-hidden="true"></span>
        </div>
        <div class="sand-particles" id="sand-particles"></div>
      </div>

      <div class="hero__content">
        <p class="hero__kicker">7 March — 22 November 2026 · sand, serves &amp; shared fees</p>
        <h1><span class="hero__word">Volley</span><span class="hero__year">2026</span></h1>
        <p class="hero__tag">Season Wrap-Up</p>
        <p class="hero__lede">Twenty-seven sessions, four courts, one whole crew — and a season worth celebrating. Every serve, every sand dive, every shared fee is in here.</p>
        <div class="hero__chips">
          <span class="hero-chip">🏐 27 sessions</span>
          <span class="hero-chip">👟 269 player-sessions</span>
          <span class="hero-chip">💶 €1,929.66 in the pot</span>
        </div>
        <a class="hero__cta" href="#headlines">Jump into the season <span aria-hidden="true">↓</span></a>
      </div>

      <div class="waves" aria-hidden="true">
        <svg class="wave-layer wave-layer--1" viewBox="0 0 2880 200" preserveAspectRatio="none" focusable="false">
          <path class="wave-fill" d="M0,84 C120,44 240,124 360,84 C480,44 600,124 720,84 C840,44 960,124 1080,84 C1200,44 1320,124 1440,84 C1560,44 1680,124 1800,84 C1920,44 2040,124 2160,84 C2280,44 2400,124 2520,84 C2640,44 2760,124 2880,84 L2880,200 L0,200 Z"/>
          <path class="wave-foam" d="M0,84 C120,44 240,124 360,84 C480,44 600,124 720,84 C840,44 960,124 1080,84 C1200,44 1320,124 1440,84 C1560,44 1680,124 1800,84 C1920,44 2040,124 2160,84 C2280,44 2400,124 2520,84 C2640,44 2760,124 2880,84"/>
        </svg>
        <svg class="wave-layer wave-layer--2" viewBox="0 0 2880 200" preserveAspectRatio="none" focusable="false">
          <path class="wave-fill" d="M0,104 C120,144 240,64 360,104 C480,144 600,64 720,104 C840,144 960,64 1080,104 C1200,144 1320,64 1440,104 C1560,144 1680,64 1800,104 C1920,144 2040,64 2160,104 C2280,144 2400,64 2520,104 C2640,144 2760,64 2880,104 L2880,200 L0,200 Z"/>
          <path class="wave-foam" d="M0,104 C120,144 240,64 360,104 C480,144 600,64 720,104 C840,144 960,64 1080,104 C1200,144 1320,64 1440,104 C1560,144 1680,64 1800,104 C1920,144 2040,64 2160,104 C2280,144 2400,64 2520,104 C2640,144 2760,64 2880,104"/>
        </svg>
        <svg class="wave-layer wave-layer--3" viewBox="0 0 2880 200" preserveAspectRatio="none" focusable="false">
          <defs>
            <linearGradient id="waveDeep" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stop-color="#1aa6cb"/>
              <stop offset=".56" stop-color="#0077b6"/>
              <stop offset="1" stop-color="#005f8f"/>
            </linearGradient>
          </defs>
          <path class="wave-fill" d="M0,128 C120,108 240,148 360,128 C480,108 600,148 720,128 C840,108 960,148 1080,128 C1200,108 1320,148 1440,128 C1560,108 1680,148 1800,128 C1920,108 2040,148 2160,128 C2280,108 2400,148 2520,128 C2640,108 2760,148 2880,128 L2880,200 L0,200 Z"/>
          <path class="wave-foam" d="M0,128 C120,108 240,148 360,128 C480,108 600,148 720,128 C840,108 960,148 1080,128 C1200,108 1320,148 1440,128 C1560,108 1680,148 1800,128 C1920,108 2040,148 2160,128 C2280,108 2400,148 2520,128 C2640,108 2760,148 2880,128"/>
        </svg>
      </div>
    </section>

    __INTRO__

    __STATS__

    <div class="sections">
      __SECTIONS__
      __RANKING__
      __NOTES__
    </div>
  </main>

  <footer class="site-footer">
    <div class="footer__inner">
      <p class="footer__script">See you on the sand in 2027.</p>
      <p class="footer__copy">Made with sun, sand and a little CSS for the Volley 2026 crew. 🏐</p>
      <div class="footer__links">
        <a href="#top">Back to top ↑</a>
        <a href="assets/volley-2026-wrap-up.md" download>Download the markdown</a>
      </div>
    </div>
  </footer>

  <button class="to-top" type="button" aria-label="Back to top">↑</button>
  <script src="assets/app.js"></script>
</body>
</html>
"""
    page = page.replace("__NAV__", build_nav())
    page = page.replace("__INTRO__", intro_html)
    page = page.replace("__STATS__", build_stats())
    page = page.replace("__SECTIONS__", sections_html)
    page = page.replace("__RANKING__", ranking_html)
    page = page.replace("__NOTES__", notes_html)
    return page


def main() -> None:
    md_text = MD_PATH.read_text(encoding="utf-8")
    page = build_page(md_text)
    OUT_PATH.write_text(page, encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({len(page):,} bytes)")


if __name__ == "__main__":
    main()
