#!/usr/bin/env python3
"""Generate monochrome animation genga x cobalt-flame GitHub Profile SVGs & README.md.

Uses only the Python standard library — zero external dependencies.
Optimized for mobile portrait readability (compact 560px/440px canvases, larger typography,
vertical panel composition, and responsive README width wrapping).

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

MAIN_SVG_WIDTH = 560
CONTACT_SVG_WIDTH = 440


def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def truncate(text: str, max_len: int) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"


def estimate_text_width(text: str, font_size: float, letter_spacing: float = 0.0) -> float:
    return sum((font_size * 1.02 if ord(c) > 127 else font_size * 0.62) + letter_spacing for c in text)


def wrap_svg_text(text: str, font_size: float, max_width: float) -> list[str]:
    """Wrap text into <= 2 readable lines for narrow SVG canvases."""
    if estimate_text_width(text, font_size) <= max_width:
        return [text]

    # Prefer splitting at " · " separators
    if " · " in text:
        parts = text.split(" · ")
        lines: list[str] = []
        cur = ""
        for part in parts:
            cand = f"{cur} · {part}" if cur else part
            if cur and estimate_text_width(cand, font_size) > max_width:
                lines.append(cur)
                cur = part
            else:
                cur = cand
        if cur:
            lines.append(cur)
        return lines

    # Fallback: split near a space or CJK boundary
    best_idx = -1
    acc = 0.0
    for idx, ch in enumerate(text):
        acc += font_size * 1.02 if ord(ch) > 127 else font_size * 0.62
        if acc <= max_width:
            if ch in (" ", "·", "、", "，", "&", "/") or ord(ch) > 127:
                best_idx = idx + 1
        else:
            break
    if best_idx > 0 and best_idx < len(text):
        first = text[:best_idx].rstrip(" ·")
        second = text[best_idx:].lstrip(" ·")
        if first and second:
            return [first, second]
    return [text]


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
            "bar_tag": accent_deep,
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
        "bar_tag": accent_glow,
    }


def genga_peg_holes(p: dict[str, str], width: int = MAIN_SVG_WIDTH) -> str:
    """Classic Japanese animation genga 3-hole tap bar at the top edge."""
    cx = width // 2
    left_x = cx - 96
    right_x = cx + 56
    return f'''
  <!-- Genga top tap-bar registration holes -->
  <rect x="0" y="0" width="{width}" height="34" fill="{p['paper']}" />
  <line x1="0" y1="34" x2="{width}" y2="34" stroke="{p['line']}" stroke-width="1.6" />
  <rect x="{left_x}" y="12" width="40" height="10" rx="5" fill="{p['peg_fill']}" stroke="{p['line']}" stroke-width="1.3" />
  <circle cx="{cx}" cy="17" r="5.5" fill="{p['peg_fill']}" stroke="{p['line']}" stroke-width="1.3" />
  <rect x="{right_x}" y="12" width="40" height="10" rx="5" fill="{p['peg_fill']}" stroke="{p['line']}" stroke-width="1.3" />
  <line x1="{cx}" y1="5" x2="{cx}" y2="29" stroke="{p['guide']}" stroke-width="0.9" opacity="0.55" />
  <line x1="{cx - 14}" y1="17" x2="{cx + 14}" y2="17" stroke="{p['guide']}" stroke-width="0.9" opacity="0.55" />'''


def build_header_svg(cfg: dict, mode: str, today: str) -> str:
    p = palette(mode, cfg["theme"])
    display = esc(cfg["display_name"])
    tagline_en = esc(cfg["tagline_en"])
    tagline_zh = esc(cfg["tagline_zh"])
    sheet_no = esc(cfg.get("sheet_no", "CUT 001"))
    scene_no = esc(cfg.get("scene_no", "SCENE 01"))
    handle = esc(cfg["handle"])
    ono = esc(cfg["onomatopoeia"])
    zh_lines = wrap_svg_text(cfg["tagline_zh"], 17.5, 484)
    extra_h = (len(zh_lines) - 1) * 26
    w, h = MAIN_SVG_WIDTH, 364 + extra_h
    zh_svg = "".join(
        f'<text x="36" y="{278 + i * 26}" fill="{p["ink"]}" font-family="{FONT_SANS}" font-size="17.5" font-weight="600">{esc(line)}</text>'
        for i, line in enumerate(zh_lines)
    )
    chips_y = 296 + extra_h
    frame_h = 300 + extra_h
    crop_y = 334 + extra_h

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{display} — {tagline_en}">
  <defs>
    <pattern id="genga-grid-{mode}" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="{p['guide']}" stroke-width="0.55" opacity="0.14" />
    </pattern>
    <pattern id="sketch-hatch-{mode}" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(-35)">
      <line x1="0" y1="0" x2="0" y2="8" stroke="{p['dot']}" stroke-width="1.5" />
    </pattern>
    <filter id="cobalt-glow-{mode}" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="4.5" result="blur" />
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
  <rect width="{w}" height="{h}" fill="{p['card']}" stroke="{p['line']}" stroke-width="2" />
  <rect x="0" y="34" width="{w}" height="{h - 34}" fill="url(#genga-grid-{mode})" />
  {genga_peg_holes(p, w)}

  <!-- Top tap-bar labels -->
  <text x="16" y="22" fill="{p['muted']}" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" letter-spacing="1.2">{scene_no} · {sheet_no}</text>
  <text x="{w - 16}" y="22" text-anchor="end" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" letter-spacing="1">{esc(today)}</text>

  <!-- Inner composition frame -->
  <rect x="16" y="48" width="{w - 32}" height="{frame_h}" fill="{p['card']}" fill-opacity="0.94" stroke="{p['line']}" stroke-width="2.2" />
  <rect x="22" y="54" width="{w - 44}" height="{frame_h - 12}" fill="none" stroke="{p['guide']}" stroke-width="0.9" stroke-dasharray="6 4" opacity="0.4" />

  <!-- Right crest backdrop -->
  <rect x="366" y="80" width="178" height="136" fill="{p['paper']}" />
  <rect x="366" y="80" width="178" height="136" fill="url(#sketch-hatch-{mode})" opacity="0.4" />
  <line x1="366" y1="80" x2="366" y2="216" stroke="{p['line']}" stroke-width="1.6" />
  <line x1="24" y1="216" x2="544" y2="216" stroke="{p['line']}" stroke-width="1.4" />

  <!-- Left vertical cobalt ink bar -->
  <rect x="16" y="48" width="8" height="{frame_h}" fill="{p['accent']}" />

  <!-- Top metadata bar inside frame -->
  <line x1="24" y1="80" x2="544" y2="80" stroke="{p['line']}" stroke-width="1.4" />
  <text x="36" y="69" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="13" font-weight="800" letter-spacing="1.4">KEY ANIMATION // PROFILE</text>
  <text x="528" y="69" text-anchor="end" fill="{p['muted']}" font-family="{FONT_MONO}" font-size="13" font-weight="700" letter-spacing="0.8">{handle}</text>

  <!-- Main hero typography -->
  <text x="36" y="156" fill="{p['ink']}" font-family="{FONT_SANS}" font-size="56" font-weight="900" letter-spacing="6">{display}</text>
  <rect x="36" y="172" width="160" height="5" fill="url(#flame-grad-{mode})" />

  <!-- Sharp manga onomatopoeia stamp -->
  <g transform="translate(242,102) rotate(-6)">
    <rect x="0" y="0" width="90" height="28" fill="{p['accent']}" stroke="{p['line']}" stroke-width="1.8" />
    <text x="45" y="19.5" text-anchor="middle" fill="{p['accent_text']}" font-family="{FONT_SANS}" font-size="14.5" font-weight="900" letter-spacing="1">{ono}</text>
  </g>

  <!-- Right Panel: Cobalt Flame Crest -->
  <g transform="translate(455,148)">
    <circle r="52" fill="{p['card']}" stroke="{p['line']}" stroke-width="1.8" />
    <circle r="42" fill="none" stroke="{p['guide']}" stroke-width="1" stroke-dasharray="4 4" opacity="0.6" />
    <line x1="-68" y1="0" x2="68" y2="0" stroke="{p['line']}" stroke-width="1" opacity="0.35" />
    <line x1="0" y1="-58" x2="0" y2="58" stroke="{p['line']}" stroke-width="1" opacity="0.35" />
    <line x1="-48" y1="-30" x2="48" y2="30" stroke="{p['line']}" stroke-width="1.3" />
    <line x1="-44" y1="34" x2="44" y2="-34" stroke="{p['line']}" stroke-width="1" opacity="0.5" />
    <polygon points="0,-39 10,-10 39,0 10,10 0,39 -10,10 -39,0 -10,-10" fill="{p['ink']}" />
    <path d="M-34,0 Q-12,-10 0,-21 Q8,-5 32,0 Q8,5 0,21 Q-12,10 -34,0 Z" fill="{p['accent']}" filter="url(#cobalt-glow-{mode})" opacity="0.88" />
    <path d="M0,-18 C6,-9 9,-3 0,13 C-9,-3 -6,-9 0,-18 Z" fill="{p['accent_glow']}" />
    <circle cx="0" cy="0" r="3.8" fill="#FFFFFF" />
  </g>

  <!-- Full-width taglines & chips -->
  <text x="36" y="246" fill="{p['muted']}" font-family="{FONT_MONO}" font-size="14.5" font-weight="700" letter-spacing="1.2">{tagline_en}</text>
  {zh_svg}

  <!-- Sharp tag chips -->
  <rect x="36" y="{chips_y}" width="116" height="32" fill="{p['ink']}" />
  <text x="94" y="{chips_y + 21}" text-anchor="middle" fill="{p['bar_tag']}" font-family="{FONT_MONO}" font-size="13.5" font-weight="800" letter-spacing="1.1">ANDROID</text>
  <rect x="164" y="{chips_y}" width="144" height="32" fill="none" stroke="{p['line']}" stroke-width="1.6" />
  <text x="236" y="{chips_y + 21}" text-anchor="middle" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="13.5" font-weight="700" letter-spacing="1.1">MIUIX · KMP</text>
  <rect x="320" y="{chips_y}" width="116" height="32" fill="none" stroke="{p['accent']}" stroke-width="1.6" />
  <text x="378" y="{chips_y + 21}" text-anchor="middle" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="13.5" font-weight="700" letter-spacing="1.1">LSPOSED</text>

  <!-- Corner registration crop mark -->
  <path d="M518 {crop_y} H532 V{crop_y - 14}" fill="none" stroke="{p['line']}" stroke-width="2" />
  <circle cx="530" cy="92" r="3.5" fill="{p['accent']}" />
</svg>
'''


def build_about_svg(cfg: dict, mode: str) -> str:
    p = palette(mode, cfg["theme"])
    a = cfg["about"]
    stamp = cfg.get("stamp", {"line1": "ANDROID", "line2": "BUILDER", "badge": "KEYFRAME ★"})
    w = MAIN_SVG_WIDTH

    stacked_rows = [
        ("NOW // 当前在折腾", a["building"]),
        ("STACK // 技术栈", a["focus"]),
        ("FLOW // 开发方式", a.get("workflow", "")),
    ]

    row_svg = []
    cur_y = 148
    for idx, (label, val) in enumerate(stacked_rows):
        row_svg.append(
            f'<text x="30" y="{cur_y}" fill="{p["accent"]}" font-family="{FONT_MONO}" font-size="13.5" font-weight="800" letter-spacing="1.3">{esc(label)}</text>'
        )
        lines = wrap_svg_text(val, 17.5, 492)
        for li, line in enumerate(lines):
            row_svg.append(
                f'<text x="30" y="{cur_y + 26 + li * 25}" fill="{p["ink"]}" font-family="{FONT_SANS}" font-size="17.5" font-weight="600">{esc(line)}</text>'
            )
        block_bottom = cur_y + 26 + (len(lines) - 1) * 25
        if idx < len(stacked_rows) - 1:
            div_y = block_bottom + 16
            row_svg.append(
                f'<line x1="30" y1="{div_y}" x2="530" y2="{div_y}" stroke="{p["faint"]}" stroke-width="1.2" stroke-dasharray="4 4" />'
            )
            cur_y = div_y + 26
        else:
            cur_y = block_bottom + 20

    strip_y = cur_y
    card_h = (strip_y + 56) - 10
    h = card_h + 20

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Character Spec Sheet">
  <defs>
    <pattern id="about-grid-{mode}" width="16" height="16" patternUnits="userSpaceOnUse">
      <path d="M 16 0 L 0 0 0 16" fill="none" stroke="{p['guide']}" stroke-width="0.55" opacity="0.16" />
    </pattern>
  </defs>

  <!-- Main Spec Card -->
  <rect x="10" y="10" width="540" height="{card_h}" fill="{p['card']}" stroke="{p['line']}" stroke-width="2" />
  <rect x="10" y="10" width="540" height="42" fill="{p['ink']}" />
  <rect x="10" y="10" width="10" height="42" fill="{p['accent']}" />
  <text x="30" y="36" fill="{p['bar_text']}" font-family="{FONT_MONO}" font-size="14.5" font-weight="800" letter-spacing="1.6">SHEET 01 // CHARACTER SPEC · 角色设定</text>
  <text x="532" y="36" text-anchor="end" fill="{p['bar_tag']}" font-family="{FONT_MONO}" font-size="13" font-weight="800">REF. 001</text>

  <!-- Top 2-column row: ROLE & TIME -->
  <text x="30" y="78" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="13.5" font-weight="800" letter-spacing="1.3">ROLE // 角色</text>
  <text x="30" y="104" fill="{p['ink']}" font-family="{FONT_SANS}" font-size="19" font-weight="700">{esc(a['role'])}</text>

  <line x1="330" y1="64" x2="330" y2="112" stroke="{p['faint']}" stroke-width="1.3" stroke-dasharray="4 4" />
  <text x="352" y="78" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="13.5" font-weight="800" letter-spacing="1.3">TIME // 坐标</text>
  <text x="352" y="104" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="19" font-weight="800">{esc(a['location'])}</text>

  <line x1="30" y1="122" x2="530" y2="122" stroke="{p['faint']}" stroke-width="1.2" stroke-dasharray="4 4" />

  {"".join(row_svg)}

  <!-- Bottom Classification Stamp Strip -->
  <rect x="10" y="{strip_y}" width="540" height="56" fill="{p['paper']}" />
  <rect x="10" y="{strip_y}" width="540" height="56" fill="url(#about-grid-{mode})" />
  <line x1="10" y1="{strip_y}" x2="550" y2="{strip_y}" stroke="{p['line']}" stroke-width="1.6" />
  <!-- Registration crosshair -->
  <line x1="28" y1="{strip_y + 28}" x2="44" y2="{strip_y + 28}" stroke="{p['accent']}" stroke-width="1.5" />
  <line x1="36" y1="{strip_y + 20}" x2="36" y2="{strip_y + 36}" stroke="{p['accent']}" stroke-width="1.5" />
  <text x="56" y="{strip_y + 34}" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="17" font-weight="900" letter-spacing="2">{esc(stamp['line1'])} {esc(stamp['line2'])}</text>
  <rect x="382" y="{strip_y + 13}" width="148" height="30" fill="{p['accent']}" />
  <text x="456" y="{strip_y + 33}" text-anchor="middle" fill="{p['accent_text']}" font-family="{FONT_MONO}" font-size="13" font-weight="800" letter-spacing="1.3">{esc(stamp['badge'])}</text>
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
    tag_color = p["accent_text"] if accent_bar else p["bar_tag"]
    w, h = CONTACT_SVG_WIDTH, 178

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(header_label)} — {esc(email)}">
  <rect x="6" y="8" width="428" height="162" fill="{p['accent']}" opacity="0.16" />
  <rect x="2" y="4" width="428" height="162" fill="{p['card']}" stroke="{p['line']}" stroke-width="2" />
  <rect x="2" y="4" width="428" height="36" fill="{top_fill}" />
  <rect x="2" y="4" width="10" height="36" fill="{p['accent']}" />
  <text x="20" y="27" fill="{top_text}" font-family="{FONT_MONO}" font-size="13.5" font-weight="800" letter-spacing="1.3">{esc(header_label)}</text>
  <text x="414" y="27" text-anchor="end" fill="{tag_color}" font-family="{FONT_MONO}" font-size="13" font-weight="800" letter-spacing="1">{esc(tag_right)}</text>

  <text x="20" y="78" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="23" font-weight="900" letter-spacing="0.4">{esc(email)}</text>
  <rect x="20" y="88" width="90" height="4" fill="{p['accent']}" />
  <text x="20" y="116" fill="{p['muted']}" font-family="{FONT_SANS}" font-size="15" font-weight="500">{esc(subtitle)}</text>

  <rect x="284" y="128" width="130" height="28" fill="{p['accent']}" />
  <text x="349" y="147" text-anchor="middle" fill="{p['accent_text']}" font-family="{FONT_MONO}" font-size="13" font-weight="800" letter-spacing="1.1">{esc(cta_label)}</text>
</svg>
'''


def build_works_svg(cfg: dict, mode: str) -> str:
    p = palette(mode, cfg["theme"])
    works = cfg["featured_works"][:4]
    w_svg = MAIN_SVG_WIDTH

    if len(works) == 1:
        w = works[0]
        ch = esc(w["chapter"])
        name = esc(w["name"])
        subtitle = esc(w.get("subtitle", ""))
        desc = esc(w["desc"])
        tag = esc(w["tag"].upper())
        highlights = w.get("highlights", [])

        pills = []
        px, py = 28, 214
        max_x = w_svg - 28
        for item in highlights[:6]:
            label = esc(item)
            w_est = sum(14 if ord(c) > 127 else 8.5 for c in item) + 22
            w_est = int(round(w_est))
            if px + w_est > max_x and px > 28:
                px = 28
                py += 40
            pills.append(
                f'<rect x="{px}" y="{py}" width="{w_est}" height="30" fill="none" stroke="{p["line"]}" stroke-width="1.5" />'
                f'<text x="{px + w_est // 2}" y="{py + 20}" text-anchor="middle" fill="{p["ink"]}" font-family="{FONT_SANS}" font-size="13.5" font-weight="700">{label}</text>'
            )
            px += w_est + 10

        card_h = (py + 30 + 20) - 10
        h_svg = card_h + 24

        return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w_svg}" height="{h_svg}" viewBox="0 0 {w_svg} {h_svg}" role="img" aria-label="Featured Work — {name}">
  <defs>
    <pattern id="work-grid-{mode}" width="12" height="12" patternUnits="userSpaceOnUse">
      <path d="M 12 0 L 0 0 0 12" fill="none" stroke="{p['guide']}" stroke-width="0.55" opacity="0.2" />
    </pattern>
  </defs>

  <rect x="14" y="14" width="536" height="{card_h}" fill="{p['accent']}" opacity="0.16" />
  <rect x="10" y="10" width="536" height="{card_h}" fill="{p['card']}" stroke="{p['line']}" stroke-width="2" />

  <!-- Top keyframe header bar -->
  <rect x="10" y="10" width="536" height="42" fill="{p['paper']}" />
  <line x1="10" y1="52" x2="546" y2="52" stroke="{p['line']}" stroke-width="1.8" />
  <rect x="10" y="10" width="104" height="42" fill="{p['accent']}" />
  <text x="62" y="36" text-anchor="middle" fill="{p['accent_text']}" font-family="{FONT_MONO}" font-size="15" font-weight="900" letter-spacing="1.4">{ch}</text>
  <text x="128" y="36" fill="{p['muted']}" font-family="{FONT_MONO}" font-size="13.5" font-weight="700" letter-spacing="1.2">{tag}</text>
  <text x="530" y="36" text-anchor="end" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="13.5" font-weight="800" letter-spacing="1">FLAGSHIP ↗</text>

  <!-- Cube emblem box -->
  <rect x="28" y="70" width="84" height="84" fill="{p['paper']}" stroke="{p['line']}" stroke-width="1.6" />
  <rect x="28" y="70" width="84" height="84" fill="url(#work-grid-{mode})" />
  <g transform="translate(70,112)" fill="none" stroke="{p['line']}" stroke-width="2">
    <polygon points="0,-26 24,-13 24,13 0,26 -24,13 -24,-13" fill="{p['card']}" />
    <line x1="0" y1="0" x2="0" y2="26" />
    <line x1="0" y1="0" x2="24" y2="-13" />
    <line x1="0" y1="0" x2="-24" y2="-13" />
    <circle cx="0" cy="0" r="5" fill="{p['accent']}" stroke="none" />
    <circle cx="0" cy="0" r="2" fill="#FFFFFF" stroke="none" />
  </g>

  <!-- Title & subtitle -->
  <text x="128" y="106" fill="{p['ink']}" font-family="{FONT_SANS}" font-size="27" font-weight="900">{name}</text>
  <text x="128" y="140" fill="{p['ink']}" font-family="{FONT_SANS}" font-size="16.5" font-weight="600">{subtitle}</text>

  <!-- Full-width description -->
  <text x="28" y="188" fill="{p['muted']}" font-family="{FONT_SANS}" font-size="16" font-weight="500">{desc}</text>

  {"".join(pills)}
</svg>
'''

    cards = []
    card_h = 128
    gap = 16
    for idx, work in enumerate(works):
        y = 10 + idx * (card_h + gap)
        ch = esc(work["chapter"])
        name = esc(truncate(work["name"], 26))
        desc = esc(truncate(work["desc"], 32))
        tag = esc(work["tag"].upper())
        tag_w = max(84, len(tag) * 10 + 22)
        cards.append(f'''
  <g transform="translate(10,{y})">
    <rect x="4" y="4" width="536" height="{card_h}" fill="{p['accent']}" opacity="0.16" />
    <rect width="536" height="{card_h}" fill="{p['card']}" stroke="{p['line']}" stroke-width="2" />
    <rect width="84" height="{card_h}" fill="{p['paper']}" />
    <line x1="84" y1="0" x2="84" y2="{card_h}" stroke="{p['line']}" stroke-width="1.8" />
    <rect x="0" y="0" width="84" height="32" fill="{p['accent']}" />
    <text x="42" y="21" text-anchor="middle" fill="{p['accent_text']}" font-family="{FONT_MONO}" font-size="13" font-weight="800" letter-spacing="1">{ch}</text>
    <text x="42" y="88" text-anchor="middle" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="26" font-weight="900">↗</text>
    <text x="104" y="38" fill="{p['ink']}" font-family="{FONT_SANS}" font-size="21" font-weight="800">{name}</text>
    <text x="104" y="70" fill="{p['muted']}" font-family="{FONT_SANS}" font-size="15.5">{desc}</text>
    <rect x="104" y="88" width="{tag_w}" height="26" fill="none" stroke="{p['line']}" stroke-width="1.4" />
    <text x="{104 + tag_w // 2}" y="106" text-anchor="middle" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" letter-spacing="1">{tag}</text>
    <circle cx="514" cy="24" r="4.5" fill="{p['accent']}" />
  </g>''')

    h_svg = 20 + len(works) * card_h + max(0, len(works) - 1) * gap
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w_svg}" height="{h_svg}" viewBox="0 0 {w_svg} {h_svg}" role="img" aria-label="Selected Works">
  {"".join(cards)}
</svg>
'''


def build_stats_svg(cfg: dict, stats: dict, mode: str, source_label: str) -> str:
    p = palette(mode, cfg["theme"])
    w_svg = MAIN_SVG_WIDTH
    metrics = [
        ("STARS", stats["stars"]),
        ("COMMITS", stats["commits_year"]),
        ("REPOS", stats["public_repos"]),
        ("FOLLOWERS", stats["followers"]),
    ]

    metric_svg = []
    for idx, (label, val) in enumerate(metrics):
        col = idx % 2
        row = idx // 2
        x = 32 if col == 0 else 296
        y_label = 80 if row == 0 else 160
        y_val = y_label + 36
        val_str = str(val)
        font_size = 28 if len(val_str) > 5 else 32
        metric_svg.append(f'''
    <text x="{x}" y="{y_label}" fill="{p['muted']}" font-family="{FONT_MONO}" font-size="14" font-weight="700" letter-spacing="1.4">{label}</text>
    <text x="{x}" y="{y_val}" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="{font_size}" font-weight="900">{esc(val_str)}</text>
    <rect x="{x}" y="{y_val + 10}" width="64" height="4" fill="{p['accent']}" />''')

    langs = stats["languages"][:5]
    bar_x = 32
    bar_w = 496
    bar_y = 262
    bar_segments = []
    legend_svg = []
    shades_light = [p["accent"], "#0B0D12", "#475569", "#94A3B8", "#CBD5E1"]
    shades_dark = [p["accent"], "#F4F7FB", "#94A3B8", "#64748B", "#334155"]
    shades = shades_dark if mode == "dark" else shades_light

    cur_x = bar_x
    total = sum(item["pct"] for item in langs) or 100
    for i, item in enumerate(langs):
        seg_w = max(6, round((item["pct"] / total) * bar_w))
        if i == len(langs) - 1:
            seg_w = max(6, (bar_x + bar_w) - cur_x)
        color = shades[i % len(shades)]
        bar_segments.append(f'<rect x="{cur_x}" y="{bar_y}" width="{seg_w}" height="18" fill="{color}" />')
        cur_x += seg_w

        lx = 32 if i % 2 == 0 else 286
        ly = 308 + (i // 2) * 30
        legend_svg.append(
            f'<rect x="{lx}" y="{ly - 12}" width="13" height="13" fill="{color}" stroke="{p["line"]}" stroke-width="0.8" />'
        )
        legend_svg.append(
            f'<text x="{lx + 20}" y="{ly}" fill="{p["ink"]}" font-family="{FONT_MONO}" font-size="15.5" font-weight="700">{esc(item["name"])} <tspan fill="{p["muted"]}" font-weight="600">{item["pct"]}%</tspan></text>'
        )

    legend_rows = (len(langs) + 1) // 2
    card_h = 286 + legend_rows * 30 + 14
    h_svg = card_h + 20

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w_svg}" height="{h_svg}" viewBox="0 0 {w_svg} {h_svg}" role="img" aria-label="GitHub Stats">
  <rect x="10" y="10" width="540" height="{card_h}" fill="{p['card']}" stroke="{p['line']}" stroke-width="2" />
  <rect x="10" y="10" width="540" height="42" fill="{p['ink']}" />
  <rect x="10" y="10" width="10" height="42" fill="{p['accent']}" />
  <text x="30" y="36" fill="{p['bar_text']}" font-family="{FONT_MONO}" font-size="14.5" font-weight="800" letter-spacing="1.6">SHEET 03 // TELEMETRY · 原画数据</text>
  <text x="532" y="36" text-anchor="end" fill="{p['bar_tag']}" font-family="{FONT_MONO}" font-size="12.5" font-weight="800" letter-spacing="1">{esc(source_label)}</text>

  {"".join(metric_svg)}

  <line x1="274" y1="66" x2="274" y2="212" stroke="{p['faint']}" stroke-width="1.3" stroke-dasharray="4 4" />
  <line x1="32" y1="226" x2="528" y2="226" stroke="{p['line']}" stroke-width="1.4" stroke-dasharray="4 4" />

  <text x="32" y="250" fill="{p['muted']}" font-family="{FONT_MONO}" font-size="14" font-weight="700" letter-spacing="1.4">TOP LANGUAGES // 语言占比</text>
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="18" fill="{p['faint']}" stroke="{p['line']}" stroke-width="1.3" />
  {"".join(bar_segments)}
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="18" fill="none" stroke="{p['line']}" stroke-width="1.3" />
  {"".join(legend_svg)}
</svg>
'''


def build_easter_svg(cfg: dict, mode: str, today: str) -> str:
    p = palette(mode, cfg["theme"])
    w_svg = MAIN_SVG_WIDTH
    qf = cfg["quote_featured"]
    q_zh = esc(qf["zh"])
    q_en_raw = qf["en"]
    if ", " in q_en_raw and len(q_en_raw) > 54:
        left, right = q_en_raw.split(", ", 1)
        q_en_svg = (
            f'<text x="28" y="116" fill="{p["muted"]}" font-family="{FONT_MONO}" font-size="14" font-style="italic">{esc(left + ",")}</text>'
            f'<text x="28" y="136" fill="{p["muted"]}" font-family="{FONT_MONO}" font-size="14" font-style="italic">{esc(right)}</text>'
        )
        author_y = 166
        panel_a_h = 182
    else:
        q_en_svg = f'<text x="28" y="118" fill="{p["muted"]}" font-family="{FONT_MONO}" font-size="14.5" font-style="italic">{esc(q_en_raw)}</text>'
        author_y = 152
        panel_a_h = 168

    q_author = esc(qf["author"])

    st = cfg["status"]
    pct = max(5, min(100, int(st.get("progress", st.get("coffee_level", 86)))))
    bar_w = 446
    fill_w = round(pct / 100 * bar_w)
    egg = cfg["easter_egg"]

    y_b = 10 + panel_a_h + 14
    panel_b_h = 138
    y_c = y_b + panel_b_h + 14
    panel_c_h = 98
    h_svg = y_c + panel_c_h + 10

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w_svg}" height="{h_svg}" viewBox="0 0 {w_svg} {h_svg}" role="img" aria-label="Genga Epigraph and Status">
  <!-- Panel A: Epigraph Quote -->
  <rect x="10" y="10" width="540" height="{panel_a_h}" fill="{p['card']}" stroke="{p['line']}" stroke-width="2" />
  <rect x="10" y="10" width="540" height="36" fill="{p['paper']}" />
  <line x1="10" y1="46" x2="550" y2="46" stroke="{p['line']}" stroke-width="1.6" />
  <text x="28" y="33" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="14" font-weight="800" letter-spacing="1.4">EPIGRAPH · 扉页语录</text>
  <text x="26" y="84" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="28" font-weight="900">“</text>
  <text x="52" y="84" fill="{p['ink']}" font-family="{FONT_SANS}" font-size="20" font-weight="700">{q_zh}</text>
  {q_en_svg}
  <text x="28" y="{author_y}" fill="{p['muted']}" font-family="{FONT_SANS}" font-size="14.5" font-weight="600">— {q_author}</text>

  <!-- Panel B: Frame Progress -->
  <rect x="10" y="{y_b}" width="540" height="{panel_b_h}" fill="{p['card']}" stroke="{p['line']}" stroke-width="2" />
  <rect x="10" y="{y_b}" width="540" height="36" fill="{p['ink']}" />
  <rect x="10" y="{y_b}" width="10" height="36" fill="{p['accent']}" />
  <text x="30" y="{y_b + 23}" fill="{p['bar_text']}" font-family="{FONT_MONO}" font-size="14" font-weight="800" letter-spacing="1.4">FRAME PROGRESS · 当前绘制</text>
  <text x="532" y="{y_b + 23}" text-anchor="end" fill="{p['bar_tag']}" font-family="{FONT_MONO}" font-size="12.5" font-weight="800">{esc(st['track_label'])}</text>
  <text x="28" y="{y_b + 68}" fill="{p['ink']}" font-family="{FONT_SANS}" font-size="19" font-weight="700">{esc(truncate(st['now_playing'], 36))}</text>
  <text x="28" y="{y_b + 98}" fill="{p['muted']}" font-family="{FONT_MONO}" font-size="13.5" font-weight="700" letter-spacing="1">KEYFRAME SYNC · {esc(st['mood'])}</text>
  <text x="474" y="{y_b + 98}" text-anchor="end" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="14.5" font-weight="800">{pct}%</text>
  <rect x="28" y="{y_b + 108}" width="{bar_w}" height="14" fill="{p['faint']}" stroke="{p['line']}" stroke-width="1.3" />
  <rect x="28" y="{y_b + 108}" width="{fill_w}" height="14" fill="{p['accent']}" />
  <g transform="translate(508,{y_b + 114})">
    <polygon points="0,-14 3.5,-3.5 14,0 3.5,3.5 0,14 -3.5,3.5 -14,0 -3.5,-3.5" fill="{p['accent']}" />
    <circle cx="0" cy="0" r="2.8" fill="#FFFFFF" />
  </g>

  <!-- Panel C: Keyframe Archive -->
  <rect x="10" y="{y_c}" width="540" height="{panel_c_h}" fill="{p['paper']}" stroke="{p['line']}" stroke-width="2" />
  <rect x="10" y="{y_c}" width="10" height="{panel_c_h}" fill="{p['accent']}" />
  <text x="34" y="{y_c + 44}" fill="{p['ink']}" font-family="{FONT_MONO}" font-size="28" font-weight="900" letter-spacing="2">24 FPS</text>
  <text x="34" y="{y_c + 74}" fill="{p['muted']}" font-family="{FONT_SANS}" font-size="14.5" font-weight="500">{esc(truncate(egg['hint'], 24))}</text>
  <rect x="372" y="{y_c + 29}" width="158" height="40" fill="{p['accent']}" />
  <text x="451" y="{y_c + 54}" text-anchor="middle" fill="{p['accent_text']}" font-family="{FONT_MONO}" font-size="13.5" font-weight="800" letter-spacing="1.2">OPEN ARCHIVE →</text>
</svg>
'''


def build_snake_placeholder_svg(cfg: dict, mode: str) -> str:
    p = palette(mode, cfg["theme"])
    w_svg, h_svg = MAIN_SVG_WIDTH, 176
    cols = 28
    rows = 7
    cell = 13
    gap = 4
    ox = 44
    oy = 26
    cells = []
    snake_path = {
        (2, 2), (3, 2), (4, 2), (5, 2), (5, 3), (5, 4), (6, 4), (7, 4),
        (8, 4), (9, 4), (10, 4), (10, 3), (10, 2), (11, 2), (12, 2),
        (13, 2), (14, 2), (14, 3), (14, 4), (14, 5), (15, 5), (16, 5),
        (17, 5), (18, 5), (18, 4), (18, 3), (19, 3), (20, 3), (21, 3),
        (22, 3), (23, 3), (23, 2), (23, 1), (24, 1), (25, 1),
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

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w_svg}" height="{h_svg}" viewBox="0 0 {w_svg} {h_svg}" role="img" aria-label="Contribution Snake Preview">
  <rect x="10" y="10" width="540" height="156" fill="{p['card']}" stroke="{p['line']}" stroke-width="2" />
  {"".join(cells)}
  <text x="280" y="156" text-anchor="middle" fill="{p['muted']}" font-family="{FONT_MONO}" font-size="12" font-weight="700" letter-spacing="1.1">RUN GITHUB ACTIONS TO GENERATE LIVE COBALT SNAKE</text>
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
        f'    <img alt="Selected works index" src="{raw_base}/works-light.svg" width="768" />\n'
        f'  </picture>\n'
        f'</a>'
        if len(works) == 1
        else f'<picture>\n  <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/works-dark.svg" />\n  <source media="(prefers-color-scheme: light)" srcset="{raw_base}/works-light.svg" />\n  <img alt="Selected works index" src="{raw_base}/works-light.svg" width="768" />\n</picture>'
    )

    return f'''<div align="center">

<!-- HERO GENGA SHEET (Auto light/dark) -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/header-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="{raw_base}/header-light.svg" />
  <img alt="{esc(cfg["display_name"])} banner" src="{raw_base}/header-light.svg" width="768" />
</picture>

<br/>

<!-- CHARACTER SPEC -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/about-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="{raw_base}/about-light.svg" />
  <img alt="Character spec sheet" src="{raw_base}/about-light.svg" width="768" />
</picture>

<br/>

<!-- CONTACT DUO PANELS (Desktop side-by-side at 380px each; mobile portrait auto-stacks at 100%) -->
<p>
  <a href="mailto:yuxxmyxx@gmail.com">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/contact-direct-dark.svg" />
      <source media="(prefers-color-scheme: light)" srcset="{raw_base}/contact-direct-light.svg" />
      <img alt="Direct Email yuxxmyxx@gmail.com" src="{raw_base}/contact-direct-light.svg" width="380" />
    </picture>
  </a>
  <a href="mailto:ilkeyou@muse.ai">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/contact-ai-dark.svg" />
      <source media="(prefers-color-scheme: light)" srcset="{raw_base}/contact-ai-light.svg" />
      <img alt="AI Assistant Email ilkeyou@muse.ai" src="{raw_base}/contact-ai-light.svg" width="380" />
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
  <img alt="GitHub stats" src="{raw_base}/stats-light.svg" width="768" />
</picture>

<br/>

### `TIMELINE // CONTRIBUTION SNAKE · 提交轨迹`

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="{snake_dark}" />
  <source media="(prefers-color-scheme: light)" srcset="{snake_light}" />
  <img alt="Contribution snake" src="{snake_light}" width="768" />
</picture>

<br/>

<!-- EASTER EGG / EPIGRAPH STACK -->
<a href="{esc(cfg["easter_egg"]["url"])}">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/easter-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="{raw_base}/easter-light.svg" />
    <img alt="Genga epigraph and status" src="{raw_base}/easter-light.svg" width="768" />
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
