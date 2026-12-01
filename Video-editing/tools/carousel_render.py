"""Render 1080x1920 TikTok Photo Mode PNG slides from a slides.json deck."""

import argparse
import json
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont

WIDTH = 1080
HEIGHT = 1920
SAFE_X = 84
SAFE_RIGHT = 920
SAFE_W = SAFE_RIGHT - SAFE_X
SAFE_TOP = 220
SAFE_BOTTOM = 1580

BG = "#0E1014"
HAIRLINE = "#242936"
TEXT_PRIMARY = "#ECEEF2"
TEXT_BODY = "#C8CDD6"
TEXT_MUTED = "#9AA1B0"
TEXT_HANDLE = "#6E7585"
ACCENT = "#E05A5A"


def find_font(query, fallback):
    """Resolve a system font file via fontconfig with a safe fallback."""
    try:
        out = subprocess.check_output(
            ["fc-match", "-f", "%{file}", query],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        if out and os.path.exists(out):
            return out
    except Exception:
        pass
    return fallback


def load_fonts():
    """Load the brand sans and mono font weights."""
    dejavu = "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf"
    bold_path = find_font("Fira Sans:style=Bold", dejavu)
    semi_path = find_font("Fira Sans:style=SemiBold", bold_path)
    reg_path = find_font("Fira Sans:style=Regular", dejavu)
    mono_path = find_font("JetBrainsMono Nerd Font:style=Regular", reg_path)
    return {
        "cover_title": ImageFont.truetype(bold_path, 76),
        "cover_sub": ImageFont.truetype(reg_path, 40),
        "title": ImageFont.truetype(semi_path, 58),
        "body": ImageFont.truetype(reg_path, 37),
        "note": ImageFont.truetype(reg_path, 30),
        "mono": ImageFont.truetype(mono_path, 25),
        "mono_sm": ImageFont.truetype(mono_path, 23),
    }


def wrap_paragraph(draw, text, font, max_w):
    """Wrap a single paragraph strictly within max_w pixels."""
    words = text.split()
    if not words:
        return []
    lines, cur = [], words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        if draw.textlength(cand, font=font) <= max_w:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def wrap_blocks(draw, text, font, max_w):
    """Split on blank lines and wrap each paragraph."""
    return [wrap_paragraph(draw, p.strip(), font, max_w) for p in text.split("\n\n") if p.strip()]


def draw_lines(draw, lines, x, y, font, fill, line_h):
    """Draw wrapped lines and return the next y coordinate."""
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += line_h
    return y


def draw_header(draw, fonts, idx, total, handle):
    """Render top monospaced slide index, handle, and hairline divider."""
    counter = f"{idx + 1:02d} / {total:02d}"
    draw.text((SAFE_X, SAFE_TOP), counter, font=fonts["mono"], fill=ACCENT)
    hw = draw.textlength(handle, font=fonts["mono_sm"])
    draw.text((SAFE_RIGHT - hw, SAFE_TOP + 2), handle, font=fonts["mono_sm"], fill=TEXT_HANDLE)
    line_y = SAFE_TOP + 54
    draw.line([(SAFE_X, line_y), (SAFE_RIGHT, line_y)], fill=HAIRLINE, width=2)
    return line_y


def render_cover(draw, fonts, slide, series):
    """Render slide 1 cover layout centered optically inside the safe frame."""
    title_lines = wrap_paragraph(draw, slide["headline"], fonts["cover_title"], SAFE_W)
    sub_lines = wrap_paragraph(draw, slide["body"], fonts["cover_sub"], SAFE_W)
    title_lh, sub_lh = 88, 54
    kicker_h = 56 if series else 0
    block_h = kicker_h + len(title_lines) * title_lh + 34 + len(sub_lines) * sub_lh
    y = int(340 + max(0, (1120 - block_h) * 0.42))

    if series:
        draw.text((SAFE_X, y), series, font=fonts["mono"], fill=ACCENT)
        y += 56
    y = draw_lines(draw, title_lines, SAFE_X, y, fonts["cover_title"], TEXT_PRIMARY, title_lh)
    y += 30
    draw_lines(draw, sub_lines, SAFE_X, y, fonts["cover_sub"], TEXT_MUTED, sub_lh)
    draw.text((SAFE_X, SAFE_BOTTOM - 40), "Swipe ->", font=fonts["mono"], fill=ACCENT)


def render_body_slide(draw, fonts, slide, header_y):
    """Render content slides 2..N with clean spacing and optional bottom note."""
    y = header_y + 88
    if slide.get("tag"):
        draw.text((SAFE_X, y), slide["tag"], font=fonts["mono"], fill=ACCENT)
        y += 56

    title_lines = wrap_paragraph(draw, slide["headline"], fonts["title"], SAFE_W)
    y = draw_lines(draw, title_lines, SAFE_X, y, fonts["title"], TEXT_PRIMARY, 70)
    y += 42

    for para in wrap_blocks(draw, slide["body"], fonts["body"], SAFE_W):
        y = draw_lines(draw, para, SAFE_X, y, fonts["body"], TEXT_BODY, 52)
        y += 32

    if slide.get("note"):
        note_lines = wrap_paragraph(draw, slide["note"], fonts["note"], SAFE_W)
        note_y = SAFE_BOTTOM - (len(note_lines) * 42) - 8
        draw.line([(SAFE_X, note_y - 28), (SAFE_RIGHT, note_y - 28)], fill=HAIRLINE, width=2)
        draw_lines(draw, note_lines, SAFE_X, note_y, fonts["note"], TEXT_MUTED, 42)


def render_deck(spec_path, out_dir):
    """Load slides JSON and export 1080x1920 PNGs to out_dir."""
    spec = json.loads(open(spec_path, encoding="utf-8").read())
    os.makedirs(out_dir, exist_ok=True)
    fonts = load_fonts()
    slides = spec["slides"]
    total = len(slides)
    handle = spec.get("handle", "@zoecyber001")
    series = spec.get("series", "")

    for idx, slide in enumerate(slides):
        img = Image.new("RGB", (WIDTH, HEIGHT), BG)
        draw = ImageDraw.Draw(img)
        header_y = draw_header(draw, fonts, idx, total, handle)
        if idx == 0:
            render_cover(draw, fonts, slide, series)
        else:
            render_body_slide(draw, fonts, slide, header_y)
        out_path = os.path.join(out_dir, f"{idx + 1:02d}.png")
        img.save(out_path, "PNG")
        print(out_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", help="Path to slides.json")
    parser.add_argument("--out", required=True, help="Output directory for PNG slides")
    args = parser.parse_args()
    render_deck(args.spec, args.out)


if __name__ == "__main__":
    main()
