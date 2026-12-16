#!/usr/bin/env python3
"""Generate the animated SVG assets used in the profile README.

Stdlib only. Set GITHUB_TOKEN to fetch live repository and contribution data.
The current SVGs are preserved if any data source fails.
"""

from __future__ import annotations

import json
import math
import os
import sys
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from xml.sax.saxutils import escape

USER = "MSAdministrator"
OUT = Path(__file__).resolve().parent.parent / "assets"

BG = "#101312"
BG2 = "#1b201d"
PANEL = "#1d231f"
LINE = "#414943"
TEXT = "#f3f5f1"
MUTED = "#b9c0ba"
CYAN = "#83c7db"
GREEN = "#78d69e"
AMBER = "#efcc70"
MAGENTA = "#ff2bd6"

DISPLAY = "'Space Grotesk','Segoe UI','Helvetica Neue',Arial,sans-serif"
MONO = "'IBM Plex Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

PROJECTS = [
    "redcanaryco/atomic-red-team",
    "swimlane/pyattck",
    "swimlane/atomic-operator",
    "swimlane/soc-faker",
    "MSAdministrator/domain-profiler",
    "MSAdministrator/opencti-enrichment",
    "MSAdministrator/ai-router",
]

REDUCED_MOTION = """
@media (prefers-reduced-motion: reduce) {
  * { animation: none !important; }
}"""


def frame(width: int, height: int, body: str, style: str = "", defs: str = "", label: str = "") -> str:
    grid = (
        '<pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">'
        '<path d="M 32 0 L 0 0 0 32" fill="none" stroke="#ffffff" stroke-opacity="0.04"/>'
        "</pattern>"
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label)}">
<title>{escape(label)}</title>
<style>{style}{REDUCED_MOTION}</style>
<defs>{grid}{defs}</defs>
<rect width="{width}" height="{height}" rx="12" fill="{BG}"/>
<rect width="{width}" height="{height}" rx="12" fill="url(#grid)"/>
{body}
<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" fill="none" stroke="{LINE}"/>
</svg>
"""


GLOW = """
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
  <feGaussianBlur stdDeviation="2.5" result="b"/>
  <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>"""


# --------------------------------------------------------------------------- data


def gh(url: str, payload: dict | None = None) -> dict:
    token = os.environ.get("GITHUB_TOKEN")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": USER}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(payload).encode() if payload else None
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


def fetch_repos() -> list[dict]:
    repos = []
    for full in PROJECTS:
        try:
            r = gh(f"https://api.github.com/repos/{full}")
            repos.append(
                {
                    "name": r["name"],
                    "owner": r["owner"]["login"],
                    "stars": r["stargazers_count"],
                    "lang": r.get("language") or "—",
                    "pushed": r["pushed_at"][:10],
                    "archived": r["archived"],
                }
            )
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise RuntimeError(f"Could not fetch repository data for {full}: {exc}") from exc
    return repos


def fetch_contributions() -> tuple[int, list[list[str]]]:
    query = (
        '{user(login:"%s"){contributionsCollection{contributionCalendar'
        "{totalContributions weeks{contributionDays{contributionLevel}}}}}}" % USER
    )
    try:
        response = gh("https://api.github.com/graphql", {"query": query})
        if response.get("errors"):
            raise ValueError(response["errors"][0]["message"])
        cal = response["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        weeks = [[d["contributionLevel"] for d in w["contributionDays"]] for w in cal["weeks"]]
        total = cal["totalContributions"]
        if not weeks or any(not week for week in weeks) or not isinstance(total, int) or total < 0:
            raise ValueError("GitHub returned an invalid contribution calendar")
        return total, weeks
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise RuntimeError(f"Could not fetch GitHub contributions: {exc}") from exc


def fetch_latest_post() -> str:
    try:
        req = urllib.request.Request("https://letsautomate.it/index.xml", headers={"User-Agent": USER})
        with urllib.request.urlopen(req, timeout=20) as resp:
            title = ElementTree.parse(resp).findtext("./channel/item/title", default="").strip()
        if not title:
            raise ValueError("The feed has no latest post title")
        return title
    except (OSError, ElementTree.ParseError, ValueError) as exc:
        raise RuntimeError(f"Could not fetch the latest blog post: {exc}") from exc


# --------------------------------------------------------------------------- banner


def banner() -> str:
    w, h = 1200, 320
    cx, cy, r = 985, 160, 128
    period = 6.0
    blips = [
        (35, 0.55, "phishkit.zip"),
        (120, 0.8, "1ogin-micr0soft.com"),
        (205, 0.45, "oauth_consent"),
        (290, 0.7, "qr_lure.png"),
    ]

    rings = "".join(
        f'<circle cx="{cx}" cy="{cy}" r="{r * f:.1f}" fill="none" stroke="{LINE}" stroke-opacity="{0.9 if f == 1 else 0.55}"/>'
        for f in (0.33, 0.66, 1)
    )
    cross = f'<path d="M {cx - r} {cy} H {cx + r} M {cx} {cy - r} V {cy + r}" stroke="{LINE}" stroke-opacity="0.55"/>'
    ticks = "".join(
        f'<line x1="{cx}" y1="{cy - r}" x2="{cx}" y2="{cy - r + (8 if a % 90 == 0 else 4)}" stroke="{MUTED}" stroke-opacity="0.5" transform="rotate({a} {cx} {cy})"/>'
        for a in range(0, 360, 15)
    )

    a0 = math.radians(-50)
    x0, y0 = cx + r * math.cos(a0), cy + r * math.sin(a0)
    wedge = f'<path d="M {cx} {cy} L {x0:.1f} {y0:.1f} A {r} {r} 0 0 1 {cx + r} {cy} Z" fill="url(#sweep)"/>'
    edge = f'<line x1="{cx}" y1="{cy}" x2="{cx + r}" y2="{cy}" stroke="{MAGENTA}" stroke-width="2" filter="url(#glow)"/>'

    blip_svg = []
    for deg, dist, label in blips:
        t = math.radians(deg)
        bx, by = cx + r * dist * math.cos(t), cy + r * dist * math.sin(t)
        # Negative delay so each blip peaks exactly when the sweep edge crosses its angle.
        delay = -(period - deg / 360 * period)
        anchor = "start" if math.cos(t) >= 0 else "end"
        lx = bx + (12 if anchor == "start" else -12)
        blip_svg.append(
            f'<g class="blip" style="animation-delay:{delay:.2f}s">'
            f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="4" fill="{MAGENTA}" filter="url(#glow)"/>'
            f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="9" fill="none" stroke="{MAGENTA}" stroke-opacity="0.5"/>'
            f'<text x="{lx:.1f}" y="{by + 4:.1f}" text-anchor="{anchor}" class="mono" font-size="11" fill="{TEXT}">{escape(label)}</text>'
            "</g>"
        )

    style = f"""
.mono {{ font-family: {MONO}; }}
.display {{ font-family: {DISPLAY}; }}
.sweep {{ transform-origin: {cx}px {cy}px; animation: spin {period}s linear infinite; }}
.blip {{ animation: blip {period}s linear infinite; opacity: .9; }}
.caret {{ animation: blink 1.1s steps(1) infinite; }}
@keyframes spin {{ to {{ transform: rotate(360deg); }} }}
@keyframes blip {{ 0% {{ opacity: 1; }} 55% {{ opacity: .12; }} 100% {{ opacity: .12; }} }}
@keyframes blink {{ 50% {{ opacity: 0; }} }}"""

    defs = f"""
<linearGradient id="sweep" x1="0" y1="1" x2="1" y2="0.2">
  <stop offset="0" stop-color="{MAGENTA}" stop-opacity="0"/>
  <stop offset="1" stop-color="{MAGENTA}" stop-opacity="0.35"/>
</linearGradient>
<radialGradient id="scope" cx="0.5" cy="0.5" r="0.5">
  <stop offset="0" stop-color="{MAGENTA}" stop-opacity="0.08"/>
  <stop offset="1" stop-color="{BG}" stop-opacity="0"/>
</radialGradient>{GLOW}"""

    body = f"""
<circle cx="{cx}" cy="{cy}" r="{r + 40}" fill="url(#scope)"/>
{rings}{cross}{ticks}
<g class="sweep">{wedge}{edge}</g>
{''.join(blip_svg)}
<circle cx="{cx}" cy="{cy}" r="3" fill="{MAGENTA}"/>
<text x="{cx}" y="{cy + r + 22}" text-anchor="middle" class="mono" font-size="11" fill="{MUTED}" letter-spacing="2">SIGNAL / NOISE</text>

<text x="64" y="92" class="mono" font-size="14" fill="{MAGENTA}" letter-spacing="2">// SECURITY RESEARCH · SOFTWARE ENGINEERING · APPLIED AI</text>
<text x="62" y="168" class="display" font-size="72" font-weight="700" fill="{TEXT}">Josh Rickard</text>
<text x="64" y="212" class="display" font-size="22" fill="{MUTED}">Detection engineering · distributed systems · automation</text>
<g class="mono" font-size="13">
  <circle cx="70" cy="257" r="4" fill="{GREEN}"/>
  <text x="84" y="262" fill="{MUTED}">signal acquired · <tspan fill="{CYAN}">letsautomate.it</tspan></text>
  <rect class="caret" x="350" y="250" width="8" height="15" fill="{MAGENTA}"/>
</g>"""
    return frame(w, h, body, style, defs, "Josh Rickard — security research, software engineering, and applied AI. Animated phishing radar.")


# --------------------------------------------------------------------------- terminal


def terminal() -> str:
    w = 860
    cw, fs, lh = 9.0, 15, 28
    x0, y0 = 32, 88
    total = 16.0
    script = [
        ("cmd", "observe --source email --tenants all"),
        ("out", "▸ ingesting  billions of events / day"),
        ("cmd", "detect --kit phishkit --lure qr,oauth --lookalikes"),
        ("out", "▸ 3 detections fired   ✓ evidence attached"),
        ("cmd", "review --human-in-the-loop"),
        ("out", "▸ approved by analyst  → shipped to prod"),
    ]
    h = y0 + lh * (len(script) + 1) + 6

    t = 0.6
    lines, covers, keyframes = [], [], []
    for i, (kind, text) in enumerate(script):
        y = y0 + i * lh
        n = len(text)
        tx = x0 + 2 * cw
        color = TEXT if kind == "cmd" else (GREEN if "✓" in text or "approved" in text else CYAN)
        if kind == "cmd":
            start, end, steps = t, t + n * 0.045, n
            t = end + 0.5
        else:
            start, end, steps = t + 0.35, t + 0.36, 1
            t = end + 0.6
        s, e = start / total * 100, end / total * 100
        width = n * cw
        if kind == "cmd":
            lines.append(f'<text x="{x0}" y="{y}" fill="{MAGENTA}">$</text>')
        lines.append(
            f'<text x="{tx}" y="{y}" fill="{color}" textLength="{n * cw:.1f}" lengthAdjust="spacingAndGlyphs">{escape(text)}</text>'
        )
        # A panel-coloured cover slides right in character-sized steps to "type" the text.
        cover_x = x0 - 2 if kind == "cmd" else tx - 1
        width += tx - cover_x if kind == "cmd" else 0
        steps += 2 if kind == "cmd" else 0
        covers.append(f'<rect class="c{i}" x="{cover_x}" y="{y - fs}" width="{width + 4:.1f}" height="{lh - 4}" fill="{PANEL}"/>')
        keyframes.append(
            f".c{i} {{ animation: k{i} {total}s infinite; }}\n"
            f"@keyframes k{i} {{ 0%,{s:.2f}% {{ transform: translateX(0); animation-timing-function: steps({steps},end); }}"
            f" {e:.2f}%,96% {{ transform: translateX({width + 4:.1f}px); animation-timing-function: steps(1,end); }}"
            f" 100% {{ transform: translateX(0); }} }}"
        )

    fy = y0 + len(script) * lh
    end_pct = t / total * 100
    style = f"""
text {{ font-family: {MONO}; font-size: {fs}px; white-space: pre; }}
.caret {{ animation: blink 1s steps(1) infinite; }}
.final {{ animation: fin {total}s infinite; }}
@keyframes blink {{ 50% {{ opacity: 0; }} }}
@keyframes fin {{ 0%,{end_pct:.2f}% {{ opacity: 0; animation-timing-function: steps(1,end); }} {end_pct + 0.01:.2f}%,96% {{ opacity: 1; animation-timing-function: steps(1,end); }} 100% {{ opacity: 0; }} }}
{chr(10).join(keyframes)}"""
    reduced = '@media (prefers-reduced-motion: reduce) { rect[class^="c"] { display: none; } .final { opacity: 1; } }'

    defs = f'<clipPath id="body"><rect x="14" y="54" width="{w - 28}" height="{h - 68}" rx="6"/></clipPath>'
    body = f"""
<rect x="14" y="14" width="{w - 28}" height="{h - 28}" rx="8" fill="{PANEL}" stroke="{LINE}"/>
<path d="M 14 54 H {w - 14}" stroke="{LINE}"/>
<circle cx="38" cy="34" r="6" fill="{MAGENTA}"/><circle cx="58" cy="34" r="6" fill="{AMBER}"/><circle cx="78" cy="34" r="6" fill="{GREEN}"/>
<text x="{w / 2}" y="39" text-anchor="middle" fill="{MUTED}" style="font-size:13px">josh@letsautomate — ~/detections</text>
<g clip-path="url(#body)">
{''.join(lines)}
{''.join(covers)}
<g class="final"><text x="{x0}" y="{fy}" fill="{MAGENTA}">$</text><rect class="caret" x="{x0 + 2 * cw}" y="{fy - fs + 2}" width="{cw}" height="{fs + 2}" fill="{TEXT}"/></g>
</g>"""
    return frame(
        w, h, body, style + reduced, defs,
        "Terminal animation: observe email, detect phishing kits, human-in-the-loop review, ship to prod.",
    )


# --------------------------------------------------------------------------- contribution scan


def contrib_scan(total: int, weeks: list[list[str]]) -> str:
    cell, gap = 13, 3
    pad_x, pad_y = 32, 64
    cols = len(weeks)
    grid_w = cols * (cell + gap) - gap
    grid_h = 7 * (cell + gap) - gap
    w = pad_x * 2 + grid_w
    h = pad_y + grid_h + 50
    period = 7.0
    sweep_frac = 0.8
    levels = {
        "NONE": BG2,
        "FIRST_QUARTILE": "#24402f",
        "SECOND_QUARTILE": "#376e4d",
        "THIRD_QUARTILE": "#55a173",
        "FOURTH_QUARTILE": GREEN,
    }
    short = {k: k.split("_")[0][:3].lower() for k in levels}

    cells = []
    for c, week in enumerate(weeks):
        delay = -(period - (c / cols) * period * sweep_frac)
        for r_, lvl in enumerate(week):
            x = pad_x + c * (cell + gap)
            y = pad_y + r_ * (cell + gap)
            attrs = f' class="hit {short[lvl]}" style="animation-delay:{delay:.2f}s"' if lvl != "NONE" else ""
            cells.append(f'<rect{attrs} x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2.5" fill="{levels[lvl]}"/>')

    kf = "\n".join(
        f".{short[k]} {{ animation-name: hit-{short[k]}; }}\n"
        f"@keyframes hit-{short[k]} {{ 0% {{ fill: {MAGENTA}; }} 18%,100% {{ fill: {v}; }} }}"
        for k, v in levels.items()
        if k != "NONE"
    )
    beam_w = 60
    travel = grid_w / sweep_frac
    style = f"""
text {{ font-family: {MONO}; }}
.hit {{ animation-duration: {period}s; animation-iteration-count: infinite; animation-timing-function: linear; }}
.scan {{ animation: scan {period}s linear infinite; }}
@keyframes scan {{ from {{ transform: translateX(0); }} to {{ transform: translateX({travel:.1f}px); }} }}
{kf}"""
    defs = f"""
<linearGradient id="beam" x1="0" x2="1">
  <stop offset="0" stop-color="{MAGENTA}" stop-opacity="0"/>
  <stop offset="0.85" stop-color="{MAGENTA}" stop-opacity="0.18"/>
  <stop offset="1" stop-color="{MAGENTA}" stop-opacity="0.9"/>
</linearGradient>
<clipPath id="gridclip"><rect x="{pad_x - 4}" y="{pad_y - 6}" width="{grid_w + 8}" height="{grid_h + 12}"/></clipPath>"""
    lx = w - pad_x - 5 * 17 + 4
    legend = "".join(
        f'<rect x="{lx + i * 17}" y="{h - 32}" width="{cell}" height="{cell}" rx="2.5" fill="{v}"/>'
        for i, v in enumerate(levels.values())
    )
    body = f"""
<text x="{pad_x}" y="38" font-size="13" fill="{MAGENTA}" letter-spacing="2">// CONTRIBUTION TELEMETRY</text>
<text x="{w - pad_x}" y="38" text-anchor="end" font-size="13" fill="{MUTED}"><tspan fill="{TEXT}" font-weight="700">{total}</tspan> events · last 12 months</text>
{''.join(cells)}
<g clip-path="url(#gridclip)"><rect class="scan" x="{pad_x - beam_w}" y="{pad_y - 6}" width="{beam_w}" height="{grid_h + 12}" fill="url(#beam)"/></g>
<text x="{pad_x}" y="{h - 21}" font-size="12" fill="{MUTED}">▸ scanning for signal…</text>
<text x="{lx - 8}" y="{h - 21}" text-anchor="end" font-size="11" fill="{MUTED}">quiet</text>
{legend}"""
    return frame(w, h, body, style, defs, f"{total} GitHub contributions in the last year, scanned by an animated beam.")


# --------------------------------------------------------------------------- evidence table


def evidence(repos: list[dict]) -> str:
    today = date.today()
    w = 860
    row_h, top = 44, 116
    h = top + row_h * len(repos) + 40
    lang_color = {"Python": CYAN, "Go": GREEN, "C": AMBER, "PowerShell": CYAN}

    def state(r: dict) -> tuple[str, str]:
        if r["archived"]:
            return "archived", MUTED
        age = (today - date.fromisoformat(r["pushed"])).days
        return ("verified", GREEN) if age <= 180 else ("stale", AMBER)

    rows = []
    for i, r in enumerate(repos):
        y = top + i * row_h
        label, color = state(r)
        pill_w = len(label) * 8 + 30
        px = w - 32 - pill_w
        rows.append(
            f'<g transform="translate(0 {y})">'
            f'<path d="M 32 -28 H {w - 32}" stroke="{LINE}" stroke-opacity="0.6"/>'
            f'<text x="32" y="0" class="d" font-size="17" fill="{TEXT}" font-weight="600">{escape(r["name"])}</text>'
            f'<text x="300" y="0" font-size="13" fill="{MUTED}">{escape(r["owner"])}</text>'
            f'<circle cx="474" cy="-5" r="5" fill="{lang_color.get(r["lang"], MUTED)}"/>'
            f'<text x="486" y="0" font-size="13" fill="{MUTED}">{escape(r["lang"])}</text>'
            f'<text x="640" y="0" font-size="13" fill="{TEXT}" text-anchor="end">★ {r["stars"]:,}</text>'
            f'<rect x="{px}" y="-18" width="{pill_w}" height="24" rx="12" fill="{color}" fill-opacity="0.12" stroke="{color}" stroke-opacity="0.6"/>'
            f'<circle{" class=" + chr(34) + "pulse" + chr(34) if label == "verified" else ""} cx="{px + 14}" cy="-6" r="4" fill="{color}"/>'
            f'<text x="{px + 24}" y="-1" font-size="12" fill="{color}">{label}</text>'
            "</g>"
        )
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    style = f"""
text {{ font-family: {MONO}; }}
.d {{ font-family: {DISPLAY}; }}
.pulse {{ animation: pulse 2.4s ease-in-out infinite; }}
@keyframes pulse {{ 0%,100% {{ opacity: 1; }} 50% {{ opacity: .25; }} }}"""
    body = f"""
<text x="32" y="42" font-size="13" fill="{MAGENTA}" letter-spacing="2">// OPEN SOURCE · EVIDENCE</text>
<text x="32" y="72" class="d" font-size="22" font-weight="700" fill="{TEXT}">Status derived from activity, not declared.</text>
<circle class="pulse" cx="{w - 156}" cy="38" r="4" fill="{GREEN}"/>
<text x="{w - 32}" y="42" text-anchor="end" font-size="12" fill="{MUTED}">GitHub snapshot</text>
{''.join(rows)}
<path d="M 32 {h - 44} H {w - 32}" stroke="{LINE}" stroke-opacity="0.6"/>
<text x="32" y="{h - 20}" font-size="11" fill="{MUTED}">verified = activity ≤180d · stale = older · source: GitHub API · refreshed {stamp}</text>"""
    return frame(w, h, body, style, "", "Open-source projects with evidence-derived status: verified, stale, or archived.")


# --------------------------------------------------------------------------- neofetch


def neofetch(repos: list[dict], total: int, latest: str) -> str:
    art = [
        r"\\                        ,---.",
        r" \\   \   \   \   \   \   /     " "\\",
        r"  >===+===+===+===+===+==(   @   >",
        r" //   /   /   /   /   /   \     /",
        r"//                        `---'",
    ]
    stars = sum(r["stars"] for r in repos)
    latest = latest if len(latest) <= 42 else latest[:41] + "…"
    info = [
        ("josh", "@letsautomate.it"),
        None,
        ("work", "Security research · software engineering"),
        ("focus", "detection · applied AI · automation"),
        ("langs", "Go, Python, PowerShell"),
        ("maintainer", "Atomic Red Team"),
        ("oss stars", f"{stars:,}"),
        ("contribs/1y", str(total)),
        ("uptime", "14+ years in security"),
        ("latest", latest),
    ]
    w, h = 860, 320
    fs, lh = 14, 22
    art_svg = "".join(
        f'<text x="36" y="{122 + i * lh}" fill="{MAGENTA}" filter="url(#glow)">{escape(line)}</text>'
        for i, line in enumerate(art)
    )
    ix, iy = 372, 50
    info_svg = []
    for i, item in enumerate(info):
        y = iy + i * lh
        if item is None:
            info_svg.append(f'<text x="{ix}" y="{y}" fill="{LINE}">{"─" * 26}</text>')
        elif i == 0:
            info_svg.append(
                f'<text x="{ix}" y="{y}"><tspan fill="{MAGENTA}" font-weight="700">{item[0]}</tspan><tspan fill="{TEXT}">{escape(item[1])}</tspan></text>'
            )
        else:
            info_svg.append(
                f'<text x="{ix}" y="{y}"><tspan fill="{CYAN}">{item[0]}</tspan><tspan fill="{MUTED}">: </tspan><tspan fill="{TEXT}">{escape(item[1])}</tspan></text>'
            )
    sw_y = iy + len(info) * lh - 4
    swatches = "".join(
        f'<rect x="{ix + i * 30}" y="{sw_y}" width="26" height="14" rx="2" fill="{c}"/>'
        for i, c in enumerate([BG2, LINE, MUTED, TEXT, CYAN, GREEN, AMBER, MAGENTA])
    )
    style = f"""
text {{ font-family: {MONO}; font-size: {fs}px; white-space: pre; }}
.flicker {{ animation: flicker 5s infinite; }}
@keyframes flicker {{ 0%,92%,96%,100% {{ opacity: 1; }} 94% {{ opacity: .35; }} 95% {{ opacity: .9; }} }}
.xray {{ animation: xray 4s ease-in-out infinite alternate; }}
@keyframes xray {{ to {{ transform: translateY({len(art) * lh + 12}px); }} }}"""
    art_top, art_h = 122 - 18, len(art) * lh + 10
    xray = (
        f'<clipPath id="art"><rect x="28" y="{art_top}" width="320" height="{art_h}"/></clipPath>'
        f'<g clip-path="url(#art)"><rect class="xray" x="28" y="{art_top - 6}" width="320" height="3" fill="{CYAN}" fill-opacity="0.7" filter="url(#glow)"/></g>'
    )
    body = f"""<g class="flicker">{art_svg}</g>{xray}{''.join(info_svg)}{swatches}"""
    return frame(w, h, body, style, GLOW, "Neofetch-style profile card for Josh Rickard.")


# --------------------------------------------------------------------------- main


def main() -> int:
    try:
        total, weeks = fetch_contributions()
        repos = fetch_repos()
        latest = fetch_latest_post()
    except RuntimeError as exc:
        print(f"error: {exc}. Existing SVGs were preserved.", file=sys.stderr)
        return 1

    outputs = {
        "banner.svg": banner(),
        "terminal.svg": terminal(),
        "contrib-scan.svg": contrib_scan(total, weeks),
        "evidence.svg": evidence(repos),
        "neofetch.svg": neofetch(repos, total, latest),
    }
    OUT.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=OUT) as temp:
        staging = Path(temp)
        for name, svg in outputs.items():
            (staging / name).write_text(svg, encoding="utf-8")
        for name in outputs:
            (staging / name).replace(OUT / name)
            print(f"wrote assets/{name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
