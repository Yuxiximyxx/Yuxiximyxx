#!/usr/bin/env python3
"""Generate Liquid Glass GitHub Profile SVGs, data/profile-stats.json & README.md.

Design system aligned with muxiaole.top:
- Cool glass base + blue-cyan single accent (dual light/dark SVG sets)
- 560px portrait-first canvases with strict typography readability floors
- Self-drawn Liquid Glass Tech Stack capsules (zero shields.io)
- Real GitHub GraphQL telemetry + MagicCube latest release & stars sync
- Dual-end data source exported to data/profile-stats.json

Pure Python 3 standard library — zero external dependencies.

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
DATA_DIR = ROOT / "data"
STATS_JSON_PATH = DATA_DIR / "profile-stats.json"
README_PATH = ROOT / "README.md"

FONT_MONO = "ui-monospace, 'SF Mono', 'JetBrains Mono', SFMono-Regular, Menlo, Monaco, Consolas, monospace"
FONT_SANS = "ui-sans-serif, -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'PingFang SC', 'Hiragino Sans GB', 'MiSans', 'Microsoft YaHei', sans-serif"

MAIN_SVG_WIDTH = 560


def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def truncate(text: str, max_len: int) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"


def estimate_text_width(text: str, font_size: float, letter_spacing: float = 0.0) -> float:
    return sum((font_size * 1.02 if ord(c) > 127 else font_size * 0.60) + letter_spacing for c in text)


def wrap_svg_text(text: str, font_size: float, max_width: float) -> list[str]:
    """Wrap text into <= 2 readable lines for 560px portrait SVG canvases."""
    if estimate_text_width(text, font_size) <= max_width:
        return [text]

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

    best_idx = -1
    acc = 0.0
    for idx, ch in enumerate(text):
        acc += font_size * 1.02 if ord(ch) > 127 else font_size * 0.60
        if acc <= max_width:
            if ch in (" ", "·", "、", "，", "&", "/") or ord(ch) > 127:
                best_idx = idx + 1
        else:
            break
    if 0 < best_idx < len(text):
        first = text[:best_idx].rstrip(" ·")
        second = text[best_idx:].lstrip(" ·")
        if first and second:
            return [first, second]
    return [text]


def palette(mode: str, theme: dict) -> dict[str, str]:
    """Exact cool-glass + blue-cyan palette matching muxiaole.top."""
    if mode == "dark":
        accent = theme.get("dark_accent", "#38bdf8")
        accent_2 = theme.get("dark_accent_2", "#22d3ee")
        return {
            "bg_a": "#070d14",
            "bg_b": "#0c1623",
            "glass_fill": "#0e1824",
            "glass_opacity": "0.84",
            "sub_fill": "#132131",
            "sub_opacity": "0.78",
            "pill_fill": "#132131",
            "pill_opacity": "0.88",
            "pill_stroke": "#e0f2fe",
            "pill_stroke_opacity": "0.14",
            "text_1": "#ebf4fc",
            "text_2": "#95abc2",
            "text_3": "#7088a1",
            "accent": accent,
            "accent_2": accent_2,
            "accent_soft": accent,
            "accent_soft_opacity": "0.14",
            "accent_border": accent,
            "accent_border_opacity": "0.34",
            "cta_text": "#061019",
            "rim_a": "#e0f2fe",
            "rim_a_opacity": "0.24",
            "rim_b": accent,
            "rim_b_opacity": "0.34",
            "rim_c": "#e0f2fe",
            "rim_c_opacity": "0.08",
            "specular": "#bae6fd",
            "specular_opacity": "0.18",
            "mesh_a": accent,
            "mesh_a_opacity": "0.18",
            "mesh_b": accent_2,
            "mesh_b_opacity": "0.12",
            "divider": "#e0f2fe",
            "divider_opacity": "0.10",
            "track_bg": "#162638",
            "lang_colors": [accent, accent_2, "#0284c7", "#64748b", "#475569"],
        }

    accent = theme.get("light_accent", "#0284c7")
    accent_2 = theme.get("light_accent_2", "#06b6d4")
    return {
        "bg_a": "#edf4f9",
        "bg_b": "#e4f0f9",
        "glass_fill": "#ffffff",
        "glass_opacity": "0.74",
        "sub_fill": "#e8f3fc",
        "sub_opacity": "0.62",
        "pill_fill": "#ffffff",
        "pill_opacity": "0.84",
        "pill_stroke": "#0b1523",
        "pill_stroke_opacity": "0.09",
        "text_1": "#0b1523",
        "text_2": "#3f5268",
        "text_3": "#5b7087",
        "accent": accent,
        "accent_2": accent_2,
        "accent_soft": accent,
        "accent_soft_opacity": "0.10",
        "accent_border": accent,
        "accent_border_opacity": "0.28",
        "cta_text": "#ffffff",
        "rim_a": "#ffffff",
        "rim_a_opacity": "0.95",
        "rim_b": "#38bdf8",
        "rim_b_opacity": "0.34",
        "rim_c": "#0b1523",
        "rim_c_opacity": "0.10",
        "specular": "#ffffff",
        "specular_opacity": "0.92",
        "mesh_a": "#0ea5e9",
        "mesh_a_opacity": "0.16",
        "mesh_b": "#06b6d4",
        "mesh_b_opacity": "0.13",
        "divider": "#0b1523",
        "divider_opacity": "0.08",
        "track_bg": "#dce9f4",
        "lang_colors": [accent, accent_2, "#38bdf8", "#64748b", "#94a3b8"],
    }


def glass_card_defs(uid: str, p: dict[str, str], w: int, h: int) -> str:
    return f'''  <defs>
    <clipPath id="clip-{uid}">
      <rect x="8" y="8" width="{w - 16}" height="{h - 16}" rx="24" />
    </clipPath>
    <linearGradient id="bg-{uid}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{p['bg_a']}" />
      <stop offset="100%" stop-color="{p['bg_b']}" />
    </linearGradient>
    <radialGradient id="mesh-a-{uid}" cx="14%" cy="12%" r="60%">
      <stop offset="0%" stop-color="{p['mesh_a']}" stop-opacity="{p['mesh_a_opacity']}" />
      <stop offset="100%" stop-color="{p['mesh_a']}" stop-opacity="0" />
    </radialGradient>
    <radialGradient id="mesh-b-{uid}" cx="88%" cy="86%" r="58%">
      <stop offset="0%" stop-color="{p['mesh_b']}" stop-opacity="{p['mesh_b_opacity']}" />
      <stop offset="100%" stop-color="{p['mesh_b']}" stop-opacity="0" />
    </radialGradient>
    <linearGradient id="rim-{uid}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{p['rim_a']}" stop-opacity="{p['rim_a_opacity']}" />
      <stop offset="36%" stop-color="{p['rim_b']}" stop-opacity="{p['rim_b_opacity']}" />
      <stop offset="100%" stop-color="{p['rim_c']}" stop-opacity="{p['rim_c_opacity']}" />
    </linearGradient>
    <linearGradient id="accent-grad-{uid}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{p['accent']}" />
      <stop offset="100%" stop-color="{p['accent_2']}" />
    </linearGradient>
    <linearGradient id="top-sheen-{uid}" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{p['specular']}" stop-opacity="{p['specular_opacity']}" />
      <stop offset="100%" stop-color="{p['specular']}" stop-opacity="0" />
    </linearGradient>
  </defs>'''


def glass_card_shell(uid: str, p: dict[str, str], w: int, h: int) -> str:
    cw, ch = w - 16, h - 16
    return f'''  <!-- Liquid Glass Card Base -->
  <g clip-path="url(#clip-{uid})">
    <rect x="8" y="8" width="{cw}" height="{ch}" rx="24" fill="url(#bg-{uid})" />
    <rect x="8" y="8" width="{cw}" height="{ch}" fill="url(#mesh-a-{uid})" />
    <rect x="8" y="8" width="{cw}" height="{ch}" fill="url(#mesh-b-{uid})" />
    <rect x="8" y="8" width="{cw}" height="{ch}" rx="24" fill="{p['glass_fill']}" fill-opacity="{p['glass_opacity']}" />
    <!-- Top specular glass highlight -->
    <rect x="9" y="9" width="{cw - 2}" height="52" rx="23" fill="url(#top-sheen-{uid})" opacity="0.55" />
    <line x1="34" y1="9.5" x2="{w - 34}" y2="9.5" stroke="{p['specular']}" stroke-opacity="{p['specular_opacity']}" stroke-width="1.2" />
  </g>
  <rect x="8" y="8" width="{cw}" height="{ch}" rx="24" fill="none" stroke="url(#rim-{uid})" stroke-width="1.4" />'''


def build_header_svg(cfg: dict, mode: str) -> str:
    """Block 1: Merged Hero + About Liquid Glass Card with muxiaole.top CTA."""
    p = palette(mode, cfg["theme"])
    uid = f"hero-{mode}"
    w = MAIN_SVG_WIDTH

    display = esc(cfg["display_name"])
    handle = esc(cfg["handle"])
    homepage_label = esc(cfg.get("homepage_label", "muxiaole.top"))
    about = cfg["about"]
    location = esc(about["location"])
    zh_lines = wrap_svg_text(cfg["tagline_zh"], 15.5, 412)
    extra_zh = (len(zh_lines) - 1) * 23

    focus_lines = wrap_svg_text(about["focus"], 14.5, 408)
    flow_lines = wrap_svg_text(about["workflow"], 14.5, 408)

    spec_y = 178 + extra_zh
    row1_h = 26 + (len(focus_lines) - 1) * 21
    row2_h = 26 + (len(flow_lines) - 1) * 21
    spec_h = 18 + row1_h + 14 + row2_h + 16
    cta_y = spec_y + spec_h + 18
    h = cta_y + 42 + 22

    zh_svg = "".join(
        f'<text x="30" y="{152 + i * 23}" fill="{p["text_2"]}" font-family="{FONT_SANS}" font-size="15.5" font-weight="500">{esc(line)}</text>'
        for i, line in enumerate(zh_lines)
    )

    focus_svg = "".join(
        f'<text x="108" y="{spec_y + 30 + i * 21}" fill="{p["text_1"]}" font-family="{FONT_SANS}" font-size="14.5" font-weight="600">{esc(line)}</text>'
        for i, line in enumerate(focus_lines)
    )
    div_y = spec_y + 18 + row1_h + 5
    flow_y = div_y + 24
    flow_svg = "".join(
        f'<text x="108" y="{flow_y + i * 21}" fill="{p["text_1"]}" font-family="{FONT_SANS}" font-size="14.5" font-weight="600">{esc(line)}</text>'
        for i, line in enumerate(flow_lines)
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{display} ({handle}) — {homepage_label}">
{glass_card_defs(uid, p, w, h)}
{glass_card_shell(uid, p, w, h)}

  <!-- Top Bar: Brand Pill & UTC+8 Pill -->
  <g transform="translate(30, 28)">
    <rect width="152" height="28" rx="14" fill="{p['pill_fill']}" fill-opacity="{p['pill_opacity']}" stroke="{p['pill_stroke']}" stroke-opacity="{p['pill_stroke_opacity']}" stroke-width="1" />
    <circle cx="16" cy="14" r="4.2" fill="url(#accent-grad-{uid})" />
    <circle cx="16" cy="14" r="7.5" fill="{p['accent']}" fill-opacity="0.16" />
    <text x="30" y="18.5" fill="{p['text_1']}" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" letter-spacing="0.4">{homepage_label}</text>
  </g>

  <g transform="translate(442, 28)">
    <rect width="88" height="28" rx="14" fill="{p['accent_soft']}" fill-opacity="{p['accent_soft_opacity']}" stroke="{p['accent_border']}" stroke-opacity="{p['accent_border_opacity']}" stroke-width="1" />
    <text x="44" y="18.5" text-anchor="middle" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" letter-spacing="0.6">{location}</text>
  </g>

  <!-- Right Liquid Glass Emblem ("M" Prism matching muxiaole.top favicon) -->
  <g transform="translate(464, 78)">
    <rect width="66" height="66" rx="20" fill="url(#accent-grad-{uid})" />
    <circle cx="22" cy="18" r="14" fill="#ffffff" fill-opacity="0.24" />
    <rect x="0.7" y="0.7" width="64.6" height="64.6" rx="19.3" fill="none" stroke="#ffffff" stroke-opacity="0.42" stroke-width="1.2" />
    <path d="M18 45V21h4.8l10.2 14.2L43.2 21H48v24h-4.8V30.4L34.2 42.5h-2.4L22.8 30.4V45H18z" fill="#ffffff" />
  </g>

  <!-- Hero Identity -->
  <text x="30" y="116" fill="{p['text_1']}" font-family="{FONT_SANS}" font-size="40" font-weight="800" letter-spacing="1.5">{display}</text>
  <text x="168" y="114" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="15.5" font-weight="700">{handle}</text>
  {zh_svg}

  <!-- Merged About Spec Sub-Card -->
  <rect x="30" y="{spec_y}" width="500" height="{spec_h}" rx="16" fill="{p['sub_fill']}" fill-opacity="{p['sub_opacity']}" stroke="{p['pill_stroke']}" stroke-opacity="{p['pill_stroke_opacity']}" stroke-width="1" />
  <text x="46" y="{spec_y + 30}" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="12.5" font-weight="800" letter-spacing="1">FOCUS</text>
  {focus_svg}
  <line x1="46" y1="{div_y}" x2="514" y2="{div_y}" stroke="{p['divider']}" stroke-opacity="{p['divider_opacity']}" stroke-width="1" />
  <text x="46" y="{flow_y}" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="12.5" font-weight="800" letter-spacing="1">FLOW</text>
  {flow_svg}

  <!-- Bottom Homepage 引流 Strip -->
  <text x="32" y="{cta_y + 24}" fill="{p['text_3']}" font-family="{FONT_SANS}" font-size="13.5" font-weight="500">GitHub 开源名片 · 完整体验与彩蛋请往主页</text>
  <g transform="translate(384, {cta_y + 2})">
    <rect width="146" height="34" rx="17" fill="url(#accent-grad-{uid})" />
    <rect x="0.7" y="0.7" width="144.6" height="32.6" rx="16.3" fill="none" stroke="#ffffff" stroke-opacity="0.32" stroke-width="1" />
    <text x="73" y="22" text-anchor="middle" fill="{p['cta_text']}" font-family="{FONT_MONO}" font-size="13.5" font-weight="800" letter-spacing="0.4">{homepage_label} ↗</text>
  </g>
</svg>
'''


def build_works_svg(cfg: dict, repos_data: dict, mode: str) -> str:
    """Block 2: Flagship Project Card (MagicCube) synced with latest Release & Stars."""
    p = palette(mode, cfg["theme"])
    uid = f"works-{mode}"
    w_svg = MAIN_SVG_WIDTH

    work = cfg["featured_works"][0]
    repo_key = work.get("repo", "MagicCube")
    live_repo = repos_data.get(repo_key, {})

    version = live_repo.get("version") or work.get("fallback_version") or "Release"
    stars_val = live_repo.get("stars")
    if stars_val is None:
        stars_val = work.get("fallback_stars")
    stars_label = f"★ {stars_val}" if isinstance(stars_val, int) else "★ LIVE"

    name = esc(work["name"])
    subtitle = esc(work.get("subtitle", ""))
    desc_lines = wrap_svg_text(work["desc"], 14.5, 500)
    tag = esc(work["tag"])
    highlights = work.get("highlights", [])

    # Right-aligned live Release & Stars pills
    ver_w = max(72, int(round(estimate_text_width(str(version), 12.5))) + 24)
    star_w = max(68, int(round(estimate_text_width(stars_label, 12.5))) + 24)
    star_x = 530 - star_w
    ver_x = star_x - 8 - ver_w

    # Description & highlights layout
    desc_y = 166
    desc_svg = "".join(
        f'<text x="30" y="{desc_y + i * 22}" fill="{p["text_2"]}" font-family="{FONT_SANS}" font-size="14.5" font-weight="500">{esc(line)}</text>'
        for i, line in enumerate(desc_lines)
    )
    pills_start_y = desc_y + (len(desc_lines) - 1) * 22 + 20

    pills_svg = []
    px, py = 30, pills_start_y
    max_x = 530
    for idx, item in enumerate(highlights[:6]):
        pw = int(round(estimate_text_width(item, 13.5))) + 26
        if px + pw > max_x and px > 30:
            px = 30
            py += 38
        is_primary = idx == 0
        if is_primary:
            pills_svg.append(
                f'<rect x="{px}" y="{py}" width="{pw}" height="30" rx="15" fill="{p["accent_soft"]}" fill-opacity="{p["accent_soft_opacity"]}" stroke="{p["accent_border"]}" stroke-opacity="{p["accent_border_opacity"]}" stroke-width="1" />'
                f'<text x="{px + pw / 2:.1f}" y="{py + 19.5}" text-anchor="middle" fill="{p["accent"]}" font-family="{FONT_MONO}" font-size="13" font-weight="800">{esc(item)}</text>'
            )
        else:
            pills_svg.append(
                f'<rect x="{px}" y="{py}" width="{pw}" height="30" rx="15" fill="{p["pill_fill"]}" fill-opacity="{p["pill_opacity"]}" stroke="{p["pill_stroke"]}" stroke-opacity="{p["pill_stroke_opacity"]}" stroke-width="1" />'
                f'<text x="{px + pw / 2:.1f}" y="{py + 19.5}" text-anchor="middle" fill="{p["text_1"]}" font-family="{FONT_SANS}" font-size="13.5" font-weight="600">{esc(item)}</text>'
            )
        px += pw + 8

    footer_div_y = py + 30 + 18
    footer_text_y = footer_div_y + 26
    h_svg = footer_text_y + 24

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w_svg}" height="{h_svg}" viewBox="0 0 {w_svg} {h_svg}" role="img" aria-label="Selected Work — {name} {esc(version)} {esc(stars_label)}">
{glass_card_defs(uid, p, w_svg, h_svg)}
{glass_card_shell(uid, p, w_svg, h_svg)}

  <!-- Top Bar: Section Title + Synced Release & Stars Pills -->
  <text x="30" y="46" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="13" font-weight="800" letter-spacing="1">01 · SELECTED WORK · 代表项目</text>

  <g transform="translate({ver_x}, 27)">
    <rect width="{ver_w}" height="26" rx="13" fill="{p['accent_soft']}" fill-opacity="{p['accent_soft_opacity']}" stroke="{p['accent_border']}" stroke-opacity="{p['accent_border_opacity']}" stroke-width="1" />
    <text x="{ver_w / 2:.1f}" y="17.5" text-anchor="middle" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="12.5" font-weight="800">{esc(version)}</text>
  </g>
  <g transform="translate({star_x}, 27)">
    <rect width="{star_w}" height="26" rx="13" fill="{p['pill_fill']}" fill-opacity="{p['pill_opacity']}" stroke="{p['pill_stroke']}" stroke-opacity="{p['pill_stroke_opacity']}" stroke-width="1" />
    <text x="{star_w / 2:.1f}" y="17.5" text-anchor="middle" fill="{p['text_1']}" font-family="{FONT_MONO}" font-size="12.5" font-weight="700">{esc(stars_label)}</text>
  </g>

  <!-- Cube Liquid Glass Emblem -->
  <g transform="translate(30, 70)">
    <rect width="68" height="68" rx="18" fill="{p['sub_fill']}" fill-opacity="{p['sub_opacity']}" stroke="{p['accent_border']}" stroke-opacity="{p['accent_border_opacity']}" stroke-width="1.2" />
    <g transform="translate(34, 34)" fill="none" stroke="url(#accent-grad-{uid})" stroke-width="2" stroke-linejoin="round">
      <polygon points="0,-21 19,-10.5 19,10.5 0,21 -19,10.5 -19,-10.5" fill="{p['accent']}" fill-opacity="0.10" />
      <line x1="0" y1="0" x2="0" y2="21" />
      <line x1="0" y1="0" x2="19" y2="-10.5" />
      <line x1="0" y1="0" x2="-19" y2="-10.5" />
      <circle cx="0" cy="0" r="3.8" fill="{p['accent']}" stroke="none" />
    </g>
  </g>

  <!-- Title & Subtitle -->
  <text x="114" y="100" fill="{p['text_1']}" font-family="{FONT_SANS}" font-size="25" font-weight="800">{name}</text>
  <text x="114" y="128" fill="{p['text_2']}" font-family="{FONT_SANS}" font-size="15.5" font-weight="600">{subtitle}</text>

  <!-- Full-Width Description -->
  {desc_svg}

  <!-- Highlights Glass Capsules -->
  {"".join(pills_svg)}

  <!-- Bottom Meta Strip -->
  <line x1="30" y1="{footer_div_y}" x2="530" y2="{footer_div_y}" stroke="{p['divider']}" stroke-opacity="{p['divider_opacity']}" stroke-width="1" />
  <text x="30" y="{footer_text_y}" fill="{p['text_3']}" font-family="{FONT_MONO}" font-size="13" font-weight="700">{tag}</text>
  <text x="530" y="{footer_text_y}" text-anchor="end" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="13" font-weight="700">GitHub Repo &amp; Releases ↗</text>
</svg>
'''


def build_tech_svg(cfg: dict, mode: str) -> str:
    """Block 3: Self-drawn Liquid Glass Tech Stack Capsules (zero shields.io)."""
    p = palette(mode, cfg["theme"])
    uid = f"tech-{mode}"
    w_svg = MAIN_SVG_WIDTH

    items = cfg.get("tech_stack", [])
    dot_colors = {
        "lang": p["accent"],
        "ui": p["accent_2"],
        "system": p["accent"],
        "ops": p["text_2"],
    }

    pills = []
    px, py = 30, 68
    max_x = 530
    pill_h = 36
    gap_x = 10
    gap_y = 11

    for item in items:
        label = item["name"]
        cat = item.get("category", "lang")
        dot = dot_colors.get(cat, p["accent"])
        pw = int(round(estimate_text_width(label, 14.5))) + 42
        if px + pw > max_x and px > 30:
            px = 30
            py += pill_h + gap_y

        pills.append(
            f'<g transform="translate({px}, {py})">'
            f'<rect width="{pw}" height="{pill_h}" rx="18" fill="{p["pill_fill"]}" fill-opacity="{p["pill_opacity"]}" stroke="{p["pill_stroke"]}" stroke-opacity="{p["pill_stroke_opacity"]}" stroke-width="1.1" />'
            f'<line x1="16" y1="1" x2="{pw - 16}" y2="1" stroke="{p["specular"]}" stroke-opacity="{p["specular_opacity"]}" stroke-width="0.9" />'
            f'<circle cx="17" cy="18" r="4.2" fill="{dot}" />'
            f'<circle cx="17" cy="18" r="7.5" fill="{dot}" fill-opacity="0.16" />'
            f'<text x="30" y="23" fill="{p["text_1"]}" font-family="{FONT_SANS}" font-size="14.5" font-weight="600">{esc(label)}</text>'
            f'</g>'
        )
        px += pw + gap_x

    h_svg = py + pill_h + 28

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w_svg}" height="{h_svg}" viewBox="0 0 {w_svg} {h_svg}" role="img" aria-label="Tech Stack">
{glass_card_defs(uid, p, w_svg, h_svg)}
{glass_card_shell(uid, p, w_svg, h_svg)}

  <text x="30" y="46" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="13" font-weight="800" letter-spacing="1">02 · TECH STACK · 技术栈</text>
  <text x="530" y="46" text-anchor="end" fill="{p['text_3']}" font-family="{FONT_MONO}" font-size="12.5" font-weight="700">ANDROID · KMP · CI</text>

  {"".join(pills)}
</svg>
'''


def build_stats_svg(cfg: dict, stats: dict, mode: str, source_label: str) -> str:
    """Block 4a: Self-drawn Liquid Glass Stats Card (GraphQL real data)."""
    p = palette(mode, cfg["theme"])
    uid = f"stats-{mode}"
    w_svg = MAIN_SVG_WIDTH

    metrics = [
        ("STARS", stats["stars"]),
        ("COMMITS · 1Y", stats["commits_year"]),
        ("PUBLIC REPOS", stats["public_repos"]),
        ("FOLLOWERS", stats["followers"]),
    ]

    tiles_svg = []
    tile_w = 242
    tile_h = 82
    for idx, (label, val) in enumerate(metrics):
        col = idx % 2
        row = idx // 2
        tx = 30 + col * (tile_w + 16)
        ty = 66 + row * (tile_h + 12)
        val_str = str(val)
        font_size = 26 if len(val_str) > 5 else 30
        tiles_svg.append(f'''
  <g transform="translate({tx}, {ty})">
    <rect width="{tile_w}" height="{tile_h}" rx="16" fill="{p['sub_fill']}" fill-opacity="{p['sub_opacity']}" stroke="{p['pill_stroke']}" stroke-opacity="{p['pill_stroke_opacity']}" stroke-width="1" />
    <text x="16" y="27" fill="{p['text_3']}" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" letter-spacing="0.9">{label}</text>
    <text x="16" y="64" fill="{p['text_1']}" font-family="{FONT_MONO}" font-size="{font_size}" font-weight="800">{esc(val_str)}</text>
    <rect x="{tile_w - 42}" y="22" width="26" height="4" rx="2" fill="url(#accent-grad-{uid})" />
  </g>''')

    langs = stats["languages"][:5]
    bar_x = 30
    bar_w = 500
    bar_y = 282
    lang_colors = p["lang_colors"]

    bar_segments = []
    legend_svg = []
    cur_x = bar_x
    total = sum(item["pct"] for item in langs) or 100
    for i, item in enumerate(langs):
        seg_w = max(8, round((item["pct"] / total) * bar_w))
        if i == len(langs) - 1:
            seg_w = max(8, (bar_x + bar_w) - cur_x)
        color = lang_colors[i % len(lang_colors)]
        bar_segments.append(f'<rect x="{cur_x}" y="{bar_y}" width="{seg_w}" height="12" fill="{color}" />')
        cur_x += seg_w

        lx = 30 if i % 2 == 0 else 288
        ly = 320 + (i // 2) * 28
        legend_svg.append(f'<circle cx="{lx + 6}" cy="{ly - 5}" r="5" fill="{color}" />')
        legend_svg.append(
            f'<text x="{lx + 18}" y="{ly}" fill="{p["text_1"]}" font-family="{FONT_MONO}" font-size="14.5" font-weight="700">{esc(item["name"])} <tspan fill="{p["text_3"]}" font-weight="600">{item["pct"]}%</tspan></text>'
        )

    legend_rows = (len(langs) + 1) // 2
    h_svg = 302 + legend_rows * 28 + 22

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w_svg}" height="{h_svg}" viewBox="0 0 {w_svg} {h_svg}" role="img" aria-label="GitHub Stats">
{glass_card_defs(uid, p, w_svg, h_svg)}
  <defs>
    <clipPath id="bar-clip-{uid}">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="12" rx="6" />
    </clipPath>
  </defs>
{glass_card_shell(uid, p, w_svg, h_svg)}

  <text x="30" y="46" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="13" font-weight="800" letter-spacing="1">03 · GITHUB STATS · 开源数据</text>
  <text x="530" y="46" text-anchor="end" fill="{p['text_3']}" font-family="{FONT_MONO}" font-size="12.5" font-weight="700">{esc(source_label)}</text>

  {"".join(tiles_svg)}

  <text x="30" y="268" fill="{p['text_3']}" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" letter-spacing="0.9">TOP LANGUAGES · 语言占比</text>
  <g clip-path="url(#bar-clip-{uid})">
    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="12" fill="{p['track_bg']}" />
    {"".join(bar_segments)}
  </g>
  {"".join(legend_svg)}
</svg>
'''


def build_snake_placeholder_svg(cfg: dict, mode: str) -> str:
    """Block 4b Fallback: Blue-Cyan Liquid Glass Contribution Snake Preview."""
    p = palette(mode, cfg["theme"])
    uid = f"snake-{mode}"
    w_svg, h_svg = MAIN_SVG_WIDTH, 168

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
                fill = p["accent_2"]
            elif (c * 5 + r * 3) % 7 == 0:
                fill = p["lang_colors"][2]
            else:
                fill = p["track_bg"]
            cells.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3.5" fill="{fill}" />')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w_svg}" height="{h_svg}" viewBox="0 0 {w_svg} {h_svg}" role="img" aria-label="Contribution Snake Preview">
{glass_card_defs(uid, p, w_svg, h_svg)}
{glass_card_shell(uid, p, w_svg, h_svg)}
  {"".join(cells)}
  <text x="280" y="148" text-anchor="middle" fill="{p['text_3']}" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" letter-spacing="0.8">RUN GITHUB ACTIONS TO GENERATE LIVE BLUE-CYAN SNAKE</text>
</svg>
'''


def build_contact_card_svg(
    cfg: dict,
    mode: str,
    card_id: str,
    header_label: str,
    tag_right: str,
    email: str,
    subtitle: str,
    cta_label: str,
    accent_cta: bool = False,
) -> str:
    """Block 5: Stacked 560px Liquid Glass Contact Card."""
    p = palette(mode, cfg["theme"])
    uid = f"contact-{card_id}-{mode}"
    w, h = MAIN_SVG_WIDTH, 134

    if accent_cta:
        cta_rect = f'<rect width="128" height="34" rx="17" fill="url(#accent-grad-{uid})" />'
        cta_text_fill = p["cta_text"]
    else:
        cta_rect = (
            f'<rect width="128" height="34" rx="17" fill="{p["accent_soft"]}" fill-opacity="{p["accent_soft_opacity"]}" '
            f'stroke="{p["accent_border"]}" stroke-opacity="{p["accent_border_opacity"]}" stroke-width="1.1" />'
        )
        cta_text_fill = p["accent"]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(header_label)} — {esc(email)}">
{glass_card_defs(uid, p, w, h)}
{glass_card_shell(uid, p, w, h)}

  <text x="30" y="42" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="13" font-weight="800" letter-spacing="0.9">{esc(header_label)}</text>
  <g transform="translate(486, 24)">
    <rect width="44" height="24" rx="12" fill="{p['pill_fill']}" fill-opacity="{p['pill_opacity']}" stroke="{p['pill_stroke']}" stroke-opacity="{p['pill_stroke_opacity']}" stroke-width="1" />
    <text x="22" y="16" text-anchor="middle" fill="{p['text_3']}" font-family="{FONT_MONO}" font-size="12" font-weight="800">{esc(tag_right)}</text>
  </g>

  <text x="30" y="80" fill="{p['text_1']}" font-family="{FONT_MONO}" font-size="22" font-weight="800" letter-spacing="0.2">{esc(email)}</text>
  <text x="30" y="106" fill="{p['text_2']}" font-family="{FONT_SANS}" font-size="14.5" font-weight="500">{esc(subtitle)}</text>

  <g transform="translate(402, 58)">
    {cta_rect}
    <text x="64" y="21.5" text-anchor="middle" fill="{cta_text_fill}" font-family="{FONT_MONO}" font-size="13" font-weight="800" letter-spacing="0.4">{esc(cta_label)}</text>
  </g>
</svg>
'''


def build_footer_svg(cfg: dict, mode: str) -> str:
    """Block 6: A Tale of Two Cities Epigraph + muxiaole.top Tail CTA Card."""
    p = palette(mode, cfg["theme"])
    uid = f"footer-{mode}"
    w_svg = MAIN_SVG_WIDTH

    qf = cfg["quote_featured"]
    q_zh = esc(qf["zh"])
    q_en_raw = qf["en"]
    q_author = esc(qf["author"])

    en_lines = wrap_svg_text(q_en_raw, 14.0, 500)
    en_svg = "".join(
        f'<text x="30" y="{104 + i * 21}" fill="{p["text_2"]}" font-family="{FONT_MONO}" font-size="14" font-style="italic">{esc(line)}</text>'
        for i, line in enumerate(en_lines)
    )
    author_y = 104 + (len(en_lines) - 1) * 21 + 26
    div_y = author_y + 20

    cta = cfg["footer_cta"]
    cta_box_y = div_y + 18
    cta_box_h = 84
    h_svg = cta_box_y + cta_box_h + 24

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w_svg}" height="{h_svg}" viewBox="0 0 {w_svg} {h_svg}" role="img" aria-label="双城记语录与 muxiaole.top 主页入口">
{glass_card_defs(uid, p, w_svg, h_svg)}
{glass_card_shell(uid, p, w_svg, h_svg)}

  <!-- Upper Zone: A Tale of Two Cities Epigraph -->
  <text x="30" y="44" fill="{p['accent']}" font-family="{FONT_MONO}" font-size="13" font-weight="800" letter-spacing="1">EPIGRAPH · 双城记</text>
  <text x="30" y="78" fill="{p['text_1']}" font-family="{FONT_SANS}" font-size="20" font-weight="700">“{q_zh}”</text>
  {en_svg}
  <text x="30" y="{author_y}" fill="{p['text_3']}" font-family="{FONT_SANS}" font-size="14" font-weight="600">— {q_author}</text>

  <line x1="30" y1="{div_y}" x2="530" y2="{div_y}" stroke="{p['divider']}" stroke-opacity="{p['divider_opacity']}" stroke-width="1" />

  <!-- Lower Zone: muxiaole.top Deep Experience Tail Card -->
  <g transform="translate(30, {cta_box_y})">
    <rect width="500" height="{cta_box_h}" rx="18" fill="{p['sub_fill']}" fill-opacity="{p['sub_opacity']}" stroke="{p['accent_border']}" stroke-opacity="{p['accent_border_opacity']}" stroke-width="1.1" />
    <text x="18" y="34" fill="{p['text_1']}" font-family="{FONT_SANS}" font-size="17" font-weight="800">{esc(cta['title'])}</text>
    <text x="18" y="60" fill="{p['text_2']}" font-family="{FONT_SANS}" font-size="13.5" font-weight="500">{esc(cta['subtitle'])}</text>
    <g transform="translate(342, 23)">
      <rect width="142" height="38" rx="19" fill="url(#accent-grad-{uid})" />
      <rect x="0.7" y="0.7" width="140.6" height="36.6" rx="18.3" fill="none" stroke="#ffffff" stroke-opacity="0.34" stroke-width="1" />
      <text x="71" y="24" text-anchor="middle" fill="{p['cta_text']}" font-family="{FONT_MONO}" font-size="13.5" font-weight="800" letter-spacing="0.4">{esc(cta['button'])}</text>
    </g>
  </g>
</svg>
'''


def fetch_github_graphql(username: str, tracked_repos: list[str], token: str) -> dict | None:
    """Fetch real GitHub telemetry, byte-weighted languages & repo releases via GraphQL."""
    query = """
    query($login: String!) {
      user(login: $login) {
        followers { totalCount }
        allPublicRepos: repositories(privacy: PUBLIC, ownerAffiliations: OWNER) {
          totalCount
        }
        repositories(
          first: 100,
          ownerAffiliations: OWNER,
          isFork: false,
          privacy: PUBLIC,
          orderBy: { field: UPDATED_AT, direction: DESC }
        ) {
          nodes {
            name
            stargazerCount
            pushedAt
            url
            latestRelease {
              tagName
              url
              publishedAt
            }
            languages(first: 10, orderBy: { field: SIZE, direction: DESC }) {
              edges {
                size
                node { name }
              }
            }
          }
        }
        contributionsCollection {
          totalCommitContributions
          restrictedContributionsCount
          contributionCalendar {
            totalContributions
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "muxiaole-github-profile-generator",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        if body.get("errors"):
            print(f"[warn] GraphQL returned errors: {body['errors']}")
            return None
        user = (body.get("data") or {}).get("user")
        if not user:
            return None

        nodes = (user.get("repositories") or {}).get("nodes") or []
        stars = sum(int(n.get("stargazerCount") or 0) for n in nodes)

        lang_bytes: dict[str, int] = {}
        repos_map: dict[str, dict] = {}
        tracked_set = set(tracked_repos)

        for n in nodes:
            rname = n.get("name") or ""
            for edge in (n.get("languages") or {}).get("edges") or []:
                lname = (edge.get("node") or {}).get("name")
                lsize = int(edge.get("size") or 0)
                if lname and lsize > 0:
                    lang_bytes[lname] = lang_bytes.get(lname, 0) + lsize

            if rname in tracked_set:
                rel = n.get("latestRelease") or {}
                repos_map[rname] = {
                    "stars": int(n.get("stargazerCount") or 0),
                    "version": rel.get("tagName"),
                    "url": n.get("url") or f"https://github.com/{username}/{rname}",
                    "release_url": rel.get("url") or f"https://github.com/{username}/{rname}/releases",
                    "pushed_at": n.get("pushedAt"),
                }

        total_bytes = sum(lang_bytes.values()) or 1
        top_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:5]
        languages = [
            {"name": name, "pct": max(1, round(size / total_bytes * 100))}
            for name, size in top_langs
        ]
        if not languages:
            languages = [{"name": "Kotlin", "pct": 100}]

        cc = user.get("contributionsCollection") or {}
        commits_year = int(cc.get("totalCommitContributions") or 0) + int(cc.get("restrictedContributionsCount") or 0)
        if commits_year == 0:
            commits_year = int((cc.get("contributionCalendar") or {}).get("totalContributions") or 0)

        return {
            "source": "graphql",
            "stats": {
                "public_repos": int((user.get("allPublicRepos") or {}).get("totalCount") or len(nodes)),
                "followers": int((user.get("followers") or {}).get("totalCount") or 0),
                "stars": stars,
                "commits_year": commits_year,
                "languages": languages,
            },
            "repos": repos_map,
        }
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as exc:
        print(f"[warn] GraphQL fetch failed ({exc}); falling back to REST.")
        return None


def fetch_github_rest(username: str, tracked_repos: list[str], token: str | None) -> dict | None:
    """Fallback REST API fetcher when no GraphQL token is available."""
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "muxiaole-github-profile-generator",
    }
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
        repos_map: dict[str, dict] = {}
        tracked_set = set(tracked_repos)

        for r in repos:
            if r.get("fork"):
                continue
            lang = r.get("language")
            if lang:
                lang_counts[lang] = lang_counts.get(lang, 0) + 1
            rname = r.get("name") or ""
            if rname in tracked_set:
                version = None
                release_url = f"https://github.com/{username}/{rname}/releases"
                try:
                    rel = get_json(
                        f"https://api.github.com/repos/{urllib.parse.quote(username)}/{urllib.parse.quote(rname)}/releases/latest"
                    )
                    version = rel.get("tag_name")
                    release_url = rel.get("html_url") or release_url
                except Exception:
                    pass
                repos_map[rname] = {
                    "stars": int(r.get("stargazers_count", 0)),
                    "version": version,
                    "url": r.get("html_url") or f"https://github.com/{username}/{rname}",
                    "release_url": release_url,
                    "pushed_at": r.get("pushed_at"),
                }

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
            "source": "rest",
            "stats": {
                "public_repos": int(user.get("public_repos", 0)),
                "followers": int(user.get("followers", 0)),
                "stars": stars,
                "commits_year": commits_est if commits_est > 0 else "LIVE",
                "languages": languages,
            },
            "repos": repos_map,
        }
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as exc:
        print(f"[warn] GitHub REST fetch failed ({exc}); using fallback data.")
        return None


def fetch_github_data(username: str, tracked_repos: list[str]) -> dict | None:
    if not username or username == "your-username":
        return None
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        gql = fetch_github_graphql(username, tracked_repos, token)
        if gql is not None:
            return gql
    return fetch_github_rest(username, tracked_repos, token)


def load_existing_stats_json() -> dict | None:
    if not STATS_JSON_PATH.exists():
        return None
    try:
        return json.loads(STATS_JSON_PATH.read_text(encoding="utf-8"))
    except Exception:
        return None


def build_readme(cfg: dict, has_live_snake: bool) -> str:
    """Build concise 6-block README with dark/light <picture> switching and zero shields.io."""
    username = cfg["username"]
    raw_base = f"https://raw.githubusercontent.com/{username}/{username}/main/assets"
    homepage_url = esc(cfg.get("homepage_url", "https://muxiaole.top"))
    homepage_label = esc(cfg.get("homepage_label", "muxiaole.top"))

    snake_light = f"{raw_base}/snake-light.svg" if has_live_snake else f"{raw_base}/snake-placeholder-light.svg"
    snake_dark = f"{raw_base}/snake-dark.svg" if has_live_snake else f"{raw_base}/snake-placeholder-dark.svg"

    work = cfg["featured_works"][0]
    direct = cfg["contacts"]["direct"]
    ai = cfg["contacts"]["ai"]

    return f'''<div align="center">

<!-- 1. HERO FUSION CARD (Links to muxiaole.top) -->
<a href="{homepage_url}">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/header-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="{raw_base}/header-light.svg" />
    <img alt="{esc(cfg["display_name"])} — {homepage_label}" src="{raw_base}/header-light.svg" width="560" />
  </picture>
</a>

<br/><br/>

<!-- 2. SELECTED WORK (MagicCube synced with latest Release & Stars) -->
<a href="{esc(work["url"])}">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/works-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="{raw_base}/works-light.svg" />
    <img alt="{esc(work["name"])}" src="{raw_base}/works-light.svg" width="560" />
  </picture>
</a>

<br/><br/>

<!-- 3. TECH STACK (Self-drawn Liquid Glass Capsules, zero shields.io) -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/tech-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="{raw_base}/tech-light.svg" />
  <img alt="Tech Stack" src="{raw_base}/tech-light.svg" width="560" />
</picture>

<br/><br/>

<!-- 4. STATS + BLUE-CYAN SNAKE -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/stats-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="{raw_base}/stats-light.svg" />
  <img alt="GitHub Stats" src="{raw_base}/stats-light.svg" width="560" />
</picture>

<br/>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="{snake_dark}" />
  <source media="(prefers-color-scheme: light)" srcset="{snake_light}" />
  <img alt="Contribution Snake" src="{snake_light}" width="560" />
</picture>

<br/><br/>

<!-- 5. DUAL CONTACT CARDS (Stacked 560px portrait layout) -->
<a href="mailto:{esc(direct["email"])}">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/contact-direct-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="{raw_base}/contact-direct-light.svg" />
    <img alt="Direct Email {esc(direct["email"])}" src="{raw_base}/contact-direct-light.svg" width="560" />
  </picture>
</a>

<br/>

<a href="mailto:{esc(ai["email"])}">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/contact-ai-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="{raw_base}/contact-ai-light.svg" />
    <img alt="AI Assistant Email {esc(ai["email"])}" src="{raw_base}/contact-ai-light.svg" width="560" />
  </picture>
</a>

<br/><br/>

<!-- 6. A TALE OF TWO CITIES + HOMEPAGE CTA TAIL CARD -->
<a href="{homepage_url}">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="{raw_base}/footer-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="{raw_base}/footer-light.svg" />
    <img alt="双城记与 {homepage_label} 主页入口" src="{raw_base}/footer-light.svg" width="560" />
  </picture>
</a>

<br/><br/>

<sub>© {dt.date.today().year} {esc(cfg["display_name"])} · <a href="https://github.com/{esc(username)}">{esc(cfg["handle"])}</a> · <a href="{homepage_url}">{homepage_label}</a></sub>

</div>
'''


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Liquid Glass GitHub profile assets & stats JSON.")
    parser.add_argument("--fetch-github", action="store_true", help="Fetch live stats & releases from GitHub API.")
    args = parser.parse_args()

    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    now_utc = dt.datetime.now(dt.timezone.utc)
    today = now_utc.date().isoformat()
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    tracked_repos = cfg.get("tracked_repos", ["MagicCube"])
    existing = load_existing_stats_json() or {}

    stats = existing.get("stats") or cfg["stats_fallback"]
    repos_data = existing.get("repos") or {}
    source = existing.get("source") or "fallback"
    source_label = "SYNC ON ACTIONS"

    if args.fetch_github:
        live = fetch_github_data(cfg["username"], tracked_repos)
        if live is not None:
            stats = live["stats"]
            repos_data = live["repos"]
            source = live["source"]
            source_label = f"{source.upper()} · {today}"
    elif existing.get("date") and source in ("graphql", "rest"):
        source_label = f"{source.upper()} · {existing['date']}"

    # Ensure flagship fallback fields exist in repos_data for dual-end JSON consistency
    for work in cfg.get("featured_works", []):
        rname = work.get("repo")
        if rname and rname not in repos_data:
            repos_data[rname] = {
                "stars": work.get("fallback_stars"),
                "version": work.get("fallback_version"),
                "url": work.get("url"),
                "release_url": f"{work.get('url')}/releases",
                "pushed_at": None,
            }

    stats_export = {
        "schema_version": 1,
        "username": cfg["username"],
        "updated_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "date": today,
        "source": source,
        "stats": stats,
        "repos": repos_data,
    }
    STATS_JSON_PATH.write_text(json.dumps(stats_export, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    direct = cfg["contacts"]["direct"]
    ai = cfg["contacts"]["ai"]

    for mode in ("light", "dark"):
        (ASSETS_DIR / f"header-{mode}.svg").write_text(build_header_svg(cfg, mode), encoding="utf-8")
        (ASSETS_DIR / f"works-{mode}.svg").write_text(build_works_svg(cfg, repos_data, mode), encoding="utf-8")
        (ASSETS_DIR / f"tech-{mode}.svg").write_text(build_tech_svg(cfg, mode), encoding="utf-8")
        (ASSETS_DIR / f"stats-{mode}.svg").write_text(
            build_stats_svg(cfg, stats, mode, source_label), encoding="utf-8"
        )
        (ASSETS_DIR / f"snake-placeholder-{mode}.svg").write_text(
            build_snake_placeholder_svg(cfg, mode), encoding="utf-8"
        )
        (ASSETS_DIR / f"contact-direct-{mode}.svg").write_text(
            build_contact_card_svg(
                cfg,
                mode,
                card_id="direct",
                header_label=direct["label"],
                tag_right=direct["tag"],
                email=direct["email"],
                subtitle=direct["subtitle"],
                cta_label=direct["cta"],
                accent_cta=False,
            ),
            encoding="utf-8",
        )
        (ASSETS_DIR / f"contact-ai-{mode}.svg").write_text(
            build_contact_card_svg(
                cfg,
                mode,
                card_id="ai",
                header_label=ai["label"],
                tag_right=ai["tag"],
                email=ai["email"],
                subtitle=ai["subtitle"],
                cta_label=ai["cta"],
                accent_cta=True,
            ),
            encoding="utf-8",
        )
        (ASSETS_DIR / f"footer-{mode}.svg").write_text(build_footer_svg(cfg, mode), encoding="utf-8")

    has_live_snake = (ASSETS_DIR / "snake-light.svg").exists() and (ASSETS_DIR / "snake-dark.svg").exists()
    README_PATH.write_text(build_readme(cfg, has_live_snake=has_live_snake), encoding="utf-8")
    print(
        f"Generated Liquid Glass assets in {ASSETS_DIR}, exported {STATS_JSON_PATH}, "
        f"and updated {README_PATH} (source: {source_label})."
    )


if __name__ == "__main__":
    main()
