import binascii
import os
import struct
import zlib

W = 1024
H = 1024
BG_TOP = (6, 16, 38)
BG_BOTTOM = (10, 28, 58)
PANEL = (15, 34, 70)
PANEL_EDGE = (52, 92, 150)
WHITE = (245, 248, 255)
MUTED = (168, 198, 232)
GOLD = (255, 196, 64)

FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "01010", "00100", "00100", "00100", "01010", "10001"],
    "Y": ["10001", "01010", "00100", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    "-": ["00000", "00000", "00000", "01110", "00000", "00000", "00000"],
    ":": ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
    ",": ["00000", "00000", "00000", "00000", "01100", "00100", "01000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "+": ["00000", "00100", "00100", "01110", "00100", "00100", "00000"],
    "/": ["00001", "00001", "00010", "00100", "01000", "10000", "10000"],
}

class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def set_px(self, x, y, color):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set_px(xx, yy, color)

    def frame(self, x, y, w, h, color, t=3):
        self.rect(x, y, w, t, color)
        self.rect(x, y + h - t, w, t, color)
        self.rect(x, y, t, h, color)
        self.rect(x + w - t, y, t, h, color)

    def circle(self, cx, cy, r, color, fill=False, t=3):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d2 = (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy)
                if fill and d2 <= r * r:
                    self.set_px(xx, yy, color)
                elif (r - t) * (r - t) <= d2 <= r * r:
                    self.set_px(xx, yy, color)

    def line(self, x0, y0, x1, y1, color, t=3):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(steps + 1):
            x = x0 + (x1 - x0) * i // steps
            y = y0 + (y1 - y0) * i // steps
            self.rect(x - t // 2, y - t // 2, t, t, color)

    def triangle(self, x0, y0, x1, y1, x2, y2, color):
        min_y = min(y0, y1, y2)
        max_y = max(y0, y1, y2)
        for y in range(min_y, max_y + 1):
            xs = []
            for ax, ay, bx, by in ((x0, y0, x1, y1), (x1, y1, x2, y2), (x2, y2, x0, y0)):
                if ay == by:
                    continue
                if min(ay, by) <= y <= max(ay, by):
                    xs.append(ax + (bx - ax) * (y - ay) // (by - ay))
            if len(xs) >= 2:
                for x in range(min(xs), max(xs) + 1):
                    self.set_px(x, y, color)

    def text_width(self, text, scale):
        return len(text) * (5 * scale + scale) - scale

    def text(self, x, y, text, scale, color):
        cx = x
        for ch in text.upper():
            glyph = FONT.get(ch, FONT[" "])
            for row_i, row in enumerate(glyph):
                for col_i, bit in enumerate(row):
                    if bit == "1":
                        self.rect(cx + col_i * scale, y + row_i * scale, scale, scale, color)
            cx += 5 * scale + scale
        return cx

    def centered(self, y, text, scale, color):
        self.text((W - self.text_width(text, scale)) // 2, y, text, scale, color)

def draw_icon(c, kind, cx, cy, color):
    c.circle(cx, cy, 34, color, t=3)
    if kind == "ballot":
        c.frame(cx - 18, cy - 8, 36, 26, color, 3)
        c.line(cx - 11, cy + 5, cx - 3, cy + 13, color, 4)
        c.line(cx - 3, cy + 13, cx + 13, cy - 14, color, 4)
    elif kind == "drone":
        c.rect(cx - 8, cy - 5, 16, 10, color)
        for dx, dy in ((-22, -16), (22, -16), (-22, 16), (22, 16)):
            c.line(cx, cy, cx + dx, cy + dy, color, 3)
            c.circle(cx + dx, cy + dy, 6, color, t=2)
    elif kind == "shield":
        c.rect(cx - 16, cy - 20, 32, 24, color)
        c.triangle(cx - 16, cy + 4, cx + 16, cy + 4, cx, cy + 24, color)
        c.line(cx - 8, cy - 4, cx - 2, cy + 3, BG_TOP, 4)
        c.line(cx - 2, cy + 3, cx + 10, cy - 11, BG_TOP, 4)
    elif kind == "burst":
        for dx, dy in ((-24, -18), (0, -26), (24, -18), (-26, 8), (26, 8), (-14, 24), (14, 24)):
            c.line(cx, cy, cx + dx, cy + dy, color, 3)
        c.circle(cx, cy, 7, color, fill=True)
    elif kind == "atom":
        c.circle(cx, cy, 6, color, fill=True)
        c.circle(cx, cy, 22, color, t=3)
        c.line(cx - 26, cy + 14, cx + 26, cy - 14, color, 3)
        c.line(cx - 26, cy - 14, cx + 26, cy + 14, color, 3)
    elif kind == "wave":
        pts = [(cx - 26, cy + 10), (cx - 13, cy - 8), (cx, cy + 10), (cx + 13, cy - 8), (cx + 26, cy + 10)]
        for a, b in zip(pts, pts[1:]):
            c.line(a[0], a[1], b[0], b[1], color, 4)
        c.line(cx - 26, cy + 22, cx + 26, cy + 22, color, 3)
    elif kind == "capsule":
        c.rect(cx - 12, cy - 18, 24, 30, color)
        c.circle(cx, cy - 6, 5, BG_TOP, fill=True)
        c.triangle(cx - 12, cy + 12, cx + 12, cy + 12, cx, cy + 26, color)
        c.line(cx - 24, cy - 24, cx, cy - 18, color, 3)
        c.line(cx + 24, cy - 24, cx, cy - 18, color, 3)
    elif kind == "oil":
        c.frame(cx - 15, cy - 20, 30, 42, color, 3)
        c.line(cx - 15, cy - 6, cx + 15, cy - 6, color, 3)
        c.line(cx - 15, cy + 8, cx + 15, cy + 8, color, 3)
        c.circle(cx, cy + 1, 5, color, fill=True)

PANELS = [
    ("EUROPE", ["SPAIN: RIGHT", "WINS MAJORITY"], "PP 134 + VOX 53", (255, 196, 64), "ballot"),
    ("UKRAINE WAR", ["ATTACKS KILL 6+", "UKRAINE + RUSSIA"], "MOSCOW: 1,017 DRONES", (255, 92, 92), "drone"),
    ("MIDDLE EAST", ["PAKISTAN TROOPS", "TO SAUDI ARABIA"], "AFTER HOUTHI ATTACKS", (64, 224, 178), "shield"),
    ("ASIA", ["MYANMAR STRIKES", "KILL 70+"], "OPPOSITION GROUPS SAY", (255, 138, 76), "burst"),
    ("TAIWAN", ["NUCLEAR-FREE", "POLICY ENDS"], "PLANT MAY RESTART", (120, 220, 255), "atom"),
    ("PACIFIC", ["M7.4 QUAKE", "TSUNAMI ADVISORY"], "ALEUTIAN ISLANDS", (96, 165, 250), "wave"),
    ("SPACE", ["SHENZHOU-23", "HEADS HOME"], "PAKISTANI ASTRONAUT", (196, 181, 253), "capsule"),
    ("ENERGY", ["OPEC+ SETS NO", "2027 QUOTAS"], "TARGETS UNCHANGED", (250, 204, 21), "oil"),
]

def build():
    c = Canvas()
    for y in range(H):
        t = y / (H - 1)
        color = tuple(int(BG_TOP[i] + (BG_BOTTOM[i] - BG_TOP[i]) * t) for i in range(3))
        c.rect(0, y, W, 1, color)
    c.centered(30, "29 NOVEMBER 2026", 7, WHITE)
    c.centered(96, "SUNDAY - THE WORLD IN ONE IMAGE", 3, GOLD)
    c.rect(24, 132, W - 48, 3, GOLD)
    margin = 24
    gap = 16
    panel_w = (W - margin * 2 - gap) // 2
    panel_h = 176
    top = 158
    for idx, (region, lines, detail, color, icon) in enumerate(PANELS):
        col = idx % 2
        row = idx // 2
        x = margin + col * (panel_w + gap)
        y = top + row * (panel_h + 14)
        c.rect(x, y, panel_w, panel_h, PANEL)
        c.frame(x, y, panel_w, panel_h, PANEL_EDGE, 3)
        c.rect(x, y, 10, panel_h, color)
        c.text(x + 24, y + 16, region, 3, color)
        draw_icon(c, icon, x + panel_w - 58, y + 46, color)
        c.text(x + 24, y + 52, lines[0], 4, WHITE)
        c.text(x + 24, y + 88, lines[1], 4, WHITE)
        c.text(x + 24, y + 132, detail, 3, MUTED)
    c.centered(932, "AP / REUTERS / USGS - 29 NOV 2026", 3, MUTED)
    return c

def png_bytes(c):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw.extend(c.px[y * W * 3:(y + 1) * W * 3])
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")

def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(png_bytes(build()))

if __name__ == "__main__":
    main()
