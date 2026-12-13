"""Procedurally render artistic ASCII GIFs for the profile README.

Requires Python 3 and FFmpeg with its SVG input decoder. Every visible object is
made from ASCII characters; SVG is only used as a crisp glyph renderer before
FFmpeg encodes the frame sequence as optimized GIFs.
"""
from __future__ import annotations

import math
import shutil
import subprocess
import tempfile
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
FFMPEG = shutil.which("ffmpeg")
if not FFMPEG:
    raise SystemExit("FFmpeg is required to render the ASCII animations")

COLS, ROWS = 100, 20
CELL_W, CELL_H = 9, 14.6
WIDTH, HEIGHT = 900, 300
FONT_SIZE = 14
FPS, FRAMES = 20, 60
BG = "#0d1117"

COLORS = {
    "shadow": "#21262d",
    "indigo": "#30363d",
    "violet": "#a371f7",
    "blue": "#58a6ff",
    "cyan": "#79c0ff",
    "teal": "#3fb950",
    "pink": "#d2a8ff",
    "gold": "#e3b341",
    "white": "#c9d1d9",
}


def clamp(n: float, lo: float = 0, hi: float = 1) -> float:
    return max(lo, min(hi, n))


class Canvas:
    def __init__(self) -> None:
        self.chars = [[" " for _ in range(COLS)] for _ in range(ROWS)]
        self.inks = [["shadow" for _ in range(COLS)] for _ in range(ROWS)]
        self.priority = [[-1 for _ in range(COLS)] for _ in range(ROWS)]

    def put(self, x: int, y: int, char: str, color: str = "white", priority: int = 1) -> None:
        if 0 <= x < COLS and 0 <= y < ROWS and char:
            if priority >= self.priority[y][x]:
                self.chars[y][x] = char[0]
                self.inks[y][x] = color
                self.priority[y][x] = priority

    def text(self, x: int, y: int, value: str, color: str, priority: int = 8) -> None:
        for i, char in enumerate(value[:max(0, COLS - x)]):
            self.put(x + i, y, char, color, priority)

    def line(self, x0: float, y0: float, x1: float, y1: float,
             color: str = "blue", char: str | None = None, priority: int = 2) -> None:
        # Bresenham in character space, with glyphs chosen for the line angle.
        x0, y0, x1, y1 = map(lambda n: int(round(n)), (x0, y0, x1, y1))
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx - dy
        if char is None:
            char = "-" if dy == 0 else ("|" if dx == 0 else ("\\" if (x1-x0)*(y1-y0) > 0 else "/"))
        while True:
            self.put(x0, y0, char, color, priority)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def svg(self, title: str) -> str:
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="{escape(title)}">',
            f'<rect x="1" y="1" width="{WIDTH-2}" height="{HEIGHT-2}" rx="9" fill="{BG}" stroke="#30363d"/>',
            '<g font-family="JetBrains Mono, DejaVu Sans Mono, monospace" '
            f'font-size="{FONT_SIZE}" xml:space="preserve">',
        ]
        for y, row in enumerate(self.chars):
            x = 0
            while x < COLS:
                if row[x] == " ":
                    x += 1
                    continue
                color = self.inks[y][x]
                start = x
                run = []
                while x < COLS and self.inks[y][x] == color and row[x] != " ":
                    run.append(row[x])
                    x += 1
                glyphs = escape("".join(run))
                px, py = 9 + start * CELL_W, 13 + y * CELL_H
                parts.append(f'<text x="{px:.1f}" y="{py:.1f}" fill="{COLORS[color]}">{glyphs}</text>')
        parts.append('</g></svg>')
        return "\n".join(parts)


def seeded_stars(c: Canvas, phase: float, count: int = 95) -> None:
    # Fixed seeds and periodic trajectories keep the loop calm and deterministic.
    for i in range(count):
        base_x = (i * 37 + (i * i * 13) % 71 + 5) % COLS
        y = (i * 17 + (i * 7) % 11) % ROWS
        if y > 12:
            continue
        drift = 1.25 * math.sin(phase + i * 0.73)
        x = int(round((base_x + drift) % COLS))
        sparkle = math.sin(phase + i * 1.91)
        char = "*" if sparkle > 0.88 else ("+" if sparkle < -0.84 else ("." if i % 3 else "'"))
        color = "white" if sparkle > 0.88 else ("cyan" if i % 9 == 0 else "indigo")
        c.put(x, y, char, color, 0)


def draw_planet(c: Canvas, cx: float, cy: float, rx: float, ry: float,
                phase: float, colorful: bool = False) -> None:
    # A shaded ASCII sphere, with slowly rotating light and persistent craters.
    lx, lz = 0.72 * math.cos(phase), 0.72 * math.sin(phase)
    ramp = " .,:-=+*#%@"
    for y in range(max(0, int(cy - ry)), min(ROWS, int(cy + ry + 1))):
        for x in range(max(0, int(cx - rx)), min(COLS, int(cx + rx + 1))):
            nx, ny = (x - cx) / rx, (y - cy) / ry
            d = nx * nx + ny * ny
            if d > 1:
                continue
            nz = math.sqrt(max(0, 1 - d))
            diffuse = clamp(0.18 + 0.82 * max(0, nx * lx + ny * 0.2 + nz * lz))
            # Stable crater field adds texture without frame-to-frame noise.
            crater = any((nx-a)**2 + (ny-b)**2 < r*r for a, b, r in [(-.32,-.24,.12),(.28,.2,.16),(.02,-.45,.09)])
            level = max(0, min(len(ramp)-1, int(diffuse * (len(ramp)-1))))
            char = ramp[level]
            if crater and level > 1:
                char = ".:-=+*#%@"[max(0, level - 2)]
            if colorful:
                color = "pink" if nx < -0.1 and diffuse > .4 else ("cyan" if diffuse > .6 else "violet")
            else:
                color = "gold" if diffuse > .72 else ("white" if diffuse > .48 else "violet")
            c.put(x, y, char, color, 1)


def city_frame(frame: int) -> Canvas:
    c = Canvas()
    phase = 2 * math.pi * frame / FRAMES
    seeded_stars(c, phase)
    # A rain-streaked window opens onto a hilly Kerala night.
    c.line(3, 2, 15, 2, "indigo", "-", 1)
    c.line(25, 2, 36, 2, "indigo", "-", 1)
    c.line(2, 3, 2, 8, "indigo", "|", 1)
    c.line(36, 4, 36, 12, "indigo", "|", 1)
    c.line(19, 3, 19, 11, "indigo", "|", 1)
    c.line(4, 12, 14, 12, "indigo", "-", 1)
    c.line(23, 12, 35, 12, "indigo", "-", 1)
    draw_planet(c, 29, 5, 3.2, 2.2, phase, False)
    for x in range(4, 35):
        ridge = 10 + int(1.3 * math.sin(x * .31) + .7 * math.sin(x * .77))
        c.put(x, ridge, "/" if x % 2 else "\\", "teal", 3)
    for i in range(24):
        x = 4 + (i * 13 + int(2 * math.sin(phase + i))) % 31
        y = 3 + (i * 7 + frame // (2 + i % 3)) % 8
        c.put(x, y, "." if i % 4 else "'", "blue" if i % 3 else "cyan", 2)

    # A quiet coding desk: screen glow, a few Java lines, and an unfinished cup.
    c.line(50, 3, 70, 3, "indigo", "-", 1)
    c.line(79, 3, 86, 3, "indigo", "-", 1)
    c.line(48, 5, 48, 11, "indigo", "|", 1)
    c.line(88, 5, 88, 10, "indigo", "|", 1)
    c.line(53, 12, 66, 12, "blue", "-", 1)
    c.line(73, 12, 86, 12, "blue", "-", 1)
    c.text(51, 4, "class ApiService {", "cyan", 7)
    c.text(53, 6, "@GetMapping(\"/events\")", "violet", 7)
    c.text(54, 8, "return usefulThings;", "white", 7)
    c.text(51, 10, "}", "cyan", 7)
    cursor = "_" if frame % 12 < 7 else " "
    c.put(71, 10, cursor, "gold", 8)
    c.line(66, 13, 69, 15, "blue", "\\", 2)
    c.line(70, 15, 73, 13, "blue", "/", 2)
    c.line(34, 16, 52, 16, "indigo", "-", 2)
    c.line(58, 16, 94, 16, "indigo", "-", 2)
    c.line(39, 17, 52, 17, "indigo", "-", 1)
    c.line(60, 17, 90, 17, "indigo", "-", 1)
    # A developer leans into the work, just outside the screen's glow.
    c.put(42, 8, "o", "white", 5); c.put(43, 8, ")", "cyan", 5)
    c.put(41, 8, ".", "violet", 5)
    c.text(40, 9, "\\|", "blue", 5)
    c.text(40, 10, " /\\", "blue", 5)
    c.text(42, 13, "\\___/", "indigo", 3)
    # A little plant and a warm desk lamp break up the screen's straight edges.
    c.put(92, 14, "(", "gold", 5); c.put(93, 14, ")", "gold", 5)
    c.put(93, 15, "|", "gold", 5); c.put(91, 16, "_", "gold", 5)
    for x, y, char in ((6,14,"."),(7,13,"/"),(8,14,"\\"),(5,13,"\\"),(9,13,"/")):
        c.put(x, y, char, "teal", 5)
    for x in range(COLS):
        if math.sin(x * .22 + phase) > .87:
            c.put(x, 18, "~", "indigo", 1)
    return c


def network_frame(frame: int) -> Canvas:
    c = Canvas()
    phase = 2 * math.pi * frame / FRAMES
    # Three little code-shaped landmarks linked by a loose, winding request path.
    c.text(10, 4, "GET /events", "indigo", 6)
    c.text(44, 4, "@Service", "violet", 7)
    c.text(80, 4, "SQL", "indigo", 7)
    c.text(12, 8, "{", "cyan", 8); c.text(19, 8, "}", "cyan", 8)
    c.text(13, 10, "REST", "white", 7)
    c.text(46, 9, "(@)", "pink", 8)
    c.text(44, 11, "Spring", "white", 7)
    c.text(80, 8, ".----..", "blue", 5)
    c.text(80, 9, "| || | |", "cyan", 5)
    c.text(80, 10, "'----'", "blue", 5)
    # Curved dotted paths breathe gently; small packets move along them.
    links = [((22, 10), (42, 10), -2.2), ((60, 10), (78, 10), 2.0)]
    for link, (p0, p1, bend) in enumerate(links):
        for j in range(25):
            t = j / 24
            x = p0[0] + (p1[0] - p0[0]) * t
            y = p0[1] + bend * math.sin(math.pi * t) + .18 * math.sin(t * math.pi * 4 + link)
            c.put(round(x), round(y), "~" if j % 5 == 0 else ".", "blue" if j % 4 == 0 else "indigo", 2)
        for k in range(3):
            t = (frame / FRAMES + k / 3 + link * .27) % 1
            x = p0[0] + (p1[0] - p0[0]) * t
            y = p0[1] + bend * math.sin(math.pi * t)
            c.put(round(x), round(y), "*" if k == 0 else ".", "gold" if k == 0 else "cyan", 6)
    # A response drifts back with a tiny, different pulse.
    for k in range(3):
        x = round(79 - 68 * ((frame / FRAMES + k / 3 + .5) % 1))
        c.put(x, 13, "<" if k == 0 else ".", "violet" if k == 0 else "indigo", 4)
    return c


def projects_frame(frame: int) -> Canvas:
    c = Canvas()
    phase = 2 * math.pi * frame / FRAMES
    # An open, uneven row of tiny project sketches, without card frames.
    origins = [10, 33, 57, 81]
    for i, x in enumerate(origins):
        pulse = .5 + .5 * math.sin(phase + i * 1.6)
        glint = "gold" if pulse > .88 else "indigo"
        if i == 0:  # A calendar page for event planning.
            c.text(x + 2, 7, ".------.", "violet", 4)
            c.text(x + 2, 8, "|  +   |", "cyan", 4)
            c.text(x + 2, 9, "| . .  |", "white", 4)
            c.text(x + 2, 10, "|  . . |", "white", 4)
            c.text(x + 2, 11, "'------'", "violet", 4)
            c.put(x + 5, 6, "o", "gold", 5); c.put(x + 9, 6, "o", "gold", 5)
            c.text(x, 14, "EVENTS", "cyan", 7)
        elif i == 1:  # A barcode being scanned for attendance.
            for j in range(13):
                height = 4 + (j * 7 % 3)
                c.line(x + j, 7, x + j, 7 + height, "white" if j % 3 else "violet", "|", 4)
            scan_x = x + round(12 * ((frame % 30) / 29))
            c.line(scan_x, 6, scan_x, 13, "gold", "|", 6)
            c.text(x - 1, 14, "ATTENDANCE", "cyan", 7)
        elif i == 2:  # Lab glassware and an open shelf.
            c.text(x + 1, 7, "_     _", "violet", 4)
            c.text(x + 1, 8, "| |   | |", "cyan", 4)
            c.text(x + 1, 9, "|:|   |:|", "blue", 4)
            c.text(x + 1, 10, "|_|   |_|", "violet", 4)
            c.line(x, 12, x + 14, 12, "indigo", "-", 2)
            c.text(x, 14, "LAB DATABASE", "cyan", 7)
        else:  # A freehand brush leaves a little ribbon of paint.
            c.text(x + 1, 7, "~~~", "pink", 4)
            c.text(x + 3, 8, "\\", "white", 4)
            c.text(x + 4, 9, "\\", "cyan", 4)
            c.text(x + 5, 10, "\\", "white", 4)
            c.text(x + 6, 11, "\\", "pink", 4)
            c.text(x + 1, 14, "MAGIC PAINTS", "cyan", 7)
        c.put(x + 11, 5 + int(2 * pulse), "*", glint, 5)
    # A dotted, wandering thread loosely ties the sketches together.
    for x in range(8, 94, 2):
        y = 17 + round(.7 * math.sin(x * .23 + phase))
        c.put(x, y, "." if x % 6 else "~", "indigo", 1)
    return c


def landscape_frame(frame: int) -> Canvas:
    c=Canvas()
    phase=2*math.pi*frame/FRAMES
    seeded_stars(c,phase,75)
    draw_planet(c,23,5.0,6.2,3.6,phase,False)
    # Slow bird silhouettes move in a loose formation above the ridge.
    for i in range(5):
        bx = int((61 + i * 5 + frame * .18) % (COLS - 4))
        by = 6 + (i % 2) + int(.7 * math.sin(phase + i))
        c.put(bx, by, "v" if i % 2 else "^", "white", 6)
        c.put(bx + 1, by, ">" if i % 2 == 0 else "<", "violet", 5)
    # Clouds drift back and forth on sinusoidal paths, so the loop closes softly.
    for i,(base_x,base_y) in enumerate([(4,4),(52,3),(78,7)]):
        shift=int(round(3*math.sin(phase+i*1.7)))
        x=(base_x+shift)%COLS; y=base_y
        cloud=".__..__"
        for j,ch in enumerate(cloud): c.put((x+j)%COLS,y,ch,"violet",2)
        for j,ch in enumerate("'--'--'"): c.put((x+1+j)%COLS,y+1,ch,"indigo",2)
    # Layered mountain ridges with solid, varied ASCII shading.
    for x in range(COLS):
        def back_ridge(xx):
            return 11 - 3.8*math.exp(-((xx-36)/16)**2) - 2.1*math.exp(-((xx-7)/9)**2) - 1.8*math.exp(-((xx-91)/11)**2)
        def front_ridge(xx):
            return 14 - 4.5*math.exp(-((xx-72)/17)**2) - 2.8*math.exp(-((xx-17)/11)**2)
        for ridge, left, right, priority, base in [
            (back_ridge, back_ridge(x-1), back_ridge(x+1), 2, "violet"),
            (front_ridge, front_ridge(x-1), front_ridge(x+1), 3, "cyan"),
        ]:
            top=ridge(x)
            slope=right-left
            edge="^" if abs(slope)<.25 else ("\\" if slope>0 else "/")
            c.put(x, round(top), edge, base, priority+1)
            for y in range(round(top)+1, 16 if priority==2 else 17):
                depth=y-top
                h=math.sin(x*127.1+y*311.7)*43758.5453
                noise=h-math.floor(h)
                density=min(.82,.22+depth*.075)
                if noise < density:
                    ramp=".,:;+=*#%"
                    idx=min(len(ramp)-1, int(depth*.55 + noise*3))
                    char=ramp[idx]
                    color=("indigo" if depth<4 else "blue") if priority==2 else ("blue" if depth<3 else "teal")
                    c.put(x,y,char,color,priority)
    # Lake reflections: horizontal currents glide with a seamless phase offset.
    for y in range(16,ROWS):
        for x in range(COLS):
            wave=math.sin(x*.21+y*.71+phase)+.42*math.sin(x*.09-y*.4-phase*2)
            threshold=.78 if y%3 else .28
            if wave>threshold:
                ch="~" if y%2 else "-"
                color="cyan" if abs(wave)>1.05 else ("teal" if y%2 else "blue")
                c.put(x,y,ch,color,5)
            elif (x+y*3+frame//2)%19==0:
                c.put(x,y,".","gold" if y<18 else "violet",4)
    # Fireflies skim the shoreline in a slow, looping drift.
    for i in range(12):
        x = (i * 9 + int(2 * math.sin(phase + i * .7))) % COLS
        y = 15 + (i % 3)
        if math.sin(phase * 2 + i) > .15:
            c.put(x, y, "." if i % 3 else "*", "gold" if i % 2 else "cyan", 6)
    # A narrow moonlit reflection stretches downward from the moon.
    reflection=23
    for y in range(16,20):
        width=max(1,4-(y-16))
        for dx in range(-width,width+1):
            if math.sin(phase+dx*1.2+y)>.2:
                c.put(reflection+dx,y,"~","gold" if dx==0 else "teal",7)
    # A pair of coconut palms roots the moonlit landscape in Kerala.
    for base_x, top_y in ((5, 11), (94, 10)):
        for step in range(6):
            c.put(base_x + step // 3, top_y + step, "|", "teal", 7)
        for dx, dy, glyph in ((-4,1,"/"),(-3,0,"/"),(-2,0,"/"),(-1,1,"/"),
                              (1,1,"\\"),(2,0,"\\"),(3,0,"\\"),(4,1,"\\"),
                              (-1,-1,"\\"),(1,-1,"/")):
            c.put(base_x + dx, top_y + dy, glyph, "teal", 7)
    return c


def signoff_frame(frame: int) -> Canvas:
    c=Canvas()
    phase=2*math.pi*frame/FRAMES
    seeded_stars(c,phase,70)
    # A quiet shoreline silhouette with a small fishing boat under a moon.
    draw_planet(c,77,5,4.2,3.0,phase,False)
    for x in range(COLS):
        shore = 12 + round(1.0 * math.sin(x * .09) + .6 * math.sin(x * .23 + .8))
        c.put(x, shore, "_" if x % 4 else "~", "teal", 3)
        for y in range(shore + 1, ROWS):
            ripple = math.sin(x * .25 + y * .8 + phase)
            if ripple > .78 and (x + y) % 3:
                c.put(x, y, "~" if y % 2 else "-", "blue" if y > 15 else "indigo", 2)
    # Two palms lean into the breeze; the boat rocks almost imperceptibly.
    for base_x, top_y, lean in ((8, 7, 1), (94, 8, -1)):
        for step in range(6):
            c.put(base_x + lean * (step // 4), top_y + step, "|", "teal", 5)
        for dx, dy, glyph in ((-4,1,"/"),(-3,0,"/"),(-2,0,"/"),(-1,1,"/"),
                              (1,1,"\\"),(2,0,"\\"),(3,0,"\\"),(4,1,"\\")):
            c.put(base_x + dx, top_y + dy, glyph, "teal", 5)
    boat_x = 49 + round(2 * math.sin(phase))
    c.text(boat_x - 5, 13, "\\______/", "gold", 6)
    c.text(boat_x - 2, 12, "o", "white", 6)
    # A slow shooting star crosses the sky on a closed, gentle arc.
    sx = 43 + round(18 * math.sin(phase))
    sy = 4 + round(2 * math.cos(phase))
    for tail in range(5):
        c.put(sx - tail, sy - tail // 3, "*" if tail == 0 else ".", "white" if tail == 0 else "violet", 5)
    c.text(4, 17, "THANKS FOR STOPPING BY", "cyan", 8)
    c.text(4, 19, "- JESTIN SHAJI, KERALA", "violet", 7)
    return c


SCENES = {
    "ascii-coder.gif": ("ASCII night scene introducing Jestin Shaji, Java backend developer in Kerala", city_frame),
    "ascii-pipeline.gif": ("ASCII Java backend flow from REST API through Spring Boot to a database", network_frame),
    "ascii-projects.gif": ("ASCII showcase of Jestin's event, attendance, lab database, and painting projects", projects_frame),
    "ascii-lofi.gif": ("Relaxing ASCII moonlit Kerala landscape with Western Ghats, palms, and lake", landscape_frame),
    "ascii-signoff.gif": ("Hand-drawn ASCII Kerala shore at night with palms, a rocking boat, and a thank-you from Jestin", signoff_frame),
}

with tempfile.TemporaryDirectory(prefix="jestin-ascii-") as tmp:
    temp=Path(tmp)
    for filename,(description,render) in SCENES.items():
        seq=temp/Path(filename).stem
        seq.mkdir()
        for frame in range(FRAMES):
            phase=2*math.pi*frame/FRAMES
            (seq/f"frame-{frame:03d}.svg").write_text(render(frame).svg(description),encoding="utf-8")
        out=ASSETS/filename
        # Share a restrained global palette and preserve clean, crisp glyph edges.
        filt="fps=20,split[s0][s1];[s0]palettegen=max_colors=32:stats_mode=diff[p];[s1][p]paletteuse=dither=none"
        subprocess.run([
            FFMPEG,"-loglevel","error","-y","-framerate",str(FPS),"-i",str(seq/"frame-%03d.svg"),
            "-vf",filt,"-loop","0","-gifflags","+transdiff",str(out)
        ],check=True)
