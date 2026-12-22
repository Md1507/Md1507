#!/usr/bin/env python3
"""Generate Persona 5 Royal styled SVGs for Md1507's GitHub Profile README.

Zero third-party dependencies. Uses GitHub's REST API when available (and
GITHUB_TOKEN when provided in Actions) with graceful fallback to verified
resume data so generated assets never display fabricated numbers.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import pathlib
import re
import urllib.error
import urllib.request

USERNAME = "Md1507"
DISPLAY_NAME = "Nguyen Minh Dung"
ROLE_LINE = "Fullstack developer"
LOCATION_LINE = "Hanoi, Vietnam"
EMAIL = "minhdung15072000@gmail.com"
LINKEDIN_URL = "https://www.linkedin.com/in/md15072005/"
UNIVERSITY = "Hanoi University (SE '26)"

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"

# Persona 5 Royal palette (grounded in Game UI Database #618)
P5_RED = "#E60012"
P5_DARK_RED = "#B8000E"
P5_BLACK = "#000000"
P5_INK = "#111111"
P5_WHITE = "#FFFFFF"
P5_GRAY = "#D6D6D6"
P5_DIM_GRAY = "#525252"
P5_CYAN = "#00E5FF"
P5_GOLD = "#FFD600"

FONT_DISPLAY = "Impact, 'Arial Black', 'Segoe UI Black', sans-serif"
FONT_BODY = "'Segoe UI', 'Helvetica Neue', Arial, sans-serif"


def esc(value: str) -> str:
    return html.escape(str(value), quote=True)


def vietnam_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=7)))


def fetch_github_stats() -> dict:
    """Fetch live public stats from GitHub API; fall back cleanly offline."""
    fallback = {
        "public_repos": None,
        "followers": None,
        "total_stars": None,
        "taxx_stars": None,
        "taxx_updated": None,
        "featured_live": {},
        "source": "offline",
    }
    if os.environ.get("P5_OFFLINE") == "1":
        return fallback

    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-p5-profile-generator",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    def get_json(url: str):
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))

    try:
        user = get_json(f"https://api.github.com/users/{USERNAME}")
        repos = get_json(
            f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner&sort=pushed"
        )
        total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos)
        # Keep only real public non-profile repositories (exclude <username>/<username>)
        project_repos = [
            r
            for r in repos
            if not r.get("private", False)
            and str(r.get("name", "")).lower() != USERNAME.lower()
        ]
        # Prefer taxxManager as Slot No.1 (active), then by most recent push
        project_repos.sort(
            key=lambda r: (
                0 if str(r.get("name", "")).lower() == "taxxmanager" else 1,
                "" if not r.get("pushed_at") else "".join(chr(255 - ord(c)) for c in str(r["pushed_at"])[:10]),
            )
        )
        top_repos = [
            {
                "name": str(r.get("name", "")),
                "language": str(r.get("language") or "CODE").upper(),
                "description": str(r.get("description") or "").strip(),
                "stars": int(r.get("stargazers_count", 0)),
                "pushed_at": str(r.get("pushed_at", ""))[:10],
            }
            for r in project_repos[:4]
        ]

        # Fetch exact pinned collaborator repos so stats stay live in Actions
        featured_specs = [
            "Md1507/taxxManager",
            "leekiri06/minimal_clothes_shop",
            "qxbao/asfpc-go",
        ]
        featured_live: dict[str, dict] = {}
        for full_name in featured_specs:
            try:
                r = get_json(f"https://api.github.com/repos/{full_name}")
                featured_live[full_name.lower()] = {
                    "name": str(r.get("name", full_name.split("/")[-1])),
                    "full_name": full_name,
                    "language": str(r.get("language") or "CODE").upper(),
                    "description": str(r.get("description") or "").strip(),
                    "stars": int(r.get("stargazers_count", 0)),
                    "pushed_at": str(r.get("pushed_at", ""))[:10],
                }
            except (urllib.error.URLError, TimeoutError, ValueError, KeyError):
                pass

        taxx = featured_live.get("md1507/taxxmanager")
        taxx_updated = taxx["pushed_at"] if taxx and taxx.get("pushed_at") else None

        return {
            "public_repos": int(user.get("public_repos", len(repos))),
            "followers": int(user.get("followers", 0)),
            "total_stars": total_stars,
            "taxx_stars": int(taxx["stars"]) if taxx else 0,
            "taxx_updated": taxx_updated,
            "featured_live": featured_live,
            "source": "github-api",
        }
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError):
        return fallback


def star_points(cx: float, cy: float, r_outer: float, r_inner: float, spikes: int = 5, rot_deg: float = -90) -> str:
    import math

    pts = []
    for i in range(spikes * 2):
        angle = math.radians(rot_deg + i * (180.0 / spikes))
        r = r_outer if i % 2 == 0 else r_inner
        x = cx + r * math.cos(angle)
        y = cy + r * math.sin(angle)
        pts.append(f"{x:.1f},{y:.1f}")
    return " ".join(pts)


def ransom_word(
    text: str,
    x: float,
    y: float,
    size: int = 34,
    fill: str = P5_WHITE,
    box_fill: str | None = P5_BLACK,
    rotate_seed: int = 0,
) -> str:
    """Render P5-inspired mismatched tilted lettering inside an angled cutout."""
    rotations = [-5, 4, -3, 6, -4, 3, -6, 5]
    scales = [1.06, 0.94, 1.02, 0.96, 1.08, 0.92]
    cursor = x
    parts: list[str] = []
    for i, ch in enumerate(text):
        if ch == " ":
            cursor += size * 0.42
            continue
        rot = rotations[(i + rotate_seed) % len(rotations)]
        sc = scales[(i + rotate_seed) % len(scales)]
        cw = size * 0.68
        cx = cursor + cw / 2
        char_el = []
        if box_fill:
            pad_x = 3
            pad_y = 4
            char_el.append(
                f'<rect x="{cx - cw/2 - pad_x:.1f}" y="{y - size + pad_y:.1f}" '
                f'width="{cw + pad_x*2:.1f}" height="{size + 6:.1f}" fill="{box_fill}"/>'
            )
        char_el.append(
            f'<text x="{cx:.1f}" y="{y:.1f}" text-anchor="middle" '
            f'font-family="{FONT_DISPLAY}" font-size="{int(size * sc)}" '
            f'font-weight="900" fill="{fill}">{esc(ch)}</text>'
        )
        parts.append(
            f'<g transform="rotate({rot} {cx:.1f} {y - size * 0.35:.1f})">'
            + "".join(char_el)
            + "</g>"
        )
        cursor += cw + (4 if box_fill else 1)
    return "".join(parts)


def build_header_svg(now: dt.datetime, stats: dict) -> str:
    """Image 1 inspiration: Menu: System — crimson ground, right star panel, cutout menu."""
    big_star_1 = star_points(790, 90, 118, 46, 5, -18)
    big_star_2 = star_points(790, 90, 82, 32, 5, -18)
    big_star_3 = star_points(790, 90, 48, 20, 5, -18)
    sub_star = star_points(680, 232, 54, 21, 5, 12)
    accent_star = star_points(118, 62, 18, 7, 5, -12)

    menu_items = [
        ("ABOUT", False),
        ("PRoJeCTS", True),
        ("SKiLLS", False),
        ("ConTaCT", False),
    ]
    menu_svg = []
    base_y = 104
    for idx, (label, active) in enumerate(menu_items):
        y = base_y + idx * 46
        x_shift = -26 - idx * 14
        bg = P5_RED if active else P5_BLACK
        border = P5_WHITE if active else P5_BLACK
        fg = P5_WHITE
        if active:
            menu_svg.append(
                f'<polygon points="{386 + x_shift},{y - 14} {368 + x_shift},{y - 24} {368 + x_shift},{y - 4}" '
                f'fill="{P5_CYAN}" class="pulse"/>'
            )
            menu_svg.append(
                f'<polygon points="{574 + x_shift},{y - 14} {592 + x_shift},{y - 24} {592 + x_shift},{y - 4}" '
                f'fill="{P5_CYAN}" class="pulse"/>'
            )
        menu_svg.append(
            f'<g transform="rotate({-4 + idx * 1.5:.1f} {480 + x_shift} {y - 12})">'
            f'<polygon points="{392 + x_shift},{y - 31} {568 + x_shift},{y - 36} '
            f'{564 + x_shift},{y + 3} {396 + x_shift},{y + 6}" '
            f'fill="{bg}" stroke="{border}" stroke-width="{3 if active else 0}"/>'
            f'<text x="{480 + x_shift}" y="{y - 5}" text-anchor="middle" '
            f'font-family="{FONT_DISPLAY}" font-size="22" letter-spacing="1.5" '
            f'fill="{fg}">{esc(label)}</text>'
            f'</g>'
        )

    repos_tag = (
        f"{stats['public_repos']} PUBLIC REPOS"
        if stats["public_repos"] is not None
        else "HANU · SE '26"
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 310" width="100%" role="img" aria-label="Persona 5 Royal styled header for Nguyen Minh Dung (Md1507)">
  <defs>
    <pattern id="p5dots" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(24)">
      <circle cx="3" cy="3" r="2.2" fill="{P5_DARK_RED}" opacity="0.55"/>
    </pattern>
    <clipPath id="rightPanel">
      <polygon points="620,0 900,0 900,310 560,310"/>
    </clipPath>
  </defs>
  <style>
    .spin {{ transform-origin: 790px 90px; animation: spinSlow 24s linear infinite; }}
    .pulse {{ animation: pulseCyan 1.6s ease-in-out infinite; }}
    @keyframes spinSlow {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
    @keyframes pulseCyan {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.4; }} }}
    @media (prefers-reduced-motion: reduce) {{ .spin, .pulse {{ animation: none; }} }}
  </style>

  <!-- Crimson ground + halftone -->
  <rect width="900" height="310" fill="{P5_RED}"/>
  <rect width="900" height="310" fill="url(#p5dots)"/>

  <!-- Dynamic black diagonal slashes -->
  <polygon points="0,248 590,192 560,310 0,310" fill="{P5_BLACK}"/>
  <polygon points="0,240 595,182 592,194 0,252" fill="{P5_WHITE}"/>
  <polygon points="240,0 325,0 140,310 85,310" fill="{P5_DARK_RED}" opacity="0.45"/>

  <!-- Right starburst comic panel (Menu: System motif) -->
  <g clip-path="url(#rightPanel)">
    <rect x="550" y="0" width="360" height="310" fill="{P5_WHITE}"/>
    <g class="spin">
      <polygon points="{big_star_1}" fill="{P5_BLACK}"/>
      <polygon points="{big_star_2}" fill="{P5_WHITE}"/>
      <polygon points="{big_star_3}" fill="{P5_BLACK}"/>
    </g>
    <polygon points="{sub_star}" fill="{P5_BLACK}" opacity="0.9"/>
    <polygon points="620,175 900,118 900,152 608,210" fill="{P5_BLACK}"/>
    <polygon points="635,248 900,205 900,236 620,278" fill="{P5_RED}"/>
    <!-- Stylized panel badge -->
    <g transform="rotate(-7 748 160)">
      <rect x="652" y="136" width="206" height="44" fill="{P5_BLACK}" stroke="{P5_WHITE}" stroke-width="3"/>
      <text x="755" y="165" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="22" letter-spacing="1" fill="{P5_WHITE}">MENU: PRoFiLe</text>
    </g>
    <g transform="rotate(-4 756 218)">
      <rect x="676" y="198" width="156" height="30" fill="{P5_WHITE}" stroke="{P5_BLACK}" stroke-width="3"/>
      <text x="754" y="219" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="14" letter-spacing="1" fill="{P5_BLACK}">{esc(repos_tag)}</text>
    </g>
  </g>
  <!-- Slash separator -->
  <polygon points="614,0 628,0 568,310 554,310" fill="{P5_BLACK}"/>
  <polygon points="610,0 615,0 555,310 550,310" fill="{P5_WHITE}"/>

  <!-- Left identity block -->
  <polygon points="{accent_star}" fill="{P5_WHITE}"/>
  <g transform="rotate(-3 185 88)">
    <rect x="34" y="42" width="302" height="58" fill="{P5_WHITE}"/>
    <rect x="40" y="48" width="290" height="46" fill="{P5_BLACK}"/>
    <text x="185" y="81" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="28" letter-spacing="1.5" fill="{P5_WHITE}">NGUYEN MINH DUNG</text>
  </g>

  <!-- Ransom-note handle -->
  {ransom_word(USERNAME, 46, 166, size=42, fill=P5_WHITE, box_fill=P5_BLACK, rotate_seed=1)}

  <!-- Role tagline -->
  <g transform="rotate(-2 200 218)">
    <rect x="44" y="194" width="298" height="34" fill="{P5_WHITE}" stroke="{P5_BLACK}" stroke-width="3"/>
    <text x="193" y="217" text-anchor="middle" font-family="{FONT_BODY}" font-size="15" font-weight="800" fill="{P5_BLACK}">{esc(ROLE_LINE)}  |  {esc(LOCATION_LINE)}</text>
  </g>

  <!-- Bottom crisp status strip -->
  <text x="48" y="274" font-family="{FONT_BODY}" font-size="14" font-weight="700" fill="{P5_WHITE}">Software Engineering  •  Hanoi, Vietnam</text>
  <text x="48" y="295" font-family="{FONT_BODY}" font-size="12" font-weight="600" fill="{P5_CYAN}">C# .NET  /  JAVA SPRING BOOT  /  GO  /  AI-ASSISTED QA</text>

  <!-- Center tilted command menu -->
  {"".join(menu_svg)}

  <!-- Subtle outer frame -->
  <rect x="0" y="0" width="900" height="310" fill="none" stroke="{P5_BLACK}" stroke-width="8"/>
</svg>
'''


def build_about_im_svg(now: dt.datetime, stats: dict) -> str:
    """Image 4 inspiration: Phone IM Chat with live date badge."""
    month_day = f"{now.month}/{now.day}"
    weekday = now.strftime("%A").upper()
    time_of_day = "Evening" if now.hour >= 18 else ("Afternoon" if now.hour >= 12 else "Morning")

    updated_label = now.strftime("%Y-%m-%d")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 336" width="100%" role="img" aria-label="About Nguyen Minh Dung styled like Persona 5 Royal IM chat">
  <style>
    .blink {{ animation: blinkDot 1.4s steps(2, start) infinite; }}
    @keyframes blinkDot {{ to {{ visibility: hidden; }} }}
    @media (prefers-reduced-motion: reduce) {{ .blink {{ animation: none; }} }}
  </style>

  <!-- Dark background slash -->
  <rect width="900" height="336" fill="{P5_INK}"/>
  <polygon points="0,0 245,0 135,336 0,336" fill="{P5_BLACK}"/>
  <polygon points="690,0 900,0 900,336 620,336" fill="{P5_BLACK}"/>

  <!-- Top-left calendar badge (2/2 THURSDAY Afternoon motif) -->
  <g transform="rotate(-7 108 66)">
    <text x="28" y="68" font-family="{FONT_DISPLAY}" font-size="48" fill="{P5_WHITE}" stroke="{P5_BLACK}" stroke-width="6" paint-order="stroke">{esc(month_day)}</text>
    <rect x="28" y="76" width="150" height="24" fill="{P5_WHITE}" stroke="{P5_BLACK}" stroke-width="3"/>
    <text x="103" y="93" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="14" letter-spacing="1" fill="{P5_BLACK}">{esc(weekday)}</text>
    <rect x="44" y="102" width="118" height="20" fill="{P5_RED}" stroke="{P5_BLACK}" stroke-width="2"/>
    <text x="103" y="117" text-anchor="middle" font-family="{FONT_BODY}" font-size="12" font-weight="800" fill="{P5_WHITE}">{esc(time_of_day)}</text>
  </g>

  <!-- Tilted Phone IM Frame -->
  <g transform="rotate(-2.0 495 168)">
    <!-- Thick white cutout outer border + black inner border -->
    <polygon points="196,12 802,18 776,322 182,312" fill="{P5_WHITE}"/>
    <polygon points="205,20 792,26 768,314 191,304" fill="{P5_BLACK}"/>
    <polygon points="213,28 784,34 760,306 199,296" fill="{P5_RED}"/>

    <!-- Top IM Header Strip -->
    <rect x="220" y="34" width="66" height="32" fill="{P5_BLACK}" stroke="{P5_WHITE}" stroke-width="2"/>
    <text x="253" y="57" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="22" fill="{P5_WHITE}">IM</text>
    <text x="304" y="56" font-family="{FONT_BODY}" font-size="15" font-weight="800" fill="{P5_WHITE}">About Me  —  Phantom Dev Log</text>
    <text x="748" y="56" text-anchor="end" font-family="{FONT_BODY}" font-size="12" font-weight="700" fill="{P5_BLACK}">SYNC {esc(updated_label)}</text>
    <line x1="216" y1="74" x2="770" y2="78" stroke="{P5_BLACK}" stroke-width="4"/>

    <!-- Question Bubble 1 -->
    <polygon points="232,92 410,88 402,126 238,128" fill="{P5_WHITE}"/>
    <polygon points="236,96 404,92 398,122 242,124" fill="{P5_BLACK}"/>
    <text x="258" y="115" font-family="{FONT_BODY}" font-size="14" font-weight="700" fill="{P5_WHITE}">Who are you?</text>

    <!-- Answer Bubble 1 (White w/ red left edge) -->
    <polygon points="274,136 756,140 744,198 264,194" fill="{P5_BLACK}"/>
    <polygon points="280,140 750,144 739,193 270,189" fill="{P5_WHITE}"/>
    <polygon points="280,140 290,140 280,189 270,189" fill="{P5_RED}"/>
    <text x="304" y="162" font-family="{FONT_BODY}" font-size="14.5" font-weight="800" fill="{P5_BLACK}">I'm Nguyễn Minh Dũng, a fourth-year student</text>
    <text x="304" y="182" font-family="{FONT_BODY}" font-size="14" font-weight="700" fill="{P5_DIM_GRAY}">at Hanoi University.</text>

    <!-- Question Bubble 2 -->
    <polygon points="230,206 426,202 418,238 236,240" fill="{P5_WHITE}"/>
    <polygon points="234,210 420,206 414,234 240,236" fill="{P5_BLACK}"/>
    <text x="254" y="228" font-family="{FONT_BODY}" font-size="14" font-weight="700" fill="{P5_WHITE}">What do you do?</text>

    <!-- Answer Bubble 2 (Red reply bubble, 2 clean lines — generous right margin) -->
    <polygon points="306,242 746,244 736,298 298,296" fill="{P5_BLACK}"/>
    <polygon points="311,246 741,248 732,293 303,292" fill="{P5_RED}"/>
    <text x="328" y="267" font-family="{FONT_BODY}" font-size="14" font-weight="800" fill="{P5_WHITE}">I build, design, and research things —</text>
    <text x="328" y="286" font-family="{FONT_BODY}" font-size="13.5" font-weight="700" fill="{P5_WHITE}">from models and games to whole projects.<tspan class="blink" fill="{P5_CYAN}"> █</tspan></text>
  </g>

  <!-- Right decorative label -->
  <g transform="rotate(6 838 250)">
    <rect x="790" y="232" width="96" height="30" fill="{P5_WHITE}" stroke="{P5_BLACK}" stroke-width="3"/>
    <text x="838" y="253" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="14" fill="{P5_BLACK}">IELTS 7.0</text>
  </g>
</svg>
'''


def build_save_slots_svg(stats: dict) -> str:
    """Image 3 / SaVE screen inspiration: controlled perspective fan.

    Displays the 3 pinned focus projects with live GitHub REST metadata:
    Md1507/taxxManager, leekiri06/minimal_clothes_shop, and qxbao/asfpc-go.
    """
    featured_live = stats.get("featured_live") or {}

    featured = [
        {
            "key": "md1507/taxxmanager",
            "title": "taxxManager",
            "lang": "C# / .NET",
            "sub": "Income tax web app — monthly & annual estimates, strict validation.",
            "badge": "ACTIVE",
        },
        {
            "key": "leekiri06/minimal_clothes_shop",
            "title": "minimal_clothes_shop",
            "lang": "JAVA / SPRING",
            "sub": "Multi-module Admin/Client REST backend, MySQL & Postman QA.",
            "badge": "GROUP",
        },
        {
            "key": "qxbao/asfpc-go",
            "title": "asfpc-go",
            "lang": "GO",
            "sub": "ASFPC, but with Go — customer discovery APIs & cron pipeline.",
            "badge": "GROUP",
        },
    ]

    slot_geom = [
        (0, 82, 82, -4.2),
        (30, 184, 66, -5.0),
        (54, 266, 66, -5.8),
    ]

    slots = []
    for i, item in enumerate(featured):
        x_off, y, h, rot = slot_geom[i]
        live = featured_live.get(item["key"])
        lang = item["lang"] if i == 1 else (live["language"] if live and live.get("language") else item["lang"]).upper()
        sub = item["sub"]
        if len(sub) > 68:
            sub = sub[:65].rstrip() + "..."
        meta_parts = [lang]
        if live and live.get("pushed_at"):
            meta_parts.append(f"PUSHED {live['pushed_at']}")
        if live is not None:
            meta_parts.append(f"★ {live.get('stars', 0)}")
        slots.append(
            {
                "no": f"No.{i + 1}",
                "title": item["title"],
                "meta": "  •  ".join(meta_parts),
                "sub": sub,
                "badge": item["badge"],
                "active": i == 0,
                "x_off": x_off,
                "y": y,
                "h": h,
                "rot": rot,
            }
        )

    view_h = 370

    slot_els = []
    for i, s in enumerate(slots):
        x0 = 66 + s["x_off"]
        x1 = 870 - (0 if s["active"] else 12)
        y = s["y"]
        h = s["h"]
        bg = P5_RED if s["active"] else (P5_WHITE if i % 2 == 1 else "#EFEFEF")
        fg = P5_WHITE if s["active"] else P5_BLACK
        sub_fg = "#FFE2E5" if s["active"] else P5_DIM_GRAY
        badge_bg = P5_BLACK if s["active"] else P5_RED
        badge_fg = P5_GOLD if s["active"] else P5_WHITE

        # Filmstrip sprocket notches on the active red slot (SaVE screen signature)
        notches = ""
        if s["active"]:
            for ny in (y + 10, y + 31, y + 52):
                notches += (
                    f'<rect x="{x0 + 8}" y="{ny}" width="10" height="14" fill="{P5_BLACK}"/>'
                )

        spark = ""
        if s["active"]:
            spark = (
                f'<polygon points="{star_points(x1 - 24, y + 20, 20, 7, 4, 15)}" '
                f'fill="{P5_WHITE}" class="spark"/>'
            )

        title_y = y + (34 if s["active"] else 26)
        sub_y = y + (57 if s["active"] else 46)
        meta_y = y + (57 if s["active"] else 46)
        tab_x = x0 + (26 if s["active"] else 6)
        text_x = tab_x + 88

        slot_els.append(f'''
  <g transform="rotate({s["rot"]:.1f} {(x0 + x1) / 2:.1f} {y + h / 2:.1f})">
    <!-- Thick black outer cutout -->
    <polygon points="{x0 - 6},{y - 5} {x1 + 6},{y - 8} {x1},{y + h + 6} {x0 - 10},{y + h + 4}" fill="{P5_BLACK}"/>
    <!-- Slot surface -->
    <polygon points="{x0},{y} {x1},{y - 3} {x1 - 6},{y + h} {x0 - 2},{y + h - 1}" fill="{bg}"/>
    {notches}
    <!-- Slot number badge -->
    <rect x="{tab_x}" y="{y + (12 if s["active"] else 4)}" width="72" height="{h - (24 if s["active"] else 10)}" fill="{P5_BLACK}"/>
    <text x="{tab_x + 36}" y="{y + h / 2 + 7:.1f}" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="{22 if s["active"] else 19}" fill="{P5_WHITE}">{esc(s["no"])}</text>
    <!-- Main title & concise summary -->
    <text x="{text_x}" y="{title_y}" font-family="{FONT_DISPLAY}" font-size="{27 if s["active"] else 21}" letter-spacing="0.6" fill="{fg}">{esc(s["title"])}</text>
    <text x="{text_x}" y="{sub_y}" font-family="{FONT_BODY}" font-size="12.5" font-weight="700" fill="{sub_fg}">{esc(s["sub"])}</text>
    <!-- Right badge + live metadata -->
    <rect x="{x1 - 148}" y="{y + (12 if s["active"] else 7)}" width="102" height="22" fill="{badge_bg}"/>
    <text x="{x1 - 97}" y="{y + (28 if s["active"] else 23)}" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="12" letter-spacing="1" fill="{badge_fg}">{esc(s["badge"])}</text>
    <text x="{x1 - 46}" y="{meta_y}" text-anchor="end" font-family="{FONT_BODY}" font-size="11" font-weight="800" fill="{fg}">{esc(s["meta"])}</text>
    {spark}
  </g>''')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {view_h}" width="100%" role="img" aria-label="Public GitHub repositories styled as Persona 5 Royal save slots">
  <style>
    .spark {{ transform-origin: 846px 102px; animation: twinkle 2.2s ease-in-out infinite; }}
    @keyframes twinkle {{ 0%, 100% {{ opacity: 1; transform: scale(1); }} 50% {{ opacity: 0.45; transform: scale(0.8); }} }}
    @media (prefers-reduced-motion: reduce) {{ .spark {{ animation: none; }} }}
  </style>

  <rect width="900" height="{view_h}" fill="{P5_BLACK}"/>
  <!-- Background crimson diagonal edge behind the filmstrip -->
  <polygon points="0,0 130,0 240,{view_h} 0,{view_h}" fill="{P5_DARK_RED}" opacity="0.32"/>
  <polygon points="0,{view_h - 68} 280,{view_h - 140} 198,{view_h} 0,{view_h}" fill="{P5_RED}" opacity="0.88"/>
  <polygon points="640,0 900,0 900,92" fill="{P5_DARK_RED}" opacity="0.45"/>

  <!-- Section header (SaVE / LoaD style) -->
  <g transform="rotate(-6 140 38)">
    <rect x="26" y="14" width="234" height="44" fill="{P5_WHITE}"/>
    <rect x="31" y="18" width="224" height="36" fill="{P5_RED}"/>
    <text x="143" y="45" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="26" letter-spacing="1.5" fill="{P5_WHITE}">SaVE: PRoJeCTS</text>
  </g>
  <text x="868" y="34" text-anchor="end" font-family="{FONT_BODY}" font-size="12" font-weight="700" fill="{P5_GRAY}">Live public repos  •  Click to open taxxManager</text>

  {"".join(slot_els)}
</svg>
'''


def build_persona_list_svg(now: dt.datetime, stats: dict) -> str:
    """Image 5 inspiration: Persona List — skewed trapezoid black table + cyan/red highlight."""
    rows = [
        ("MAIN", "C# / .NET", "taxxManager · Web & Validation", True),
        ("BACK", "Java", "minimal_clothes_shop · MySQL", False),
        ("API", "Go", "asfpc-go · Cron & pgvector", False),
        ("QA", "Testing", "Postman · Defect repro & checks", False),
        ("AI", "Workflow", "Codex, ChatGPT & Gemini", False),
        ("TOOL", "Git", "GitHub · Actions · SVG", False),
    ]

    row_els = []
    for i, (arcana, name, detail, active) in enumerate(rows):
        y = 76 + i * 40
        bg = P5_RED if active else "transparent"
        arc_fg = P5_CYAN if not active else P5_WHITE
        edge = (
            f'<rect x="52" y="{y - 23}" width="6" height="32" fill="{P5_CYAN}"/>'
            if active
            else ""
        )
        row_els.append(
            f'<rect x="58" y="{y - 23}" width="466" height="32" fill="{bg}"/>'
            + edge
            + f'<text x="72" y="{y - 1}" font-family="{FONT_DISPLAY}" font-size="15" letter-spacing="1" fill="{arc_fg}">{esc(arcana)}</text>'
            + f'<text x="150" y="{y - 1}" font-family="{FONT_DISPLAY}" font-size="17" fill="{P5_WHITE}">{esc(name)}</text>'
            + f'<text x="260" y="{y - 1}" font-family="{FONT_BODY}" font-size="13" font-weight="700" fill="{P5_WHITE if active else P5_GRAY}">{esc(detail)}</text>'
        )

    repos_val = str(stats["public_repos"]) if stats["public_repos"] is not None else "—"
    stars_val = str(stats["total_stars"]) if stats["total_stars"] is not None else "—"
    followers_val = str(stats["followers"]) if stats["followers"] is not None else "—"
    mode_val = "LIVE API" if stats["source"] == "github-api" else "FALLBACK"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 340" width="100%" role="img" aria-label="Tech stack and live GitHub stats styled as Persona 5 Royal Persona List">
  <!-- Background split slash -->
  <rect width="900" height="340" fill="{P5_INK}"/>
  <polygon points="0,0 320,0 200,340 0,340" fill="{P5_RED}"/>
  <polygon points="280,340 900,82 900,152 440,340" fill="{P5_WHITE}"/>

  <!-- Skewed Persona List table -->
  <g transform="skewX(-4)">
    <polygon points="48,26 558,18 548,314 58,316" fill="{P5_WHITE}"/>
    <polygon points="56,34 550,26 540,306 66,308" fill="{P5_BLACK}"/>
    <text x="72" y="50" font-family="{FONT_DISPLAY}" font-size="12" letter-spacing="1.5" fill="{P5_CYAN}">ROLE</text>
    <text x="150" y="50" font-family="{FONT_DISPLAY}" font-size="12" letter-spacing="1.5" fill="{P5_CYAN}">SKILL</text>
    <text x="260" y="50" font-family="{FONT_DISPLAY}" font-size="12" letter-spacing="1.5" fill="{P5_CYAN}">FOCUS</text>
    <line x1="68" y1="56" x2="534" y2="54" stroke="{P5_WHITE}" stroke-width="2"/>
    {"".join(row_els)}
  </g>

  <!-- Right Live GitHub Stats Panel -->
  <g transform="rotate(2.5 726 172)">
    <rect x="598" y="48" width="256" height="244" fill="{P5_WHITE}"/>
    <rect x="606" y="56" width="240" height="228" fill="{P5_BLACK}"/>
    <rect x="606" y="56" width="240" height="40" fill="{P5_RED}"/>
    <text x="726" y="83" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="20" letter-spacing="1.5" fill="{P5_WHITE}">STATUS: {esc(USERNAME)}</text>

    <text x="626" y="132" font-family="{FONT_DISPLAY}" font-size="15" fill="{P5_CYAN}">REPOS</text>
    <text x="826" y="132" text-anchor="end" font-family="{FONT_DISPLAY}" font-size="28" fill="{P5_WHITE}">{esc(repos_val)}</text>
    <line x1="626" y1="146" x2="826" y2="146" stroke="{P5_DIM_GRAY}" stroke-width="2"/>

    <text x="626" y="182" font-family="{FONT_DISPLAY}" font-size="15" fill="{P5_CYAN}">STARS</text>
    <text x="826" y="182" text-anchor="end" font-family="{FONT_DISPLAY}" font-size="28" fill="{P5_GOLD}">{esc(stars_val)}</text>
    <line x1="626" y1="196" x2="826" y2="196" stroke="{P5_DIM_GRAY}" stroke-width="2"/>

    <text x="626" y="232" font-family="{FONT_DISPLAY}" font-size="15" fill="{P5_CYAN}">FOLLOWERS</text>
    <text x="826" y="232" text-anchor="end" font-family="{FONT_DISPLAY}" font-size="28" fill="{P5_WHITE}">{esc(followers_val)}</text>

    <rect x="624" y="248" width="204" height="24" fill="{P5_WHITE}"/>
    <text x="726" y="265" text-anchor="middle" font-family="{FONT_BODY}" font-size="11.5" font-weight="800" fill="{P5_BLACK}">{esc(mode_val)}  •  {esc(now.strftime("%Y-%m-%d"))}</text>
  </g>
</svg>
'''


def build_footer_svg(stats: dict) -> str:
    """Image 2 inspiration: Thieves Den diagonal star slash + parallelogram links."""
    s1 = star_points(118, 56, 48, 19, 5, -18)
    s2 = star_points(118, 56, 26, 10, 5, -18)
    coin_label = f"{stats['total_stars']}" if stats["total_stars"] is not None else "26"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 112" width="100%" role="img" aria-label="Footer navigation chips in Persona 5 Royal style">
  <rect width="900" height="112" fill="{P5_BLACK}"/>
  <polygon points="0,0 164,0 218,112 0,112" fill="{P5_RED}"/>
  <line x1="164" y1="0" x2="218" y2="112" stroke="{P5_WHITE}" stroke-width="5"/>

  <!-- Left star emblem -->
  <polygon points="{s1}" fill="{P5_BLACK}" stroke="{P5_WHITE}" stroke-width="3"/>
  <polygon points="{s2}" fill="{P5_WHITE}"/>

  <!-- Gold coin accent (P 430 motif) -->
  <circle cx="242" cy="56" r="17" fill="{P5_GOLD}" stroke="{P5_BLACK}" stroke-width="3"/>
  <text x="242" y="61" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="14" fill="{P5_BLACK}">{esc(coin_label)}</text>

  <!-- Angled action chips -->
  <g transform="rotate(-4 378 56)">
    <rect x="286" y="34" width="184" height="44" fill="{P5_RED}" stroke="{P5_WHITE}" stroke-width="3"/>
    <text x="378" y="62" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="16" letter-spacing="0.8" fill="{P5_WHITE}">LINKEDIN</text>
  </g>
  <g transform="rotate(-4 574 56)">
    <rect x="488" y="34" width="172" height="44" fill="{P5_WHITE}" stroke="{P5_BLACK}" stroke-width="3"/>
    <text x="574" y="62" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="17" letter-spacing="0.5" fill="{P5_BLACK}">EMAIL CONTACT</text>
  </g>
  <g transform="rotate(-4 768 56)">
    <rect x="684" y="34" width="168" height="44" fill="{P5_BLACK}" stroke="{P5_WHITE}" stroke-width="3"/>
    <text x="768" y="62" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="17" letter-spacing="0.8" fill="{P5_CYAN}">GITHUB</text>
  </g>
</svg>
'''


def fetch_contributions() -> dict:
    """Fetch public GitHub contribution calendar without requiring a PAT."""
    fallback = {
        "total": None,
        "days": [],
        "current_streak": 0,
        "longest_streak": 0,
        "source": "offline",
    }
    if os.environ.get("P5_OFFLINE") == "1":
        return fallback

    try:
        req = urllib.request.Request(
            f"https://github.com/users/{USERNAME}/contributions",
            headers={"User-Agent": f"{USERNAME}-p5-profile-generator"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            page = resp.read().decode("utf-8")

        raw_days = re.findall(
            r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', page
        )
        if not raw_days:
            return fallback

        # GitHub returns cells row-major (weekday first); sort chronologically.
        days = sorted(
            ((dt.date.fromisoformat(d), int(lvl)) for d, lvl in raw_days),
            key=lambda item: item[0],
        )

        heading = re.findall(r"(\d[\d,]*)\s+contributions?\s+in the last year", page)
        total = int(heading[0].replace(",", "")) if heading else sum(1 for _, lvl in days if lvl > 0)

        # Compute longest and current streaks from real active days (level > 0)
        longest = 0
        run = 0
        for _, lvl in days:
            if lvl > 0:
                run += 1
                if run > longest:
                    longest = run
            else:
                run = 0

        current = 0
        # Allow today (last cell) to be 0 if user hasn't committed yet today
        idx = len(days) - 1
        if idx >= 0 and days[idx][1] == 0:
            idx -= 1
        while idx >= 0 and days[idx][1] > 0:
            current += 1
            idx -= 1

        return {
            "total": total,
            "days": days,
            "current_streak": current,
            "longest_streak": longest,
            "source": "github-html",
        }
    except (urllib.error.URLError, TimeoutError, ValueError):
        return fallback


def build_contributions_svg(now: dt.datetime, contrib: dict) -> str:
    """In-Game Calendar motif: 52-week Persona 5 Royal contribution grid."""
    level_colors = {
        0: "#1F1F1F",
        1: "#5C0008",
        2: "#B8000E",
        3: P5_RED,
        4: P5_WHITE,
    }

    days: list[tuple[dt.date, int]] = contrib.get("days") or []
    total_str = str(contrib["total"]) if contrib.get("total") is not None else "—"
    cur_str = f"{contrib['current_streak']}d" if contrib.get("source") != "offline" else "—"
    max_str = f"{contrib['longest_streak']}d" if contrib.get("source") != "offline" else "—"

    cell = 12
    gap = 3
    step = cell + gap
    grid_x = 42
    grid_y = 92

    cells_svg: list[str] = []
    month_labels: list[str] = []

    if days:
        # Align the first column to Sunday (GitHub calendar weekday: Sun=0..Sat=6)
        def sun_weekday(d: dt.date) -> int:
            return (d.weekday() + 1) % 7

        first_date = days[0][0]
        start_offset = sun_weekday(first_date)
        prev_month = None
        last_label_col = -99

        for day_date, lvl in days:
            delta = (day_date - first_date).days + start_offset
            col = delta // 7
            row = delta % 7
            if col >= 53:
                continue
            x = grid_x + col * step
            y = grid_y + row * step
            fill = level_colors.get(lvl, level_colors[0])
            cells_svg.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{fill}"/>'
            )
            if day_date.day <= 7 and day_date.month != prev_month and col - last_label_col >= 3:
                month_labels.append(
                    f'<text x="{x}" y="{grid_y - 8}" font-family="{FONT_DISPLAY}" '
                    f'font-size="10" letter-spacing="0.5" fill="{P5_GRAY}">{day_date.strftime("%b").upper()}</text>'
                )
                prev_month = day_date.month
                last_label_col = col
    else:
        cells_svg.append(
            f'<text x="450" y="{grid_y + 58}" text-anchor="middle" font-family="{FONT_DISPLAY}" '
            f'font-size="18" fill="{P5_GRAY}">OFFLINE — RUN WORKFLOW TO SYNC LIVE CONTRIBUTIONS</text>'
        )

    day_labels = "".join(
        f'<text x="{grid_x - 8}" y="{grid_y + row * step + 10}" text-anchor="end" '
        f'font-family="{FONT_DISPLAY}" font-size="9" fill="{P5_GRAY}">{lbl}</text>'
        for row, lbl in ((1, "MON"), (3, "WED"), (5, "FRI"))
    )

    legend_x = 690
    legend_y = 216
    legend_rects = "".join(
        f'<rect x="{legend_x + 36 + i * 16}" y="{legend_y - 10}" width="12" height="12" fill="{level_colors[i]}"/>'
        for i in range(5)
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 248" width="100%" role="img" aria-label="Persona 5 Royal styled 52-week GitHub contribution calendar for {esc(USERNAME)}">
  <rect width="900" height="248" fill="{P5_BLACK}"/>
  <polygon points="0,0 210,0 90,248 0,248" fill="{P5_RED}" opacity="0.88"/>
  <polygon points="730,248 900,150 900,248" fill="{P5_DARK_RED}" opacity="0.5"/>

  <!-- Section header (Calendar motif) -->
  <g transform="rotate(-4 162 34)">
    <rect x="22" y="12" width="286" height="40" fill="{P5_WHITE}"/>
    <rect x="27" y="16" width="276" height="32" fill="{P5_BLACK}"/>
    <text x="165" y="40" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="21" letter-spacing="1.2" fill="{P5_WHITE}">CaLeNDaR: CoNTRiBuTioNS</text>
  </g>

  <!-- Right live stat chips -->
  <g transform="rotate(-2 480 34)">
    <rect x="380" y="14" width="154" height="36" fill="{P5_RED}" stroke="{P5_WHITE}" stroke-width="2.5"/>
    <text x="394" y="37" font-family="{FONT_DISPLAY}" font-size="11" fill="{P5_WHITE}">1Y TOTAL</text>
    <text x="522" y="39" text-anchor="end" font-family="{FONT_DISPLAY}" font-size="20" fill="{P5_WHITE}">{esc(total_str)}</text>
  </g>
  <g transform="rotate(-2 644 34)">
    <rect x="546" y="14" width="154" height="36" fill="{P5_BLACK}" stroke="{P5_CYAN}" stroke-width="2.5"/>
    <text x="560" y="37" font-family="{FONT_DISPLAY}" font-size="11" fill="{P5_CYAN}">STREAK</text>
    <text x="688" y="39" text-anchor="end" font-family="{FONT_DISPLAY}" font-size="20" fill="{P5_WHITE}">{esc(cur_str)}</text>
  </g>
  <g transform="rotate(-2 806 34)">
    <rect x="712" y="14" width="158" height="36" fill="{P5_WHITE}" stroke="{P5_BLACK}" stroke-width="2.5"/>
    <text x="726" y="37" font-family="{FONT_DISPLAY}" font-size="11" fill="{P5_BLACK}">LONGEST</text>
    <text x="858" y="39" text-anchor="end" font-family="{FONT_DISPLAY}" font-size="20" fill="{P5_RED}">{esc(max_str)}</text>
  </g>

  <!-- Main skewed calendar card -->
  <g transform="skewX(-1.5)">
    <rect x="18" y="64" width="862" height="164" fill="{P5_WHITE}"/>
    <rect x="24" y="70" width="850" height="152" fill="{P5_INK}"/>
    {"".join(month_labels)}
    {day_labels}
    {"".join(cells_svg)}
    <text x="42" y="{legend_y}" font-family="{FONT_BODY}" font-size="10.5" font-weight="700" fill="{P5_GRAY}">SYNC {esc(now.strftime("%Y-%m-%d"))}  •  {esc(contrib.get("source", "offline").upper())}</text>
    <text x="{legend_x}" y="{legend_y}" font-family="{FONT_DISPLAY}" font-size="10" fill="{P5_GRAY}">LESS</text>
    {legend_rects}
    <text x="{legend_x + 120}" y="{legend_y}" font-family="{FONT_DISPLAY}" font-size="10" fill="{P5_WHITE}">MORE</text>
  </g>
</svg>
'''


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    now = vietnam_now()
    stats = fetch_github_stats()
    contrib = fetch_contributions()

    outputs = {
        "p5-header.svg": build_header_svg(now, stats),
        "p5-about-im.svg": build_about_im_svg(now, stats),
        "p5-save-slots.svg": build_save_slots_svg(stats),
        "p5-persona-list.svg": build_persona_list_svg(now, stats),
        "p5-contributions.svg": build_contributions_svg(now, contrib),
        "p5-footer-menu.svg": build_footer_svg(stats),
    }
    for name, content in outputs.items():
        (ASSETS_DIR / name).write_text(content, encoding="utf-8")

    print(
        f"Generated {len(outputs)} SVGs in {ASSETS_DIR} "
        f"(api={stats['source']}, contrib={contrib['source']}, total={contrib['total']}, date={now.strftime('%Y-%m-%d')})"
    )


if __name__ == "__main__":
    main()
