"""Generate small animated terminal panels used by the profile README."""
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
ART = {
    "ascii-hero.svg": ("jestin@dev: ~/profile", [
        ("$ whoami", "#58a6ff"),
        ("Jestin Shaji · MCA student", "#e6edf3"),
        ("$ focus --current", "#58a6ff"),
        ("Java · Spring Boot · full-stack", "#3fb950"),
        ("$ build --ship", "#58a6ff"),
        ("[██████████████████] 100%", "#d2a8ff"),
    ]),
    "ascii-focus-pipeline.svg": ("request-flow --watch", [
        ("browser  ──▶  web app  ──▶  REST API", "#58a6ff"),
        ("                         │", "#484f58"),
        ("                         ▼", "#3fb950"),
        ("                 service + database", "#e6edf3"),
        ("                         │", "#484f58"),
        ("                         └──▶ response", "#d2a8ff"),
    ]),
    "ascii-terminal.svg": ("jestin@dev: ~/about", [
        ("$ cat profile.txt", "#58a6ff"),
        ("MCA student · Kerala, India", "#e6edf3"),
        ("Backend + full-stack developer", "#3fb950"),
        ("Java · Spring · REST APIs", "#d2a8ff"),
        ("$ status --open-to internships", "#58a6ff"),
    ]),
    "ascii-divider.svg": ("─────────────────────── ✦ ───────────────────────", [
        ("build · learn · share", "#8b949e"),
    ]),
    "ascii-wave-divider.svg": ("signal --visualize", [
        ("~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~", "#58a6ff"),
        ("  ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~", "#3fb950"),
    ]),
    "ascii-equalizer.svg": ("lofi --playing", [
        ("♪  ▂ ▅ ▃ ▇ ▄ ▆ ▂ ▅ ▇ ▃ ▄ ▆ ▂ ▅ ▃ ▇  ♪", "#d2a8ff"),
        ("    audio / focus / repeat", "#8b949e"),
    ]),
    "ascii-projects-board.svg": ("projects --status", [
        ("┌─ event management ────────┐  ● active", "#58a6ff"),
        ("├─ lab management database ┤  ● designed", "#3fb950"),
        ("└─ attendance automation ──┘  ● building", "#d2a8ff"),
        ("       code  ·  learn  ·  improve", "#8b949e"),
    ]),
    "ascii-footer.svg": ("session --close", [
        ("╭────────────────────────────────────────────╮", "#484f58"),
        ("│  Thanks for stopping by. See you in the repo! │", "#e6edf3"),
        ("╰────────────────────────────────────────────╯", "#484f58"),
        ("$ _", "#3fb950"),
    ]),
}

STYLE = """<style>
text{font-family:'JetBrains Mono','SFMono-Regular',Consolas,monospace}
.panel{fill:#0d1117;stroke:#30363d;stroke-width:1.4}
.title{fill:#8b949e;font-size:12px}.dot{animation:pulse 1.8s ease-in-out infinite}
.cursor{animation:blink 1s steps(2,start) infinite}
.scan{animation:scan 5s linear infinite;opacity:.18}
@keyframes pulse{50%{opacity:.35}}@keyframes blink{to{visibility:hidden}}
@keyframes scan{from{transform:translateY(0)}to{transform:translateY(100px)}}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}
</style>"""

for filename, (title, rows) in ART.items():
    width, height = 860, 54 + len(rows) * 24
    body = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">',
            STYLE, f'<rect class="panel" x="1" y="1" width="{width-2}" height="{height-2}" rx="12"/>',
            '<circle class="dot" cx="22" cy="21" r="5" fill="#ff7b72"/>',
            '<circle cx="40" cy="21" r="5" fill="#d29922"/>',
            '<circle cx="58" cy="21" r="5" fill="#3fb950"/>',
            f'<text class="title" x="{width/2}" y="25" text-anchor="middle">{escape(title)}</text>',
            f'<rect class="scan" x="0" y="45" width="{width}" height="2" fill="#58a6ff"/>']
    for i, (row, color) in enumerate(rows):
        y = 58 + i * 24
        cls = ' class="cursor"' if row.endswith('_') else ''
        body.append(f'<text{cls} x="28" y="{y}" fill="{color}" font-size="15">{escape(row)}</text>')
    body.append('</svg>')
    (ROOT / 'assets' / filename).write_text('\n'.join(body) + '\n', encoding='utf-8')
