#!/usr/bin/env python3
"""news-image-20261204: draw one front page summing up Friday 4 December 2026.

Pure stdlib Python. No network, no clock, no randomness: the same input always
produces the same PNG bytes. Writes entry.png into MAKEFUN_OUTPUT_DIR (or
/output, or ./out when neither exists).
"""

import os
import struct
import zlib

W, H = 1024, 1024

PAPER = (253, 246, 227)
INK = (26, 26, 26)
RED = (178, 24, 24)
GREY = (96, 90, 84)
RULE = (196, 184, 164)
LIGHT = (238, 228, 208)

# ---------------------------------------------------------------- 5x7 font
# Each glyph is 7 rows of 5 pixels, "#" on, "." off. Uppercase + digits +
# the punctuation the headlines need. All image text is uppercased first.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
}


def clean(text):
    """Normalise to the font's alphabet: ASCII, uppercased, dashes unified."""
    text = text.replace("\u2014", "-").replace("\u2013", "-")
    text = text.replace("\u2019", "'").replace("\u2018", "'")
    text = text.replace("\u00b7", ".").replace("\u00e7", "c").replace("\u00c7", "C")
    return "".join(ch if ch in FONT else " " for ch in text.upper())


def text_width(text, scale):
    return len(clean(text)) * 6 * scale - scale


def wrap(text, max_width, scale):
    """Greedy word wrap; returns a list of lines that fit max_width pixels."""
    words = clean(text).split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg) * (w * h)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, color)

    def hline(self, x, y, length, color, thick=1):
        self.rect(x, y, length, thick, color)

    def vline(self, x, y, length, color, thick=1):
        self.rect(x, y, thick, length, color)

    def line(self, x0, y0, x1, y1, color, thick=1):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            for a in range(thick):
                for b in range(thick):
                    self.set(x0 + a, y0 + b, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, color)

    def ring(self, cx, cy, r, color, thick=2):
        for yy in range(cy - r - thick, cy + r + thick + 1):
            for xx in range(cx - r - thick, cx + r + thick + 1):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if r - thick < d <= r:
                    self.set(xx, yy, color)

    def text(self, x, y, s, scale, color):
        s = clean(s)
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, color)
            cx += 6 * scale
        return cx

    def text_center(self, y, s, scale, color, x0=0, x1=None):
        x1 = self.w if x1 is None else x1
        x = x0 + (x1 - x0 - text_width(s, scale)) // 2
        self.text(x, y, s, scale, color)


# -------------------------------------------------------------------- icons
def icon_chart(cv, x, y, s):
    """Falling candlesticks: the Bitcoin rout."""
    cv.rect(x, y, s, s, LIGHT)
    # frame
    cv.rect(x, y, s, 2, INK)
    cv.rect(x, y + s - 2, s, 2, INK)
    cv.rect(x, y, 2, s, INK)
    cv.rect(x + s - 2, y, 2, s, INK)
    # faint gridlines
    for fy in (0.25, 0.5, 0.75):
        cv.hline(x + 2, y + int(fy * s), s - 4, RULE, 1)
    cv.text(x + 12, y + 10, "BTC/USD", 2, GREY)
    candles = [(0.12, 0.16, 0.38), (0.26, 0.26, 0.50), (0.40, 0.36, 0.60),
               (0.54, 0.46, 0.70), (0.68, 0.56, 0.80), (0.82, 0.64, 0.88)]
    for fx, top, bot in candles:
        cx = x + int(fx * s)
        cv.vline(cx, y + int(top * s), int((bot - top) * s), RED, 3)
        cv.rect(cx - 8, y + int((top + 0.03) * s), 16,
                max(10, int((bot - top - 0.06) * s)), RED)
    cv.text(x + 12, y + s - 26, "BTC -14% IN A DAY", 2, RED)


def icon_chip(cv, x, y, s):
    """A microchip: the Nvidia story."""
    cv.rect(x + s // 4, y + s // 4, s // 2, s // 2, INK)
    cv.rect(x + s // 4 + 6, y + s // 4 + 6, s // 2 - 12, s // 2 - 12, RED)
    for i in range(4):
        off = s // 4 + 8 + i * (s // 2 - 16) // 3
        cv.vline(x + off, y + 4, s // 4 - 4, INK, 3)
        cv.vline(x + off, y + s - s // 4, s // 4 - 4, INK, 3)
        cv.hline(x + 4, y + off, s // 4 - 4, INK, 3)
        cv.hline(x + s - s // 4, y + off, s // 4 - 4, INK, 3)


def icon_flag(cv, x, y, s):
    """A flag on a pole: diplomacy / the UAE walkout."""
    cv.vline(x + 8, y + 4, s - 8, INK, 4)
    cv.disc(x + 8, y + 4, 4, RED)
    for i, col in enumerate((RED, PAPER, INK)):
        cv.rect(x + 14, y + 10 + i * 14, s - 26, 12, col)
        cv.rect(x + 14, y + 10 + i * 14, s - 26, 2, INK)
    cv.line(x + 16, y + s - 8, x + s - 14, y + s - 8, INK, 3)
    cv.line(x + s - 14, y + s - 8, x + s - 22, y + s - 16, RED, 3)
    cv.line(x + s - 14, y + s - 8, x + s - 22, y + s - 2, RED, 3)


def icon_ballot(cv, x, y, s):
    """A ballot box with a tick: the India vote."""
    cv.rect(x + 10, y + s // 2, s - 20, s // 2 - 10, INK)
    cv.rect(x + 14, y + s // 2 + 4, s - 28, s // 2 - 18, PAPER)
    cv.rect(x + s // 2 - 16, y + s // 2 - 8, 32, 6, INK)
    cv.rect(x + s // 2 - 8, y + 8, 16, s // 2 - 16, PAPER)
    cv.rect(x + s // 2 - 8, y + 8, 16, s // 2 - 16, INK)
    cv.line(x + s // 2 - 6, y + 16, x + s // 2 - 1, y + 26, RED, 4)
    cv.line(x + s // 2 - 1, y + 26, x + s // 2 + 12, y + 6, RED, 4)


def icon_quake(cv, x, y, s):
    """A seismograph zigzag over cracked ground."""
    cv.hline(x + 4, y + s - 12, s - 8, INK, 3)
    pts = [(4, 34), (16, 34), (24, 12), (32, 56), (40, 20), (48, 48),
           (56, 30), (64, 34), (76, 34)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        cv.line(x + ax, y + ay, x + bx, y + by, RED, 3)
    cv.line(x + 20, y + s - 12, x + 14, y + s - 2, INK, 2)
    cv.line(x + 56, y + s - 12, x + 62, y + s - 2, INK, 2)


# -------------------------------------------------------------------- layout
def draw():
    cv = Canvas(W, H, PAPER)
    M = 28  # margin

    # double border
    cv.rect(12, 12, W - 24, 3, INK)
    cv.rect(12, H - 15, W - 24, 3, INK)
    cv.rect(12, 12, 3, H - 24, INK)
    cv.rect(W - 15, 12, 3, H - 24, INK)
    cv.rect(20, 20, W - 40, 1, INK)
    cv.rect(20, H - 21, W - 40, 1, INK)

    # ---- masthead
    cv.text_center(38, "THE WORLD TODAY", 7, INK)
    cv.hline(M, 104, W - 2 * M, INK, 3)
    cv.text_center(116, "FRIDAY 4 DECEMBER 2026", 4, RED)
    cv.text_center(152, "THE DAY'S NEWS FROM EVERY TIME ZONE, IN ONE PAGE",
                   2, GREY)
    cv.hline(M, 182, W - 2 * M, INK, 3)

    # ---- lead story: bitcoin
    y = 198
    cv.text(M, y, "MARKETS  -  LEAD STORY", 2, RED)
    cv.text(M, y + 28, "BITCOIN CRASHES TO", 5, INK)
    cv.text(M, y + 68, "LOWEST SINCE AUG 2024", 5, INK)
    cap = wrap("Bitcoin falls about 14% to near $51,000 after a US "
               "warning that AI findings threaten the encryption behind "
               "crypto. Over $2bn in bets wiped out in hours.", 600, 2)
    yy = y + 122
    for line in cap:
        cv.text(M, yy, line, 2, INK)
        yy += 20
    yy += 14
    cv.hline(M, yy, 600, RED, 2)
    cv.text(M, yy + 12, "BTC $53,730 -9% IN 24H", 2, RED)
    cv.text(M, yy + 34, "ETH $1,520 -9% - $2.6BN LIQUIDATED", 2, RED)
    icon_chart(cv, 660, y + 8, 300)
    cv.hline(M, 516, W - 2 * M, INK, 2)

    # ---- 2x2 grid
    stories = [
        ("US POLITICS - TECH", "NVIDIA CHIEF GRILLED",
         "IN US SENATE",
         "Senators of both parties attack Jensen Huang over AI chips "
         "diverted to China, and his affair with an alleged Chinese spy.",
         icon_chip),
        ("DIPLOMACY", "UAE QUITS SUDAN", "PEACE GROUP",
         "Abu Dhabi walks out of the Quad working on Sudan, citing splits "
         "over how to end the war.",
         icon_flag),
        ("ASIA - POLITICS", "INDIA PASSES WOMEN'S",
         "RESERVATION BILLS",
         "Parliament clears the 132nd Amendment and delimitation bills, "
         "paving the way for reserved seats for women.",
         icon_ballot),
        ("DISASTER", "QUAKE SHAKES", "CENTRAL TURKEY",
         "A magnitude 5.5 earthquake strikes Corum province, Turkey's "
         "disaster agency says.",
         icon_quake),
    ]
    gx, gy = M, 530
    cw, ch = 476, 188
    for i, (kick, h1, h2, caption, icon) in enumerate(stories):
        x = gx + (i % 2) * (cw + 16)
        row = i // 2
        yy = gy + row * (ch + 12)
        if i % 2 == 1:
            cv.vline(x - 9, yy + 4, ch - 8, RULE, 1)
        if row == 1:
            cv.hline(gx, yy - 7, 2 * cw + 16, RULE, 1)
        icon(cv, x, yy + 6, 72)
        tx = x + 88
        cv.text(tx, yy + 6, kick, 2, RED)
        cv.text(tx, yy + 30, h1, 3, INK)
        cv.text(tx, yy + 56, h2, 3, INK)
        cap = wrap(caption, cw - 8, 2)
        cy = yy + 92
        for line in cap[:4]:
            cv.text(x, cy, line, 2, INK)
            cy += 19

    # ---- footer
    fy = 934
    cv.hline(M, fy - 8, W - 2 * M, INK, 2)
    cv.text(M, fy, "ALSO TODAY: UN SEEKS $2.8BN TO FIGHT HUNGER IN THE HORN "
                   "OF AFRICA", 2, INK)
    cv.text(M, fy + 20, "GUKESH DRAWS GAME 7 OF THE WORLD CHESS CHAMPIONSHIP "
                        "IN GENEVA", 2, INK)
    cv.text(M, fy + 44, "SOURCES: REUTERS, CNN, BBC, UNITED NATIONS - "
                        "FRIDAY 4 DECEMBER 2026", 2, GREY)
    return cv


# ---------------------------------------------------------------------- PNG
def chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def encode_png(cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if not outdir:
        outdir = "/output" if os.path.isdir("/output") else "out"
    os.makedirs(outdir, exist_ok=True)
    png = encode_png(draw())
    path = os.path.join(outdir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png)
    print("wrote %s (%d bytes)" % (path, len(png)))


if __name__ == "__main__":
    main()
