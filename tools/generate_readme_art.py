"""Render frame-by-frame ASCII art animations for the GitHub profile README.

Requires FFmpeg with the drawtext filter and an installed monospace font.
"""
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
FFMPEG = shutil.which("ffmpeg")
if not FFMPEG:
    raise SystemExit("FFmpeg is required to render the ASCII GIFs")

font = subprocess.check_output(["fc-match", "-f", "%{file}", "monospace"], text=True).strip()


def box(title, lines):
    width = 100
    top = "+" + "-" * (width - 2) + "+"
    heading = "| " + title.center(width - 4) + " |"
    rows = [top, heading, "|" + "-" * (width - 2) + "|"]
    rows.extend("| " + line[:width - 4].ljust(width - 4) + " |" for line in lines)
    rows.append(top)
    return "\n".join(rows)


def coder(frame):
    eyes = ["o  o", "-  -", "o  o", "o  o", "-  -", "o  o"][frame]
    hands = ["\\\\|/", "\\\\|_", "\\\\|/", "_ |/", "\\\\|/", "\\\\|_"][frame]
    dots = [".", "..", "...", "....", "...", ".."][frame]
    return box("jestin@dev: ~/profile", [
        "",
        "       .------.                         $ whoami",
        f"       | {eyes} |                         Jestin Shaji",
        "       |  __  |                         MCA student / Kerala, India",
        "        '----'                          $ focus --current",
        f"        {hands}                           Java / Spring / REST APIs",
        "       / |==| \\                         building useful software",
        "      /__|__|__\\                        open to internships",
        "         /  \\                           [typing" + dots + "]",
        "        /____\\",
        "",
        "   .----------------------------------------------.",
        "   | learn something  /  build something  / repeat |",
        "   '----------------------------------------------'",
        "",
    ])


def pipeline(frame):
    positions = [0, 1, 2, 3, 4, 5]
    pos = positions[frame]
    track = list("     o     ")
    track[pos] = "*"
    return box("request-flow --watch", [
        "",
        "  [ browser ] ------ [ web app ] ------ [ REST API ] ------ [ database ]",
        "       |                 |                   |                    |",
        "       +-----------------+-------------------+--------------------+",
        "       " + "".join(track) + "  request / response in motion",
        "",
        "  browser  :  interface and interaction",
        "  web app  :  application logic",
        "  REST API :  clear service boundaries",
        "  database :  structured, reliable data",
        "",
        "  design  ->  build  ->  validate  ->  improve",
        "",
    ])


def projects(frame):
    n = [1, 3, 5, 7, 9, 11][frame]
    bar = "[" + "#" * n + "." * (12 - n) + "]"
    return box("projects --status", [
        "",
        "  EVENT MANAGEMENT       full-stack / scheduling",
        "  LAB MANAGEMENT         SQL / relational design",
        "  ATTENDANCE TOOL        React / barcode scanning",
        "",
        "  $ build --progress",
        "  " + bar + "  active learning, one step at a time",
        "",
        "  code  ->  learn  ->  refine  ->  ship",
        "",
    ])


def equalizer(frame):
    levels = [
        "  |||  |  ||||   ||  |  |||  |  ||||  ||",
        " || || ||  |||  |||| ||  || ||  ||   ||||",
        "||||  ||| ||  ||  || |||| ||| ||  ||  ||",
        " ||  |||| |||| |||  || ||  |||| ||||  |||",
        "  |||| ||  ||  ||||| ||||  ||  || ||||  ||",
        " ||  ||| ||||  || |||  |||| ||| ||  |||| |||",
    ]
    bars = levels[frame]
    return box("lofi --playing", [
        "",
        "  *  coding playlist / focus mode",
        "",
        "      " + bars,
        "      " + bars.replace("|", "#"),
        "      " + bars,
        "",
        "  tea nearby. headphones on. one task at a time.",
        "",
    ])


def signoff(frame):
    tails = [".", "..", "...", "....", "...", ".."]
    return box("session --close", [
        "",
        "  Thanks for stopping by!",
        "  Feel free to explore a project or say hello.",
        "",
        "  github.com/jestin-16",
        "",
        "  jestin@dev:~$ exit" + tails[frame],
        "",
        "        [ keep building ]",
        "",
    ])


animations = {
    "ascii-coder.gif": coder,
    "ascii-pipeline.gif": pipeline,
    "ascii-projects.gif": projects,
    "ascii-lofi.gif": equalizer,
    "ascii-signoff.gif": signoff,
}

with tempfile.TemporaryDirectory(prefix="ascii-readme-") as tmp:
    temp = Path(tmp)
    for filename, make_frame in animations.items():
        frame_dir = temp / Path(filename).stem
        frame_dir.mkdir()
        for index in range(6):
            text_file = frame_dir / f"frame-{index}.txt"
            image_file = frame_dir / f"frame-{index:02d}.png"
            text_file.write_text(make_frame(index) + "\n", encoding="ascii")
            vf = (
                f"drawtext=fontfile={font}:textfile={text_file}:"
                "fontsize=14:fontcolor=0x9AFCA3:x=30:y=12:line_spacing=3:fix_bounds=1"
            )
            height = len(make_frame(index).splitlines()) * 19 + 20
            subprocess.run([
                FFMPEG, "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                f"color=c=0x080D12:s=900x{height}:d=1", "-vf", vf, "-frames:v", "1",
                str(image_file),
            ], check=True)
        out = ASSETS / filename
        subprocess.run([
            FFMPEG, "-loglevel", "error", "-y", "-framerate", "4", "-i",
            str(frame_dir / "frame-%02d.png"), "-vf",
            "split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse",
            "-loop", "0", str(out),
        ], check=True)

# Remove the earlier terminal-card illustrations; the README now uses actual GIFs
# made from changing ASCII text frames.
for old in ASSETS.glob("ascii-*.svg"):
    old.unlink()
