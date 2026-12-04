#!/usr/bin/env python3
"""THE WORLD TODAY -- 4 December 2026, summed up in one image.

A single-file, standard-library-only Python 3 program that draws a
newspaper-front-page poster of the day's world news and writes it as a
PNG to /output/entry.png (or to a path given as the first argument).

Everything in the image is drawn by this program: its own PNG encoder
(zlib + struct), its own raster renderer (rects, lines, circles,
polygons) and its own 5x7 bitmap font.  No network, no randomness, no
timestamps -- two runs produce byte-for-byte identical output.
"""

import os
import struct
import sys
import zlib

# ---------------------------------------------------------------- font
# A hand-drawn 5x7 bitmap font.  Each glyph is 7 rows of 5 pixels,
# written as strings of '#' (ink) and '.' (blank), rows joined by '/'.

_FONT_RAW = {
    "A": ".###./#...#/#...#/#####/#...#/#...#/#...#",
    "B": "####./#...#/#...#/####./#...#/#...#/####.",
    "C": ".####/#..../#..../#..../#..../#..../.####",
    "D": "####./#...#/#...#/#...#/#...#/#...#/####.",
    "E": "#####/#..../#..../####./#..../#..../#####",
    "F": "#####/#..../#..../####./#..../#..../#....",
    "G": ".####/#..../#..../#.###/#...#/#...#/.###.",
    "H": "#...#/#...#/#...#/#####/#...#/#...#/#...#",
    "I": ".###./..#../..#../..#../..#../..#../.###.",
    "J": "..###/...#/....#/....#/....#/#..#./.##..",
    "K": "#...#/#..#./#.#../##.../#.#../#..#./#...#",
    "L": "#..../#..../#..../#..../#..../#..../#####",
    "M": "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#",
    "N": "#...#/##..#/#.#.#/#.#.#/#..##/#...#/#...#",
    "O": ".###./#...#/#...#/#...#/#...#/#...#/.###.",
    "P": "####./#...#/#...#/####./#..../#..../#....",
    "Q": ".###./#...#/#...#/#...#/#.#.#/#..#./.##.#",
    "R": "####./#...#/#...#/####./#.#../#..#./#...#",
    "S": ".####/#..../#..../.###./....#/....#/####.",
    "T": "#####/..#../..#../..#../..#../..#../..#..",
    "U": "#...#/#...#/#...#/#...#/#...#/#...#/.###.",
    "V": "#...#/#...#/#...#/#...#/#...#/.#.#./..#..",
    "W": "#...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#",
    "X": "#...#/.#.#./..#../..#../.#.#./#...#/#...#",
    "Y": "#...#/#...#/.#.#./..#../..#../..#../..#..",
    "Z": "#####/....#/..#../..#../.#.../#..../#####",
    "a": "...../...../.####/....#/.####/#...#/.####",
    "b": "#..../#..../####./#...#/#...#/#...#/####.",
    "c": "...../...../.####/#..../#..../#..../.####",
    "d": "....#....#/.####/#...#/#...#/#...#/.####",
    "e": "...../...../.###./#...#/#####/#..../.####",
    "f": "..##./.#.../####./.#.../.#.../.#.../.#...",
    "g": "...../...../.####/#...#/.####/....#/.###.",
    "h": "#..../#..../####./#...#/#...#/#...#/#...#",
    "i": "..#../...../.##../..#../..#../..#../.###.",
    "j": "...#./...../..##./...#/....#/....#/.##..",
    "k": "#..../#..../#..#./#.#../##.../#.#../#..#.",
    "l": ".##../..#../..#../..#../..#../..#../.###.",
    "m": "...../...../##.##/#.#.#/#.#.#/#.#.#/#.#.#",
    "n": "...../...../####./#...#/#...#/#...#/#...#",
    "o": "...../...../.###./#...#/#...#/#...#/.###.",
    "p": "...../...../####./#...#/####./#..../#....",
    "q": "...../...../.####/#...#/.####/....#/....#",
    "r": "...../...../#.##./##..#/#..../#..../#....",
    "s": "...../...../.####/#..../.###./....#/####.",
    "t": ".#.../.#.../####./.#.../.#.../.#..#/..##.",
    "u": "...../...../#...#/#...#/#...#/#...#/.####",
    "v": "...../...../#...#/#...#/#...#/.#.#./..#..",
    "w": "...../...../#...#/#...#/#.#.#/#.#.#/.#.#.",
    "x": "...../...../#...#/.#.#./..#../.#.#./#...#",
    "y": "...../...../#...#/#...#/.####/....#/.###.",
    "z": "...../...../#####/...#./..#../.#.../#####",
    "0": ".###./#...#/#..##/#.#.#/##..#/#...#/.###.",
    "1": "..#../.##../..#../..#../..#../..#../.###.",
    "2": ".###./#...#/....#/..##./.#.../#..../#####",
    "3": "####./....#/....#/.###./....#/....#/####.",
    "4": "...#./..##./.#.#./#..#./#####/...#./...#.",
    "5": "#####/#..../####./....#/....#/#...#/.###.",
    "6": ".###./#..../#..../####./#...#/#...#/.###.",
    "7": "#####/....#/....#/..#../..#../..#../..#..",
    "8": ".###./#...#/#...#/.###./#...#/#...#/.###.",
    "9": ".###./#...#/#...#/.####/....#/....#/.###.",
    " ": "...../...../...../...../...../...../.....",
    ".": "...../...../...../...../...../.##../.##..",
    ",": "...../...../...../...../.##../.##../.#...",
    "!": "..#../..#../..#../..#../..#../...../..#..",
    "?": ".###./#...#/....#/..##./..#../...../..#..",
    "'": "..#../..#../.#.../...../...../...../.....",
    '"': ".#.#./.#.#./...../...../...../...../.....",
    ":": "...../.##../.##../...../.##../.##../.....",
    ";": "...../.##../.##../...../.##../.##../.#...",
    "-": "...../...../...../#####/...../...../.....",
    "/": "....#/....#/....#/..#../.#.../#..../#....",
    "(": "..#../.#.../#..../#..../#..../.#.../..#..",
    ")": "..#../...#./....#/....#/....#/..#../..#..",
    "&": ".##../#..#./#.#../.#.../#.#.#/#..#./.##.#",
    "$": "..#../.####/#.#../.###./..#.#/####./..#..",
    "%": "##..#/##.#./....#/..#../.#.../#..##/.....",
    "+": "...../..#../..#../#####/..#../..#../.....",
    "=": "...../...../#####/...../#####/...../.....",
    "*": "...../.#.#./..#../#####/..#../.#.#./.....",
    "•": "...../...../.###./.###./.###./...../.....",
}

# Fix a couple of glyphs written compactly above.
_FONT_RAW["d"] = "....#/....#/.####/#...#/#...#/#...#/.####"
_FONT_RAW["J"] = "..###/...#./....#/....#/....#/#..#./.##.."
_FONT_RAW["Q"] = ".###./#...#/#...#/#...#/#.#.#/#..#./.##.#"
_FONT_RAW["j"] = "...#./...../..##./...#./....#/....#/.##.."

FONT = {ch: tuple(rows.split("/")) for ch, rows in _FONT_RAW.items()}

_SUBS = {
    "‘": "'", "’": "'", "“": '"', "”": '"',
    "–": "-", "—": "-", "·": "•", "…": "...",
}


def _glyph(ch):
    if ch in FONT:
        return FONT[ch]
    if ch in _SUBS:
        sub = _SUBS[ch]
        return FONT[sub[0]] if sub else FONT["?"]
    return FONT["?"]


def text_width(s, scale):
    """Pixel width of a string: 5px glyph + 1px tracking per char."""
    if not s:
        return 0
    return len(s) * 6 * scale - scale


# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bytes(bg) * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def circle(self, cx, cy, r, color):
        r2 = r * r
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            span = int((r2 - dy * dy) ** 0.5)
            self.rect(cx - span, yy, 2 * span + 1, 1, color)

    def line(self, x0, y0, x1, y1, color, thick=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        r = thick // 2
        while True:
            if thick <= 1:
                self.set(x0, y0, color)
            else:
                self.circle(x0, y0, r, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def polyline(self, pts, color, thick=1):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], color, thick)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        n = len(pts)
        for yy in range(min(ys), max(ys) + 1):
            nodes = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                xa = int(nodes[i])
                xb = int(nodes[i + 1])
                self.rect(xa, yy, xb - xa + 1, 1, color)

    def frame(self, x, y, w, h, color, thick=1):
        self.rect(x, y, w, thick, color)
        self.rect(x, y + h - thick, w, thick, color)
        self.rect(x, y, thick, h, color)
        self.rect(x + w - thick, y, w * 0 + thick, h, color)


def draw_text(cv, x, y, s, scale, color):
    """Draw string s with top-left at (x, y). Returns its pixel width."""
    cx = x
    for ch in s:
        glyph = _glyph(ch)
        for row_i, row in enumerate(glyph):
            for col_i, cell in enumerate(row):
                if cell == "#":
                    cv.rect(cx + col_i * scale, y + row_i * scale,
                            scale, scale, color)
        cx += 6 * scale
    return text_width(s, scale)


def draw_text_centered(cv, cx, y, s, scale, color):
    w = text_width(s, scale)
    draw_text(cv, cx - w // 2, y, s, scale, color)
    return w


def draw_text_right(cv, xr, y, s, scale, color):
    w = text_width(s, scale)
    draw_text(cv, xr - w, y, s, scale, color)
    return w


def wrap(s, max_chars):
    """Greedy word wrap to lines of at most max_chars characters."""
    lines = []
    cur = ""
    for word in s.split():
        trial = word if not cur else cur + " " + word
        if len(trial) <= max_chars:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- png

def encode_png(cv):
    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    raw = bytearray()
    stride = cv.w * 3
    for yy in range(cv.h):
        raw.append(0)  # filter type 0 for every row: fully deterministic
        raw += cv.px[yy * stride:(yy + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


# ---------------------------------------------------------------- art

PAPER = (247, 243, 233)
INK = (22, 21, 18)
RED = (176, 44, 38)
GRAY = (96, 92, 82)
FAINT = (203, 196, 178)
SKY = (233, 226, 205)
GOLD = (198, 150, 52)
BLUE = (44, 84, 128)


def icon_chart(cv, x, y):
    """Rising bar chart with an arrow -- finance."""
    cv.line(x + 4, y + 50, x + 52, y + 50, INK, 3)
    cv.line(x + 4, y + 50, x + 4, y + 4, INK, 3)
    cv.rect(x + 10, y + 36, 9, 14, INK)
    cv.rect(x + 24, y + 26, 9, 24, INK)
    cv.rect(x + 38, y + 14, 9, 36, RED)
    cv.polyline([(x + 8, y + 32), (x + 26, y + 20), (x + 46, y + 6)], RED, 3)
    cv.polygon([(x + 46, y + 6), (x + 38, y + 7), (x + 45, y + 14)], RED)


def icon_seismo(cv, x, y):
    """Seismograph trace -- earthquake.  Kept inside x+2..x+44,
    y+10..y+46 so it clears the kicker/headline column at x+66."""
    pts = [(x + 2, y + 26), (x + 10, y + 26), (x + 14, y + 14),
           (x + 18, y + 38), (x + 22, y + 10), (x + 26, y + 34),
           (x + 29, y + 26), (x + 44, y + 26)]
    cv.polyline(pts, INK, 3)
    cv.line(x + 22, y + 10, x + 22, y + 38, RED, 1)
    cv.rect(x + 2, y + 44, 42, 2, GRAY)


def icon_waves(cv, x, y):
    """Sea waves and a ship's prow -- maritime patrols.  Kept inside
    x+3..x+48, y+8..y+42 so the waves stay in the icon box, clear of
    the headline beside it and the body text below."""
    for row, yy in enumerate((y + 30, y + 40)):
        for k in range(3):
            cx = x + 11 + k * 15
            for t in range(0, 16):
                import math
                px = cx - 7 + t
                py = yy - int(4 * math.sin(3.14159 * t / 15.0))
                cv.rect(px, py, 2, 2, BLUE if row == 0 else INK)
    cv.polygon([(x + 10, y + 20), (x + 42, y + 20), (x + 36, y + 27),
                (x + 16, y + 27)], INK)
    cv.rect(x + 24, y + 8, 4, 12, INK)
    cv.rect(x + 18, y + 11, 16, 4, RED)


def icon_crane(cv, x, y):
    """Port crane lifting a container.  Kept inside x+6..x+46,
    y+8..y+48 so it clears the kicker/headline column at x+66."""
    cv.rect(x + 8, y + 8, 4, 36, INK)
    cv.rect(x + 8, y + 8, 38, 4, INK)
    cv.line(x + 38, y + 12, x + 38, y + 20, INK, 2)
    cv.rect(x + 28, y + 20, 18, 10, RED)
    cv.rect(x + 6, y + 40, 18, 8, INK)
    cv.rect(x + 26, y + 40, 18, 8, GRAY)
    cv.rect(x + 16, y + 32, 18, 8, GRAY)


def icon_columns(cv, x, y):
    """Courthouse columns -- constitution / law."""
    cv.polygon([(x + 27, y + 4), (x + 4, y + 16), (x + 50, y + 16)], INK)
    cv.rect(x + 4, y + 18, 46, 3, INK)
    for k in range(4):
        cv.rect(x + 8 + k * 11, y + 24, 5, 20, INK)
    cv.rect(x + 4, y + 46, 46, 4, INK)
    cv.circle(x + 27, y + 10, 2, PAPER)


def icon_bubble(cv, x, y):
    """Speech bubble with dots -- buzzword of the year.  Kept inside
    x+5..x+45, y+8..y+46 so it clears the kicker at x+66."""
    cv.rect(x + 5, y + 8, 40, 26, INK)
    cv.polygon([(x + 13, y + 34), (x + 23, y + 34), (x + 13, y + 46)], INK)
    for k in range(3):
        cv.circle(x + 14 + k * 11, y + 21, 3, RED if k == 1 else PAPER)


def lead_banner(cv, x, y, w, h):
    """Flat poster scene: Beijing-style skyline, sun, and the train home."""
    cv.rect(x, y, w, h, SKY)
    # sun -- in open sky above the train's left end, clear of the
    # buildings (drawn next) and of the smoke puffs at the train's rear
    cv.circle(x + 256, y + 20, 14, GOLD)
    cv.circle(x + 256, y + 20, 9, (214, 170, 74))
    ground = y + h - 30
    # skyline silhouettes
    buildings = [(0, 46, 34), (52, 30, 52), (150, 40, 66), (196, 26, 44),
                 (300, 54, 58), (362, 34, 40), (470, 44, 72), (522, 28, 50),
                 (640, 48, 62), (700, 32, 42), (806, 40, 56), (872, 30, 66)]
    for bx, bw, bh in buildings:
        cv.rect(x + bx, ground - bh, bw, bh, INK)
    # a tiered pagoda tower on the left
    px = x + 96
    cv.rect(px + 11, ground - 78, 26, 78, INK)
    for i, tw in enumerate((58, 46, 34)):
        ty = ground - 52 - i * 14
        cv.polygon([(px + 24 - tw // 2 - 6, ty), (px + 24 + tw // 2 + 6, ty),
                    (px + 24 + tw // 4, ty - 9), (px + 24 - tw // 4, ty - 9)],
                   INK)
    # lit windows
    for bx, bw, bh in buildings:
        for wy in range(ground - bh + 8, ground - 10, 13):
            for wx in range(x + bx + 6, x + bx + bw - 6, 11):
                cv.rect(wx, wy, 4, 5, GOLD)
    # railway track
    cv.rect(x, ground + 16, w, 3, INK)
    for tx in range(x + 8, x + w - 8, 26):
        cv.rect(tx, ground + 12, 3, 10, GRAY)
    # the armoured train, centre stage
    tx0 = x + w // 2 - 215
    ty0 = ground - 34
    cv.rect(tx0, ty0 + 6, 430, 26, INK)                    # body
    cv.rect(tx0 - 6, ty0, 442, 8, INK)                     # roof line
    cv.rect(tx0, ty0 + 24, 430, 4, RED)                    # red stripe
    for wx in range(tx0 + 16, tx0 + 414, 34):              # windows
        cv.rect(wx, ty0 + 12, 18, 9, SKY)
    cv.polygon([(tx0 + 430, ty0 + 12), (tx0 + 452, ty0 + 24),
                (tx0 + 430, ty0 + 32)], INK)               # nose
    for wx in (tx0 + 40, tx0 + 130, tx0 + 220, tx0 + 310, tx0 + 395):
        cv.circle(wx, ground + 12, 8, INK)
        cv.circle(wx, ground + 12, 3, GRAY)
    # chimney smoke puffs
    for i, (sx, sy, sr) in enumerate(((tx0 + 396, ty0 - 14, 7),
                                      (tx0 + 414, ty0 - 26, 9),
                                      (tx0 + 436, ty0 - 36, 11))):
        cv.circle(sx, sy, sr, (250, 248, 240))


def story(cv, x, y, w, kicker, headline, body, icon):
    icon(cv, x, y)
    draw_text(cv, x + 66, y + 1, kicker, 2, RED)
    lines = wrap(headline, 21)
    hy = y + 20
    for ln in lines[:2]:
        draw_text(cv, x + 66, hy, ln, 3, INK)
        hy += 25
    by = max(y + 20 + (46 if len(lines) > 1 else 21) + 6, y + 62)
    for ln in wrap(body, 37)[:3]:
        draw_text(cv, x, by, ln, 2, (52, 50, 45))
        by += 17
    return by


def build_image():
    cv = Canvas(1024, 1024, PAPER)
    # page frame
    cv.frame(20, 20, 984, 984, INK, 3)
    cv.frame(28, 28, 968, 968, INK, 1)

    # topper line
    draw_text_centered(cv, 512, 44, "ALL THE DAY'S ESSENTIAL NEWS - ON ONE PAGE",
                       2, GRAY)
    cv.rect(44, 66, 936, 1, FAINT)

    # masthead
    draw_text_centered(cv, 512, 80, "THE WORLD TODAY", 10, INK)

    # dateline with flanking rules
    cv.rect(44, 176, 218, 2, INK)
    cv.rect(762, 176, 218, 2, INK)
    draw_text_centered(cv, 512, 166, "THURSDAY, DECEMBER 4, 2026", 3, RED)
    cv.rect(44, 196, 936, 6, INK)
    cv.rect(44, 206, 936, 1, INK)

    # ---- lead story
    draw_text(cv, 44, 222, "DIPLOMACY - BEIJING", 2, RED)
    draw_text_right(cv, 980, 222, "THE LEAD STORY", 2, GRAY)
    draw_text_centered(cv, 512, 248, "KIM JONG UN WRAPS UP", 6, INK)
    draw_text_centered(cv, 512, 302, "LANDMARK CHINA VISIT", 6, INK)
    lead_banner(cv, 44, 362, 936, 104)
    deck = ("The North Korean leader ended a landmark state visit to China "
            "with talks in Beijing and a tour of Tianjin, then rode his "
            "armoured train home - the first visit of its kind, and a "
            "sign of warming ties between the neighbours.")
    dy = 480
    for ln in wrap(deck, 76):
        draw_text_centered(cv, 512, dy, ln, 2, (52, 50, 45))
        dy += 19

    cv.rect(44, 548, 936, 3, INK)
    cv.rect(44, 555, 936, 1, FAINT)

    # ---- story grid: two columns, three rows
    col_x = (44, 530)
    col_w = 450
    row_y = (564, 690, 816)
    stories = [
        ("FINANCE - OMAHA", "BUFFETT DIES AT 96",
         "He built Berkshire Hathaway into a trillion-dollar empire "
         "and pledged 99.5% of his fortune to charity.", icon_chart),
        ("ASIA - TENSIONS", "PATROLS IN EAST CHINA SEA",
         "China's military ran combat patrols in the East China Sea "
         "as Beijing lodged formal protests with Japan.", icon_waves),
        ("WORLD - ALASKA", "7.4 QUAKE ROCKS ALASKA",
         "A magnitude 7.4 quake struck off Alaska, prompting tsunami "
         "watches; no Chinese casualties were reported.", icon_seismo),
        ("CHINA - LAW", "CONSTITUTION DAY MARKED",
         "China marked its 13th National Constitution Day and opened "
         "a week of publicity for the charter.", icon_columns),
        ("ECONOMY - TRADE", "PORT TOPS 40M TEU MARK",
         "Ningbo-Zhoushan Port passed 40 million TEU in a year, a "
         "world-first for any port.", icon_crane),
        ("SURPRISE - LANGUAGE", "'TOKEN' IS WORD OF YEAR",
         "China's top 2026 buzzword is the AI term 'token' - half of "
         "the top ten are AI words.", icon_bubble),
    ]
    for idx, (kicker, head, body, icon) in enumerate(stories):
        cx = col_x[idx % 2]
        cy = row_y[idx // 2]
        story(cv, cx, cy, col_w, kicker, head, body, icon)
    # column divider (whitespace alone separates the rows)
    cv.line(512, 560, 512, 940, FAINT, 1)

    # ---- footer ticker
    cv.rect(44, 950, 936, 2, INK)
    draw_text_centered(
        cv, 512, 962,
        "ALSO: CHINA EYES WIDER FREE EDUCATION AND LONGER COMPULSORY SCHOOLING",
        2, INK)
    return cv


def main(argv):
    out = argv[1] if len(argv) > 1 else "/output/entry.png"
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    data = encode_png(build_image())
    with open(out, "wb") as fh:
        fh.write(data)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
