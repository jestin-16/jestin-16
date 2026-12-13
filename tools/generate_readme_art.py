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
    draw_planet(c, 76, 5.0, 8.2, 4.7, phase, colorful=True)

    # Fast, slanted rain makes the weather readable even at a glance.
    for i in range(68):
        speed = 1.0 + (i % 4) * .22
        rx = (i * 29 + int(frame * speed * .42)) % COLS
        ry = (i * 7 + int(frame * speed)) % 18
        c.put(rx, ry, "/" if i % 4 else ".", "indigo" if i % 5 else "blue", 1)
        if i % 3 == 0 and ry > 0:
            c.put((rx - 1) % COLS, ry - 1, ".", "indigo", 1)

    # A deterministic, layered skyline; windows pulse as a slow light sweep.
    buildings = [(0,5),(7,6),(15,4),(21,6),(31,5),(39,6),(49,5),(56,6),
                 (66,5),(73,6),(83,4),(89,6),(96,4)]
    for bi, (left, bh) in enumerate(buildings):
        right = min(COLS - 1, left + (5 + (bi * 3) % 5))
        top = 17 - bh
        edge = "blue" if bi % 3 else "violet"
        c.line(left, top, left, 18, edge, "|", 2)
        c.line(left, top, right, top, edge, "-", 2)
        c.line(right, top, right, 18, edge, "|", 2)
        c.put(left, top, "+", "cyan", 3)
        c.put(right, top, "+", "blue", 3)
        if bi % 2 == 0 and top > 3:
            c.line((left + right)//2, top - 2, (left + right)//2, top, "violet", "|", 2)
            c.put((left + right)//2, top - 2, "^", "pink", 2)
        for wy in range(top + 2, 18, 2):
            for wx in range(left + 2, right, 3):
                pulse = math.sin(phase + bi * .8 + wx * .23 + wy)
                if pulse > -.45:
                    c.put(wx, wy, ":" if pulse < .35 else "*",
                          "gold" if (bi + wx) % 4 == 0 else "cyan", 3)
        # Fine vertical facade texture.
        if right - left > 5:
            for wy in range(top + 1, 18):
                c.put(left + 1, wy, ".", "indigo", 1)

    # A compact neon sign and rooftop antenna give the skyline a focal point.
    c.text(42, 12, "[ JAVA ]", "pink" if math.sin(phase) > 0 else "violet", 5)
    c.put(45, 8, "*" if math.sin(phase * 2) > .35 else "+", "gold", 5)
    c.line(45, 9, 45, 11, "blue", "|", 2)

    # Foreground cars cross the wet street at different speeds and intervals.
    for lane, (offset, speed) in enumerate(((0, 1.8), (49, 1.25))):
        car_x = (frame * speed + offset) % (COLS + 14) - 14
        car_y = 17 + lane % 2
        car = "<==[o]====>" if lane == 0 else "<=[@]====>"
        for i, char in enumerate(car):
            x = int(car_x) + i
            color = "gold" if char in "o@" else ("white" if char == ">" else "cyan")
            c.put(x, car_y, char, color, 7)
        for light in range(3):
            c.put(int(car_x) - light - 1, car_y, ".", "pink" if light == 0 else "violet", 6)

    c.text(3, 9, "JESTIN SHAJI  /  MCA STUDENT  /  JAVA BACKEND DEVELOPER", "white", 9)
    c.text(4, 10, "JAVA  *  SPRING BOOT  *  REST API  *  KERALA, INDIA", "cyan", 9)
    c.text(4, 12, ">", "gold", 9)
    cursor = "_" if frame % 10 < 6 else " "
    c.text(5, 12, "BUILDING  RELIABLE  SOFTWARE" + cursor, "white", 9)

    # Slow atmospheric haze and river-like reflections beneath the skyline.
    for x in range(COLS):
        wave = math.sin(x * .19 + phase) + .5 * math.sin(x * .07 - phase * 2)
        y = 18 + int((wave + 1.5) * .45)
        c.put(x, y, "~" if x % 4 else ".", "teal" if x % 3 else "pink", 4)
        if (x + frame) % 13 < 2:
            c.put(x, 19, "*", "cyan", 4)
        # Broken neon reflections stretch and contract with the passing traffic.
        reflection = math.sin(x * .34 + phase * 2.5)
        if reflection > .72 and (x + frame // 2) % 3:
            c.put(x, 18, "=" if reflection > .9 else "-", "blue" if x % 2 else "violet", 3)
    # A short comet follows a cyclic path through the sky.
    comet_x = int(50 + 43 * math.sin(phase))
    comet_y = 2 + int(2 * math.cos(phase * 2))
    tail_dir = -1 if math.cos(phase) >= 0 else 1
    for tail in range(5):
        c.put(comet_x + tail_dir * tail, comet_y + tail // 3, "*" if tail == 0 else ".", "white" if tail == 0 else "pink", 6)
    return c


def rotate3(p: tuple[float,float,float], a: float, b: float, d: float) -> tuple[float,float,float]:
    x,y,z=p
    y,z=y*math.cos(a)-z*math.sin(a), y*math.sin(a)+z*math.cos(a)
    x,z=x*math.cos(b)+z*math.sin(b), -x*math.sin(b)+z*math.cos(b)
    x,y=x*math.cos(d)-y*math.sin(d), x*math.sin(d)+y*math.cos(d)
    return x,y,z


def project(p: tuple[float,float,float], center: tuple[float,float], sx: float, sy: float) -> tuple[float,float,float]:
    x,y,z=p
    focal=4.5/(z+5.8)
    return center[0]+x*focal*sx, center[1]-y*focal*sy, z


def network_frame(frame: int) -> Canvas:
    c=Canvas()
    phase=2*math.pi*frame/FRAMES
    # Ambient motes orbit the composition on smooth, closed paths.
    for i in range(44):
        x=int((i*23+2*math.sin(phase+i))*1)%COLS
        y=(i*11+3)%ROWS
        c.put(x,y,"." if i%3 else "+","indigo",0)
    # A few slow particles cross the whole scene, adding depth between layers.
    for i in range(10):
        depth = .35 + (i % 4) * .18
        px = int((i * 11 + frame * (.55 + depth)) % COLS)
        py = int(6 + 5 * math.sin(phase * (1.2 + i*.03) + i))
        c.put(px, py, "+" if i % 3 == 0 else ".", "cyan" if i % 2 else "violet", 1)

    cube=[(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
    edges=[(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]
    centers=[(18,10),(50,9),(82,10)]
    all_vertices=[]
    for ci, center in enumerate(centers):
        a=phase+ci*.7
        b=phase+ci*1.2
        verts=[project(rotate3(v,a,b,phase),center,9,5.1) for v in cube]
        all_vertices.append(verts)
        edgecolor=["blue","cyan","violet"][ci]
        for ei,(u,v) in enumerate(edges):
            x0,y0,z0=verts[u]; x1,y1,z1=verts[v]
            c.line(x0,y0,x1,y1,edgecolor, "-" if abs(y1-y0)<abs(x1-x0)*.35 else None, 2)
            # A small glint travels along each edge, phase-offset for fluid flow.
            t=(frame/FRAMES*2 + ei/len(edges) + ci*.19)%1
            px=x0+(x1-x0)*t; py=y0+(y1-y0)*t
            c.put(round(px),round(py),"*", "white" if ei%3==0 else "pink", 5)
        for vi,(x,y,z) in enumerate(verts):
            c.put(round(x),round(y),"@" if vi==0 else "o", "white" if vi==0 else ["cyan","pink","gold"][ci], 6)

    # Curved links connect the rotating forms into one flowing network.
    for ci in range(2):
        p0=centers[ci]; p1=centers[ci+1]
        pts=[]
        for j in range(31):
            t=j/30
            pts.append((p0[0]+(p1[0]-p0[0])*t, p0[1]+(p1[1]-p0[1])*t-3.1*math.sin(math.pi*t)))
        for a,b in zip(pts,pts[1:]): c.line(*a,*b,"violet",".",1)
        for k in range(3):
            t=(frame/FRAMES*2+k/3+ci*.23)%1
            x=p0[0]+(p1[0]-p0[0])*t
            y=p0[1]+(p1[1]-p0[1])*t-3.1*math.sin(math.pi*t)
            c.put(round(x),round(y),"*","white",7)
    # A soft pulse travels around each form, briefly lighting its nearest edges.
    for ci, center in enumerate(centers):
        pulse = .5 + .5 * math.sin(phase * 2 + ci * 1.8)
        radius = 2 + round(2 * pulse)
        for dx, dy, glyph in ((0,-radius,"."),(radius,0,"+"),(0,radius,"."),(-radius,0,"+")):
            c.put(center[0] + dx, center[1] + dy, glyph, "cyan" if pulse > .5 else "violet", 2)
    return c


def torus_frame(frame: int) -> Canvas:
    c=Canvas()
    phase=2*math.pi*frame/FRAMES
    # Stable star field behind the rotating, shaded ASCII torus.
    seeded_stars(c, phase, 65)
    zbuf=[[float("inf") for _ in range(COLS)] for _ in range(ROWS)]
    ramp=" .,:-=+*#%@"
    a=phase
    b=phase
    d=phase*2
    major,minor=1.32,.56
    for ti in range(72):
        theta=2*math.pi*ti/72
        ct,st=math.cos(theta),math.sin(theta)
        for pi in range(32):
            phi=2*math.pi*pi/32
            cp,sp=math.cos(phi),math.sin(phi)
            # Face the torus opening toward the viewer for a clear ring silhouette.
            p=((major+minor*cp)*ct, (major+minor*cp)*st, minor*sp)
            n=(cp*ct,cp*st,sp)
            p=rotate3(p,a,b,d); n=rotate3(n,a,b,d)
            x,y,z=project(p,(50,10),24,12)
            ix,iy=round(x),round(y)
            if not (0<=ix<COLS and 0<=iy<ROWS): continue
            if z<zbuf[iy][ix]:
                zbuf[iy][ix]=z
                light=clamp(.12+.88*max(0,n[0]*.35+n[1]*.42+n[2]*.84))
                index=min(len(ramp)-1,int(light*(len(ramp)-1)))
                char=ramp[index]
                col="pink" if p[0]<-.2 and light>.45 else ("cyan" if light>.64 else ("blue" if light>.36 else "indigo"))
                c.put(ix,iy,char,col,4)
    # Two orbiting satellites punctuate the ring and make rotation legible.
    for k in range(2):
        ang=phase*(1 if k==0 else -1)+k*math.pi
        x=50+34*math.cos(ang)
        y=10+7*math.sin(ang)
        c.put(round(x),round(y),"@" if k==0 else "*","gold" if k==0 else "white",8)
        for tail in range(1,5):
            tx=x-tail*math.sin(ang)*.9
            ty=y+tail*math.cos(ang)*.35
            c.put(round(tx),round(ty),"." if tail>2 else "+","violet",3)
    # A faint, wide orbit adds scale and makes the ring's rotation easier to read.
    for i in range(100):
        ang = 2 * math.pi * i / 100 + phase * .35
        x = 50 + 39 * math.cos(ang)
        y = 10 + 8 * math.sin(ang)
        if i % 4 == 0:
            c.put(round(x), round(y), "." if i % 8 else "+", "indigo", 1)
    # Distant dust drifts past the torus instead of sitting perfectly still.
    for i in range(28):
        x = int((i * 43 + frame * (0.25 + i % 5 * .04)) % COLS)
        y = 2 + (i * 11 + int(2 * math.sin(phase + i))) % 16
        if zbuf[y][x] == float("inf"):
            c.put(x, y, "*" if i % 11 == 0 else ".", "white" if i % 9 == 0 else "indigo", 2)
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
    return c


def signoff_frame(frame: int) -> Canvas:
    c=Canvas()
    phase=2*math.pi*frame/FRAMES
    seeded_stars(c,phase,70)
    draw_planet(c,75,9,8,5,phase,True)
    # An orbiting luminous point traces a smooth, repeatable ellipse.
    for i in range(80):
        a=2*math.pi*i/80+phase
        x=50+31*math.cos(a)
        y=9+7*math.sin(a)
        c.put(round(x),round(y),"." if i%4 else "+","violet",2)
    sx=50+31*math.cos(phase)
    sy=9+7*math.sin(phase)
    c.put(round(sx),round(sy),"*","white",8)
    # A fading wake makes orbital motion easier to read across the loop.
    for tail in range(1,9):
        old=phase-tail*.035
        tx=50+31*math.cos(old)
        ty=9+7*math.sin(old)
        c.put(round(tx),round(ty),"+" if tail<4 else ".","pink" if tail<5 else "violet",7-tail//3)
    c.text(4,16,"THANK YOU FOR VISITING", "cyan",9)
    c.text(4,18,"KEEP MAKING THINGS THAT MATTER", "violet",9)
    c.text(4,15,"~  *  ~  *  ~  *  ~  *  ~", "indigo",5)
    c.text(4,19,"<================================>", "indigo",5)
    return c


SCENES = {
    "ascii-coder.gif": ("Cyberpunk night city in animated ASCII", city_frame),
    "ascii-pipeline.gif": ("Rotating interconnected ASCII geometry with flowing particles", network_frame),
    "ascii-projects.gif": ("A shaded 3D ASCII torus rotating in space", torus_frame),
    "ascii-lofi.gif": ("Quiet ASCII mountains, full moon, drifting clouds and lake", landscape_frame),
    "ascii-signoff.gif": ("A small orbiting ASCII planet and closing message", signoff_frame),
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
