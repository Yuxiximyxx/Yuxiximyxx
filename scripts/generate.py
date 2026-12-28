#!/usr/bin/env python3
"""Generate monochrome animation genga x cobalt-flame GitHub Profile SVGs & README.md.

Uses only the Python standard library — zero external dependencies.
Usage:
    python3 scripts/generate.py
    python3 scripts/generate.py --fetch-github
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import pathlib
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "profile.config.json"
ASSETS_DIR = ROOT / "assets"
README_PATH = ROOT / "README.md"

FONT_MONO = "'JetBrains Mono', 'SFMono-Regular', 'Menlo', 'Monaco', 'Consolas', monospace"
FONT_SANS = "'Inter', -apple-system, BlinkMacSystemFont, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif"


def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def truncate(text: str, max_len: int) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"


def palette(mode: str, theme: dict) -> dict[str, str]:
    accent = theme.get("accent", "#3B82F6")
    accent_deep = theme.get("accent_deep", "#2563EB")
    accent_glow = theme.get("accent_glow", "#93C5FD")
    if mode == "dark":
        return {
            "bg": "#0B0E14",
            "paper": "#0F131C",
            "card": "#131824",
            "ink": "#F4F7FB",
            "muted": "#8B95A8",
            "faint": "#232B3A",
            "line": "#F4F7FB",
            "dot": "#273144",
            "guide": "#3B82F6",
            "accent": accent,
            "accent_deep": accent_deep,
            "accent_glow": accent_glow,
            "accent_text": "#FFFFFF",
            "peg_fill": "#0B0E14",
            "bar_text": "#0B0E14",
        }
    return {
        "bg": "#FFFFFF",
        "paper": "#F8FAFC",
        "card": "#FFFFFF",
        "ink": "#0B0D12",
        "muted": "#525B6C",
        "faint": "#E2E8F0",
        "line": "#0B0D12",
        "dot": "#CBD5E1",
        "guide": "#3B82F6",
        "accent": accent_deep,
        "accent_deep": accent_deep,
        "accent_glow": accent_glow,
        "accent_text": "#FFFFFF",
        "peg_fill": "#E2E8F0",
        "bar_text": "#FFFFFF",
    }


def genga_peg_holes(p: dict[str, str]) -> str:
    """Classic Japanese animation genga 3-hole tap bar at the top edge."""
    return f'''
  <!-- Genga top tap-bar registration holes -->
  <rect x="0" y="0" width="900" height="30" fill="{p['paper']}" />
  <line x1="0" y1="30" x2="900" y2="30" stroke="{p['line']}" stroke-width="1.5" />
  <rect x="296" y="10" width="44" height="10" rx="5" fill="{p['peg_fill']}" stroke="{p['line']}" stroke-width="1.3" />
  <circle cx="450" cy="15" r="5.5" fill="{p['peg_fill']}" stroke="{p['line']}" stroke-width="1.3" />
  <rect x="560" y="10" width="44" height="10" rx="5" fill="{p['peg_fill']}" stroke="{p['line']}" stroke-width="1.3" />
  <line x1="450" y1="4" x2="450" y2="26" stroke="{p['guide']}" stroke-width="0.8" opacity="0.55" />
  <line x1="436" y1="15" x2="464" y2="15" stroke="{p['guide']}" stroke-width="0.8" opacity="0.55" />'''


def build_header_svg(cfg: dict, mode: str, today: str) -> str:
    p = palette(mode, cfg["theme"])
    display = esc(cfg["display_name"])
    tagline_en = esc(cfg["tagline_en"])
    tagline_zh = esc(cfg["tagline_zh"])
    sheet_no = esc(cfg.get("sheet_no", "CUT 001"))
    scene_no = esc(cfg.get("scene_no", "SCENE 01"))
    handle = esc(cfg["handle"])
    ono = esc(cfg["onomatopoeia"])

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="274" viewBox="0 0 900 274" role="img" aria-label="{display} — {tagline_en}">
  <defs>
    <pattern id="genga-grid-{mode}" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="{p['guide']}" stroke-width="0.5" opacity="0.14" />
    </pattern>
    <pattern id="sketch-hatch-{mode}" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(-35)">
      <line x1="0" y1="0" x2="0" y2="8" stroke="{p['dot']}" stroke-width="1.5" />
    </pattern>
    <filter id="cobalt-glow-{mode}" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="5" result="blur" />
      <feMerge>
        <feMergeNode in="blur" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
    <linearGradient id="flame-grad-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{p['accent_glow']}" />
      <stop offset="55%" stop-color="{p['accent']}" />
      <stop offset="100%" stop-color="{p['accent']}" stop-opacity="0" />
    </linearGradient>
  </defs>

  <!-- Genga Sheet Base -->
  <rect width="900" height="274" fill="{p['card']}" stroke="{p['line']}" stroke-width="2" />
  <rect x="0" y="30" width="900" height="244" fill="url(#genga-grid-{mode})" />
  {genga_peg_holes(p)}

  <!-- Top tap-bar labels -->
  <text x="20" y="19" fill="{p['muted']}" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" letter-spacing="1.6">GENGA LAYOUT // {scene_no} · {sheet_no}</text>
  <text x="880" y="19" text-anchor="end" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" letter-spacing="1.4">KEYFRAME A · {esc(today)}</text>

  <!-- Inner composition frame (action safe + title safe lines) -->
  <rect x="20" y="44" width="860" height="212" fill="{p['card']}" fill-opacity="0.92" stroke="{p['line']}" stroke-width="2.2" />
  <rect x="26" y="50" width="848" height="200" fill="none" stroke="{p['guide']}" stroke-width="0.9" stroke-dasharray="6 4" opacity="0.45" />

  <!-- Right speed-line / keyframe visual panel -->
  <rect x="614" y="44" width="266" height="212" fill="{p['paper']}" />
  <rect x="614" y="44" width="266" height="212" fill="url(#sketch-hatch-{mode})" opacity="0.45" />
  <line x1="614" y1="44" x2="614" y2="256" stroke="{p['line']}" stroke-width="2.2" />

  <!-- Left vertical cobalt ink bar -->
  <rect x="20" y="44" width="8" height="212" fill="{p['accent']}" />

  <!-- Top metadata bar inside frame -->
  <line x1="28" y1="70" x2="614" y2="70" stroke="{p['line']}" stroke-width="1.2" />
  <text x="44" y="61" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" letter-spacing="1.8">KEY ANIMATION // PROFILE SHEET</text>
  <text x="598" y="61" text-anchor="end" fill="{p['muted']}" font-family="{FONT_MONO}" font-size="10" letter-spacing="1.4">{handle}</text>

  <!-- Main typography -->
  <text x="44" y="138" fill="{p['ink']}" font-family="{FONT_SANS}" font-size="54" font-weight="900" letter-spacing="6">{display}</text>
  <!-- Cobalt flame streak underline -->
  <rect x="44" y="152" width="124" height="4.5" fill="url(#flame-grad-{mode})" />
  <text x="174" y="158" fill="{p['muted']}" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" letter-spacing="1.8">{tagline_en}</text>
  <text x="44" y="194" fill="{p['ink']}" font-family="{FONT_SANS}" font-size="15.5" font-weight="500">{tagline_zh}</text>

  <!-- Sharp tag chips -->
  <rect x="44" y="212" width="92" height="22" fill="{p['ink']}" />
  <text x="90" y="227" text-anchor="middle" fill="{p['accent_glow']}" font-family="{FONT_MONO}" font-size="10" font-weight="800" letter-spacing="1.2">ANDROID</text>
  <rect x="146" y="212" width="108" height="22" fill="none" stroke="{p['line']}" stroke-width="1.5" />
  <text x="200" y="227" text-anchor="middle" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="10" font-weight="700" letter-spacing="1.2">MIUIX · KMP</text>
  <rect x="264" y="212" width="96" height="22" fill="none" stroke="{p['accent']}" stroke-width="1.5" />
  <text x="312" y="227" text-anchor="middle" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="10" font-weight="700" letter-spacing="1.2">LSPOSED</text>

  <!-- Right Panel: Sharp Ink Speedlines + Cobalt Flame Crest (echoing avatar eye & forehead mark) -->
  <g transform="translate(748,150)">
    <!-- Sketch construction circle & diagonals -->
    <circle r="74" fill="{p['card']}" stroke="{p['line']}" stroke-width="1.8" />
    <circle r="60" fill="none" stroke="{p['guide']}" stroke-width="1" stroke-dasharray="4 4" opacity="0.6" />
    <line x1="-96" y1="0" x2="96" y2="0" stroke="{p['line']}" stroke-width="1" opacity="0.35" />
    <line x1="0" y1="-88" x2="0" y2="88" stroke="{p['line']}" stroke-width="1" opacity="0.35" />
    <line x1="-68" y1="-42" x2="68" y2="42" stroke="{p['line']}" stroke-width="1.4" />
    <line x1="-62" y1="48" x2="62" y2="-48" stroke="{p['line']}" stroke-width="1" opacity="0.5" />

    <!-- Sharp black ink diamond + inner flame crest -->
    <polygon points="0,-54 14,-14 54,0 14,14 0,54 -14,14 -54,0 -14,-14" fill="{p['ink']}" />
    <!-- Glowing cobalt flame trail -->
    <path d="M-46,0 Q-16,-14 0,-28 Q10,-6 44,0 Q10,6 0,28 Q-16,14 -46,0 Z" fill="{p['accent']}" filter="url(#cobalt-glow-{mode})" opacity="0.88" />
    <path d="M0,-24 C8,-12 12,-4 0,18 C-12,-4 -8,-12 0,-24 Z" fill="{p['accent_glow']}" />
    <circle cx="0" cy="0" r="4.5" fill="#FFFFFF" />
  </g>

  <!-- Sharp manga onomatopoeia stamp -->
  <g transform="translate(626,56) rotate(-6)">
    <rect x="0" y="0" width="84" height="26" fill="{p['accent']}" stroke="{p['line']}" stroke-width="1.8" />
    <text x="42" y="18" text-anchor="middle" fill="{p['accent_text']}" font-family="{FONT_SANS}" font-size="13.5" font-weight="900" letter-spacing="1">{ono}</text>
  </g>

  <!-- Corner registration crop marks -->
  <path d="M852 242 H868 V226" fill="none" stroke="{p['line']}" stroke-width="2" />
  <circle cx="862" cy="58" r="3.5" fill="{p['accent']}" />
</svg>
'''


def build_about_svg(cfg: dict, mode: str) -> str:
    p = palette(mode, cfg["theme"])
    a = cfg["about"]
    stamp = cfg.get("stamp", {"line1": "ANDROID", "line2": "BUILDER", "badge": "KEYFRAME ★"})
    rows = [
        ("ROLE", a["role"]),
        ("TIME", a["location"]),
        ("NOW", a["building"]),
        ("STACK", a["focus"]),
        ("FLOW", a.get("workflow", "")),
    ]

    row_svg = []
    for idx, (label, val) in enumerate(rows):
        y = 74 + idx * 30
        if idx > 0:
            row_svg.append(
                f'<line x1="38" y1="{y - 18}" x2="594" y2="{y - 18}" stroke="{p["faint"]}" stroke-width="1" stroke-dasharray="3 3" />'
            )
        row_svg.append(
            f'<text x="38" y="{y}" fill="{p["accent"]}" font-family="{FONT_MONO}" font-size="11" font-weight="800" letter-spacing="1.5">{esc(label)}</text>'
        )
        row_svg.append(
            f'<text x="112" y="{y}" fill="{p["ink"]}" font-family="{FONT_SANS}" font-size="13.5" font-weight="500">{esc(truncate(val, 46))}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="220" viewBox="0 0 900 220" role="img" aria-label="Character Spec Sheet">
  <defs>
    <pattern id="about-grid-{mode}" width="16" height="16" patternUnits="userSpaceOnUse">
      <path d="M 16 0 L 0 0 0 16" fill="none" stroke="{p['guide']}" stroke-width="0.5" opacity="0.16" />
    </pattern>
  </defs>

  <!-- Panel 1: Character Spec -->
  <rect x="10" y="10" width="608" height="200" fill="{p['card']}" stroke="{p['line']}" stroke-width="2" />
  <rect x="10" y="10" width="608" height="32" fill="{p['ink']}" />
  <rect x="10" y="10" width="10" height="32" fill="{p['accent']}" />
  <text x="32" y="31" fill="{p['bar_text']}" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" letter-spacing="2">SHEET 01 // CHARACTER SPEC · 角色设定</text>
  <text x="602" y="31" text-anchor="end" fill="{p['accent_glow']}" font-family="{FONT_MONO}" font-size="10.5" font-weight="700">REF. 001</text>
  {"".join(row_svg)}

  <!-- Panel 2: Keyframe Stamp -->
  <rect x="634" y="10" width="256" height="200" fill="{p['paper']}" stroke="{p['line']}" stroke-width="2" />
  <rect x="634" y="10" width="256" height="200" fill="url(#about-grid-{mode})" />
  <rect x="656" y="30" width="212" height="160" fill="{p['card']}" stroke="{p['line']}" stroke-width="1.6" />
  <!-- Registration crosshair -->
  <line x1="664" y1="38" x2="676" y2="38" stroke="{p['accent']}" stroke-width="1.2" />
  <line x1="670" y1="32" x2="670" y2="44" stroke="{p['accent']}" stroke-width="1.2" />
  <text x="762" y="64" text-anchor="middle" fill="{p['muted']}" font-family="{FONT_MONO}" font-size="9.5" letter-spacing="2">GENGA CLASSIFICATION</text>
  <line x1="680" y1="74" x2="844" y2="74" stroke="{p['line']}" stroke-width="1.2" />
  <text x="762" y="114" text-anchor="middle" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="26" font-weight="900" letter-spacing="2">{esc(stamp['line1'])}</text>
  <text x="762" y="140" text-anchor="middle" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="19" font-weight="800" letter-spacing="2">{esc(stamp['line2'])}</text>
  <rect x="702" y="154" width="120" height="22" fill="{p['accent']}" />
  <text x="762" y="169" text-anchor="middle" fill="{p['accent_text']}" font-family="{FONT_MONO}" font-size="10" font-weight="800" letter-spacing="1.4">{esc(stamp['badge'])}</text>
</svg>
'''


def build_contact_card_svg(
    cfg: dict,
    mode: str,
    header_label: str,
    tag_right: str,
    email: str,
    subtitle: str,
    cta_label: str,
    accent_bar: bool = False,
) -> str:
    p = palette(mode, cfg["theme"])
    top_fill = p["accent"] if accent_bar else p["ink"]
    top_text = p["accent_text"] if accent_bar else p["bar_text"]
    tag_color = p["accent_text"] if accent_bar else p["accent_glow"]
    if not accent_bar and mode == "dark":
        # Dark mode ink bar is bright white (#F4F7FB), so use deep cobalt for high contrast
        tag_color = p["accent_deep"]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="444" height="136" viewBox="0 0 444 136" role="img" aria-label="{esc(header_label)} — {esc(email)}">
  <rect x="6" y="8" width="432" height="122" fill="{p['accent']}" opacity="0.16" />
  <rect x="2" y="4" width="432" height="122" fill="{p['card']}" stroke="{p['line']}" stroke-width="2" />
  <rect x="2" y="4" width="432" height="28" fill="{top_fill}" />
  <rect x="2" y="4" width="10" height="28" fill="{p['accent']}" />
  <text x="22" y="22" fill="{top_text}" font-family="{FONT_MONO}" font-size="10.5" font-weight="800" letter-spacing="1.5">{esc(header_label)}</text>
  <text x="420" y="22" text-anchor="end" fill="{tag_color}" font-family="{FONT_MONO}" font-size="10" font-weight="800" letter-spacing="1.2">{esc(tag_right)}</text>

  <text x="22" y="66" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="19.5" font-weight="900" letter-spacing="0.4">{esc(email)}</text>
  <rect x="22" y="74" width="76" height="3" fill="{p['accent']}" />
  <text x="22" y="98" fill="{p['muted']}" font-family="{FONT_SANS}" font-size="12.5" font-weight="500">{esc(subtitle)}</text>

  <rect x="318" y="88" width="102" height="24" fill="{p['accent']}" />
  <text x="369" y="104" text-anchor="middle" fill="{p['accent_text']}" font-family="{FONT_MONO}" font-size="10" font-weight="800" letter-spacing="1.1">{esc(cta_label)}</text>
</svg>
'''


def build_works_svg(cfg: dict, mode: str) -> str:
    p = palette(mode, cfg["theme"])
    works = cfg["featured_works"][:4]

    if len(works) == 1:
        w = works[0]
        ch = esc(w["chapter"])
        name = esc(w["name"])
        subtitle = esc(w.get("subtitle", ""))
        desc = esc(w["desc"])
        tag = esc(w["tag"].upper())
        highlights = w.get("highlights", [])

        pills = []
        px = 148
        for item in highlights[:5]:
            label = esc(item)
            w_est = sum(13 if ord(c) > 127 else 8 for c in item) + 20
            pills.append(
                f'<rect x="{px}" y="128" width="{w_est}" height="22" fill="none" stroke="{p["line"]}" stroke-width="1.3" />'
                f'<text x="{px + w_est // 2}" y="143" text-anchor="middle" fill="{p["ink"]}" font-family="{FONT_SANS}" font-size="11" font-weight="700">{label}</text>'
            )
            px += w_est + 10

        return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="184" viewBox="0 0 900 184" role="img" aria-label="Featured Work — {name}">
  <defs>
    <pattern id="work-grid-{mode}" width="12" height="12" patternUnits="userSpaceOnUse">
      <path d="M 12 0 L 0 0 0 12" fill="none" stroke="{p['guide']}" stroke-width="0.5" opacity="0.2" />
    </pattern>
  </defs>

  <rect x="14" y="14" width="876" height="158" fill="{p['accent']}" opacity="0.16" />
  <rect x="10" y="10" width="876" height="158" fill="{p['card']}" stroke="{p['line']}" stroke-width="2" />

  <!-- Left keyframe spine -->
  <rect x="10" y="10" width="114" height="158" fill="{p['paper']}" />
  <rect x="10" y="10" width="114" height="158" fill="url(#work-grid-{mode})" />
  <line x1="124" y1="10" x2="124" y2="168" stroke="{p['line']}" stroke-width="2" />
  <rect x="10" y="10" width="114" height="32" fill="{p['accent']}" />
  <text x="67" y="31" text-anchor="middle" fill="{p['accent_text']}" font-family="{FONT_MONO}" font-size="12" font-weight="900" letter-spacing="1.6">{ch}</text>

  <!-- Sharp wireframe cube emblem with cobalt core -->
  <g transform="translate(67,104)" fill="none" stroke="{p['line']}" stroke-width="2">
    <polygon points="0,-26 24,-13 24,13 0,26 -24,13 -24,-13" fill="{p['card']}" />
    <line x1="0" y1="0" x2="0" y2="26" />
    <line x1="0" y1="0" x2="24" y2="-13" />
    <line x1="0" y1="0" x2="-24" y2="-13" />
    <circle cx="0" cy="0" r="5" fill="{p['accent']}" stroke="none" />
    <circle cx="0" cy="0" r="2" fill="#FFFFFF" stroke="none" />
  </g>

  <!-- Right content -->
  <text x="148" y="42" fill="{p['muted']}" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" letter-spacing="1.8">KEYFRAME WORK // {tag}</text>
  <text x="862" y="42" text-anchor="end" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="11" font-weight="800" letter-spacing="1">FLAGSHIP ↗</text>

  <text x="148" y="76" fill="{p['ink']}" font-family="{FONT_SANS}" font-size="24" font-weight="900">{name}</text>
  <text x="148" y="100" fill="{p['ink']}" font-family="{FONT_SANS}" font-size="14" font-weight="600">{subtitle}</text>
  <text x="148" y="119" fill="{p['muted']}" font-family="{FONT_SANS}" font-size="12.5">{desc}</text>

  {"".join(pills)}
</svg>
'''

    cards = []
    positions = [(10, 10), (458, 10), (10, 128), (458, 128)]
    for work, (x, y) in zip(works, positions):
        ch = esc(work["chapter"])
        name = esc(truncate(work["name"], 24))
        desc = esc(truncate(work["desc"], 28))
        tag = esc(work["tag"].upper())
        cards.append(f'''
  <g transform="translate({x},{y})">
    <rect x="4" y="4" width="432" height="104" fill="{p['accent']}" opacity="0.16" />
    <rect width="432" height="104" fill="{p['card']}" stroke="{p['line']}" stroke-width="2" />
    <rect width="68" height="104" fill="{p['paper']}" />
    <line x1="68" y1="0" x2="68" y2="104" stroke="{p['line']}" stroke-width="1.8" />
    <rect x="0" y="0" width="68" height="26" fill="{p['accent']}" />
    <text x="34" y="17" text-anchor="middle" fill="{p['accent_text']}" font-family="{FONT_MONO}" font-size="11" font-weight="800" letter-spacing="1">{ch}</text>
    <text x="34" y="70" text-anchor="middle" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="22" font-weight="900">↗</text>
    <text x="86" y="34" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="17" font-weight="800">{name}</text>
    <text x="86" y="60" fill="{p['muted']}" font-family="{FONT_SANS}" font-size="13">{desc}</text>
    <rect x="86" y="74" width="{max(64, len(tag) * 9 + 18)}" height="20" fill="none" stroke="{p['line']}" stroke-width="1.2" />
    <text x="{86 + max(64, len(tag) * 9 + 18) // 2}" y="88" text-anchor="middle" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="10" font-weight="700" letter-spacing="1">{tag}</text>
    <circle cx="412" cy="22" r="4" fill="{p['accent']}" />
  </g>''')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="246" viewBox="0 0 900 246" role="img" aria-label="Selected Works">
  {"".join(cards)}
</svg>
'''


def build_stats_svg(cfg: dict, stats: dict, mode: str, source_label: str) -> str:
    p = palette(mode, cfg["theme"])
    metrics = [
        ("STARS", stats["stars"]),
        ("COMMITS", stats["commits_year"]),
        ("REPOS", stats["public_repos"]),
        ("FOLLOWERS", stats["followers"]),
    ]

    metric_svg = []
    for idx, (label, val) in enumerate(metrics):
        x = 34 + idx * 116
        val_str = str(val)
        font_size = 24 if len(val_str) > 3 else 30
        metric_svg.append(f'''
    <text x="{x}" y="88" fill="{p['muted']}" font-family="{FONT_MONO}" font-size="10" font-weight="700" letter-spacing="1.6">{label}</text>
    <text x="{x}" y="128" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="{font_size}" font-weight="900">{esc(val_str)}</text>
    <rect x="{x}" y="140" width="52" height="3" fill="{p['accent']}" />''')

    langs = stats["languages"][:5]
    bar_x = 528
    bar_w = 336
    bar_segments = []
    legend_svg = []
    shades_light = [p["accent"], "#0B0D12", "#475569", "#94A3B8", "#CBD5E1"]
    shades_dark = [p["accent"], "#F4F7FB", "#94A3B8", "#64748B", "#334155"]
    shades = shades_dark if mode == "dark" else shades_light

    cur_x = bar_x
    total = sum(item["pct"] for item in langs) or 100
    for i, item in enumerate(langs):
        seg_w = max(4, round((item["pct"] / total) * bar_w))
        if i == len(langs) - 1:
            seg_w = max(4, (bar_x + bar_w) - cur_x)
        color = shades[i % len(shades)]
        bar_segments.append(f'<rect x="{cur_x}" y="90" width="{seg_w}" height="16" fill="{color}" />')
        cur_x += seg_w

        lx = 528 + (i % 2) * 172
        ly = 132 + (i // 2) * 24
        legend_svg.append(
            f'<rect x="{lx}" y="{ly - 9}" width="10" height="10" fill="{color}" stroke="{p["line"]}" stroke-width="0.6" />'
        )
        legend_svg.append(
            f'<text x="{lx + 16}" y="{ly}" fill="{p["ink"]}" font-family="{FONT_MONO}" font-size="11" font-weight="600">{esc(item["name"])} <tspan fill="{p["muted"]}">{item["pct"]}%</tspan></text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="206" viewBox="0 0 900 206" role="img" aria-label="GitHub Stats">
  <rect x="10" y="10" width="880" height="186" fill="{p['card']}" stroke="{p['line']}" stroke-width="2" />
  <rect x="10" y="10" width="880" height="32" fill="{p['ink']}" />
  <rect x="10" y="10" width="10" height="32" fill="{p['accent']}" />
  <text x="32" y="31" fill="{p['bar_text']}" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" letter-spacing="2">SHEET 03 // TELEMETRY · 原画数据</text>
  <text x="872" y="31" text-anchor="end" fill="{p['accent_glow']}" font-family="{FONT_MONO}" font-size="10" font-weight="700" letter-spacing="1.4">{esc(source_label)}</text>

  {"".join(metric_svg)}

  <line x1="504" y1="54" x2="504" y2="180" stroke="{p['line']}" stroke-width="1.3" stroke-dasharray="4 4" />

  <text x="528" y="76" fill="{p['muted']}" font-family="{FONT_MONO}" font-size="10" font-weight="700" letter-spacing="1.6">TOP LANGUAGES // 语言占比</text>
  <rect x="{bar_x}" y="90" width="{bar_w}" height="16" fill="{p['faint']}" stroke="{p['line']}" stroke-width="1.2" />
  {"".join(bar_segments)}
  <rect x="{bar_x}" y="90" width="{bar_w}" height="16" fill="none" stroke="{p['line']}" stroke-width="1.2" />
  {"".join(legend_svg)}
</svg>
'''


def build_easter_svg(cfg: dict, mode: str, today: str) -> str:
    p = palette(mode, cfg["theme"])
    qf = cfg["quote_featured"]
    q_zh = esc(qf["zh"])
    q_en_raw = qf["en"]
    if ", " in q_en_raw and len(q_en_raw) > 32:
        left, right = q_en_raw.split(", ", 1)
        q_en_1, q_en_2 = esc(left + ","), esc(right)
    else:
        q_en_1, q_en_2 = esc(q_en_raw), ""
    q_author = esc(qf["author"])

    st = cfg["status"]
    pct = max(5, min(100, int(st.get("progress", st.get("coffee_level", 86)))))
    fill_w = round(pct / 100 * 196)
    egg = cfg["easter_egg"]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="168" viewBox="0 0 900 168" role="img" aria-label="Genga Easter Egg Triptych">
  <!-- Panel A: Epigraph Quote -->
  <rect x="10" y="10" width="284" height="148" fill="{p['card']}" stroke="{p['line']}" stroke-width="2" />
  <rect x="10" y="10" width="284" height="24" fill="{p['paper']}" />
  <line x1="10" y1="34" x2="294" y2="34" stroke="{p['line']}" stroke-width="1.5" />
  <text x="24" y="26" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="10" font-weight="700" letter-spacing="1.4">EPIGRAPH · 扉页语录</text>
  <text x="24" y="60" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="22" font-weight="900">“</text>
  <text x="24" y="82" fill="{p['ink']}" font-family="{FONT_SANS}" font-size="13" font-weight="700">{q_zh}</text>
  <text x="24" y="104" fill="{p['muted']}" font-family="{FONT_MONO}" font-size="9.8" font-style="italic">{q_en_1}</text>
  <text x="24" y="119" fill="{p['muted']}" font-family="{FONT_MONO}" font-size="9.8" font-style="italic">{q_en_2}</text>
  <text x="24" y="142" fill="{p['muted']}" font-family="{FONT_SANS}" font-size="10">— {q_author}</text>

  <!-- Panel B: Frame Progress -->
  <rect x="308" y="10" width="284" height="148" fill="{p['card']}" stroke="{p['line']}" stroke-width="2" />
  <rect x="308" y="10" width="284" height="24" fill="{p['ink']}" />
  <text x="322" y="26" fill="{p['bar_text']}" font-family="{FONT_MONO}" font-size="10" font-weight="800" letter-spacing="1.4">FRAME PROGRESS · 当前绘制</text>
  <text x="322" y="60" fill="{p['muted']}" font-family="{FONT_MONO}" font-size="10" letter-spacing="1">{esc(st['track_label'])} · {esc(st['mood'])}</text>
  <text x="322" y="84" fill="{p['ink']}" font-family="{FONT_SANS}" font-size="13.5" font-weight="700">{esc(truncate(st['now_playing'], 28))}</text>
  <text x="322" y="114" fill="{p['muted']}" font-family="{FONT_MONO}" font-size="10" font-weight="700">KEYFRAME SYNC</text>
  <text x="520" y="114" text-anchor="end" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="10" font-weight="700">{pct}%</text>
  <rect x="322" y="124" width="196" height="12" fill="{p['faint']}" stroke="{p['line']}" stroke-width="1.2" />
  <rect x="322" y="124" width="{fill_w}" height="12" fill="{p['accent']}" />
  <!-- Small 4-point star emblem -->
  <g transform="translate(556,128)">
    <polygon points="0,-13 3,-3 13,0 3,3 0,13 -3,3 -13,0 -3,-3" fill="{p['accent']}" />
    <circle cx="0" cy="0" r="2.5" fill="#FFFFFF" />
  </g>

  <!-- Panel C: Keyframe Archive -->
  <rect x="606" y="10" width="284" height="148" fill="{p['paper']}" stroke="{p['line']}" stroke-width="2" />
  <rect x="606" y="10" width="284" height="24" fill="{p['accent']}" />
  <text x="620" y="26" fill="{p['accent_text']}" font-family="{FONT_MONO}" font-size="10" font-weight="800" letter-spacing="1.4">{esc(egg['label'])} · 隐藏原画库</text>
  <text x="748" y="84" text-anchor="middle" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="30" font-weight="900" letter-spacing="3">24 FPS</text>
  <text x="748" y="108" text-anchor="middle" fill="{p['muted']}" font-family="{FONT_SANS}" font-size="12">{esc(truncate(egg['hint'], 28))}</text>
  <rect x="678" y="120" width="140" height="22" fill="{p['accent']}" />
  <text x="748" y="135" text-anchor="middle" fill="{p['accent_text']}" font-family="{FONT_MONO}" font-size="10" font-weight="800" letter-spacing="1.2">OPEN ARCHIVE →</text>
</svg>
'''


def build_snake_placeholder_svg(cfg: dict, mode: str) -> str:
    p = palette(mode, cfg["theme"])
    cols = 42
    rows = 7
    cell = 14
    gap = 4
    ox = 74
    oy = 30
    cells = []
    snake_path = {
        (4, 2), (5, 2), (6, 2), (7, 2), (7, 3), (7, 4), (8, 4), (9, 4),
        (10, 4), (11, 4), (12, 4), (12, 3), (12, 2), (13, 2), (14, 2),
        (15, 2), (16, 2), (16, 3), (16, 4), (16, 5), (17, 5), (18, 5),
        (19, 5), (20, 5), (20, 4), (20, 3), (21, 3), (22, 3), (23, 3),
        (24, 3), (25, 3), (26, 3), (26, 2), (26, 1), (27, 1), (28, 1),
    }
    for r in range(rows):
        for c in range(cols):
            x = ox + c * (cell + gap)
            y = oy + r * (cell + gap)
            if (c, r) in snake_path:
                fill = p["accent"]
            elif (c * 7 + r * 13) % 11 == 0:
                fill = p["ink"]
            elif (c * 5 + r * 3) % 7 == 0:
                fill = p["muted"]
            else:
                fill = p["faint"]
            cells.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{fill}" />')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="190" viewBox="0 0 900 190" role="img" aria-label="Contribution Snake Preview">
  <rect x="10" y="10" width="880" height="170" fill="{p['card']}" stroke="{p['line']}" stroke-width="2" />
  {"".join(cells)}
  <text x="450" y="164" text-anchor="middle" fill="{p['muted']}" font-family="{FONT_MONO}" font-size="10.5" letter-spacing="1.4">PREVIEW TIMELINE · RUN GITHUB ACTIONS TO GENERATE LIVE COBALT SNAKE</text>
</svg>
'''


def fetch_github_stats(username: str) -> dict | None:
    if not username or username == "your-username":
        return None
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "github-profile-genga-generator",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    def get_json(url: str):
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))

    try:
        user = get_json(f"https://api.github.com/users/{urllib.parse.quote(username)}")
        repos = get_json(
            f"https://api.github.com/users/{urllib.parse.quote(username)}/repos?per_page=100&type=owner&sort=updated"
        )
        stars = sum(int(r.get("stargazers_count", 0)) for r in repos if not r.get("fork"))
        lang_counts: dict[str, int] = {}
        for r in repos:
            if r.get("fork"):
                continue
            lang = r.get("language")
            if lang:
                lang_counts[lang] = lang_counts.get(lang, 0) + 1
        total_lang = sum(lang_counts.values()) or 1
        top_langs = sorted(lang_counts.items(), key=lambda kv: kv[1], reverse=True)[:5]
        languages = [
            {"name": name, "pct": max(1, round(count / total_lang * 100))}
            for name, count in top_langs
        ]
        if not languages:
            languages = [{"name": "Kotlin", "pct": 100}]

        commits_est = 0
        try:
            events = get_json(
                f"https://api.github.com/users/{urllib.parse.quote(username)}/events/public?per_page=100"
            )
            for ev in events:
                if ev.get("type") == "PushEvent":
                    commits_est += len(ev.get("payload", {}).get("commits", []))
        except Exception:
            commits_est = 0

        return {
            "public_repos": int(user.get("public_repos", 0)),
            "followers": int(user.get("followers", 0)),
            "stars": stars,
            "commits_year": commits_est if commits_est > 0 else "LIVE",
            "languages": languages,
        }
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as exc:
        print(f"[warn] GitHub API fetch failed ({exc}); using stats_fallback.")
        return None


def shield_badge(label: str, logo: str = "") -> str:
    encoded = urllib.parse.quote(label.replace("-", "--").replace(" ", "_"))
    logo_param = f"&logo={urllib.parse.quote(logo)}&logoColor=60A5FA" if logo else ""
    return f"https://img.shields.io/badge/{encoded}-0B0D12?style=for-the-badge{logo_param}"


def build_readme(cfg: dict, has_live_snake: bool) -> str:
    username = cfg["username"]
    raw_base = f"https://raw.githubusercontent.com/{username}/{username}/main/assets"
    tech_badges = "\n  ".join(
        f'<img src="{shield_badge(item["name"], item.get("logo", ""))}" alt="{esc(item["name"])}" />'
        for item in cfg["tech_stack"]
    )
    snake_light = f"{raw_base}/snake-light.svg" if has_live_snake else f"{raw_base}/snake-placeholder-light.svg"
    snake_dark = f"{raw_base}/snake-dark.svg" if has_live_snake else f"{raw_base}/snake-placeholder-dark.svg"

    works = cfg["featured_works"][:4]
    work_links = " · ".join(f'[{w["chapter"]} {w["name"]}]({w["url"]})' for w in works)
    works_block = (
        f'<a href="{esc(works[0]["url"])}">\n'
        f'  <picture>\n'
        f'    <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/works-dark.svg" />\n'
        f'    <source media="(prefers-color-scheme: light)" srcset="{raw_base}/works-light.svg" />\n'
        f'    <img alt="Selected works index" src="{raw_base}/works-light.svg" width="100%" />\n'
        f'  </picture>\n'
        f'</a>'
        if len(works) == 1
        else f'<picture>\n  <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/works-dark.svg" />\n  <source media="(prefers-color-scheme: light)" srcset="{raw_base}/works-light.svg" />\n  <img alt="Selected works index" src="{raw_base}/works-light.svg" width="100%" />\n</picture>'
    )

    return f'''<div align="center">

<!-- HERO GENGA SHEET (Auto light/dark) -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/header-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="{raw_base}/header-light.svg" />
  <img alt="{esc(cfg["display_name"])} banner" src="{raw_base}/header-light.svg" width="100%" />
</picture>

<br/>

<!-- CHARACTER SPEC -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/about-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="{raw_base}/about-light.svg" />
  <img alt="Character spec sheet" src="{raw_base}/about-light.svg" width="100%" />
</picture>

<br/>

<!-- CONTACT DUO PANELS (Direct Mail + AI Assistant Mail) -->
<p>
  <a href="mailto:yuxxmyxx@gmail.com">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/contact-direct-dark.svg" />
      <source media="(prefers-color-scheme: light)" srcset="{raw_base}/contact-direct-light.svg" />
      <img alt="Direct Email yuxxmyxx@gmail.com" src="{raw_base}/contact-direct-light.svg" width="49%" />
    </picture>
  </a>
  <a href="mailto:ilkeyou@muse.ai">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/contact-ai-dark.svg" />
      <source media="(prefers-color-scheme: light)" srcset="{raw_base}/contact-ai-light.svg" />
      <img alt="AI Assistant Email ilkeyou@muse.ai" src="{raw_base}/contact-ai-light.svg" width="49%" />
    </picture>
  </a>
</p>

<br/>

### `SHEET 02 // TECH STACK · 常用工具`

<p>
  {tech_badges}
</p>

<br/>

### `KEYFRAME INDEX // SELECTED WORKS · 代表项目`

{works_block}

<sub>{work_links}</sub>

<br/><br/>

<!-- GITHUB STATS (Generated locally via GitHub Actions) -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/stats-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="{raw_base}/stats-light.svg" />
  <img alt="GitHub stats" src="{raw_base}/stats-light.svg" width="100%" />
</picture>

<br/>

### `TIMELINE // CONTRIBUTION SNAKE · 提交轨迹`

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="{snake_dark}" />
  <source media="(prefers-color-scheme: light)" srcset="{snake_light}" />
  <img alt="Contribution snake" src="{snake_light}" width="100%" />
</picture>

<br/>

<!-- EASTER EGG TRIPTYCH -->
<a href="{esc(cfg["easter_egg"]["url"])}">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/easter-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="{raw_base}/easter-light.svg" />
    <img alt="Genga easter egg triptych" src="{raw_base}/easter-light.svg" width="100%" />
  </picture>
</a>

<br/><br/>

<sub>© {dt.date.today().year} {esc(cfg["display_name"])} · <a href="https://github.com/{esc(username)}">{esc(cfg["handle"])}</a> · Ink &amp; Cobalt Flame</sub>

</div>
'''


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate genga GitHub profile assets.")
    parser.add_argument("--fetch-github", action="store_true", help="Fetch live stats from GitHub API.")
    args = parser.parse_args()

    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    today = dt.date.today().isoformat()
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    stats = cfg["stats_fallback"]
    source_label = "SYNC ON ACTIONS"
    if args.fetch_github:
        live = fetch_github_stats(cfg["username"])
        if live is not None:
            stats = live
            source_label = f"UPDATED {today}"

    for mode in ("light", "dark"):
        (ASSETS_DIR / f"header-{mode}.svg").write_text(build_header_svg(cfg, mode, today), encoding="utf-8")
        (ASSETS_DIR / f"about-{mode}.svg").write_text(build_about_svg(cfg, mode), encoding="utf-8")
        (ASSETS_DIR / f"contact-direct-{mode}.svg").write_text(
            build_contact_card_svg(
                cfg,
                mode,
                header_label="DIRECT MAIL // 个人直联",
                tag_right="01",
                email="yuxxmyxx@gmail.com",
                subtitle="开发交流 / 问题反馈 / 随时直邮",
                cta_label="SEND MAIL ↗",
                accent_bar=False,
            ),
            encoding="utf-8",
        )
        (ASSETS_DIR / f"contact-ai-{mode}.svg").write_text(
            build_contact_card_svg(
                cfg,
                mode,
                header_label="AI ASSISTANT // 助手转达",
                tag_right="AI · 02",
                email="ilkeyou@muse.ai",
                subtitle="想交流的内容发这里，AI 助手会汇总转达",
                cta_label="MAIL AI ↗",
                accent_bar=True,
            ),
            encoding="utf-8",
        )
        (ASSETS_DIR / f"works-{mode}.svg").write_text(build_works_svg(cfg, mode), encoding="utf-8")
        (ASSETS_DIR / f"stats-{mode}.svg").write_text(
            build_stats_svg(cfg, stats, mode, source_label), encoding="utf-8"
        )
        (ASSETS_DIR / f"easter-{mode}.svg").write_text(build_easter_svg(cfg, mode, today), encoding="utf-8")
        (ASSETS_DIR / f"snake-placeholder-{mode}.svg").write_text(
            build_snake_placeholder_svg(cfg, mode), encoding="utf-8"
        )

    has_live_snake = (ASSETS_DIR / "snake-light.svg").exists() and (ASSETS_DIR / "snake-dark.svg").exists()
    README_PATH.write_text(build_readme(cfg, has_live_snake=has_live_snake), encoding="utf-8")
    print(f"Generated genga assets in {ASSETS_DIR} and updated {README_PATH} (source: {source_label}).")


if __name__ == "__main__":
    main()
