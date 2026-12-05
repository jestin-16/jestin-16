"""Generate animated ASCII SVG panels for Jestin's GitHub profile README."""
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parents[1] / "assets"

CSS = """<style>
text{font-family:'JetBrains Mono','SFMono-Regular',Consolas,monospace}
.bg{fill:#080d16}.frame{fill:none;stroke:#27364b;stroke-width:1.5}
.dim{fill:#7d8da5}.white{fill:#e6edf3}.blue{fill:#58a6ff}.green{fill:#3fb950}
.purple{fill:#d2a8ff}.red{fill:#ff7b72}.title{font-size:13px;letter-spacing:.4px}
.code{font-size:15px}.small{font-size:12px}.blink{animation:blink 1s steps(2,end) infinite}
.pulse{animation:pulse 1.8s ease-in-out infinite}.dash{stroke-dasharray:5 9;animation:dash 2.5s linear infinite}
.reveal{opacity:0;animation:reveal .5s ease-out forwards}
.bar{transform-box:fill-box;transform-origin:bottom;animation:level 1.15s ease-in-out infinite alternate}
.scan{animation:scan 5s linear infinite;opacity:.13}
@keyframes blink{50%{opacity:0}}@keyframes pulse{50%{opacity:.35}}
@keyframes dash{to{stroke-dashoffset:-56}}@keyframes reveal{to{opacity:1}}
@keyframes level{to{transform:scaleY(.25)}}@keyframes scan{to{transform:translateY(180px)}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;opacity:1!important}}
</style>"""


def panel(title: str, width: int, height: int, content: str) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">
{CSS}<rect class="bg" width="{width}" height="{height}" rx="15"/>
<rect class="frame" x="1" y="1" width="{width-2}" height="{height-2}" rx="14"/>
<circle cx="22" cy="21" r="5" class="red"/><circle cx="40" cy="21" r="5" fill="#d29922"/><circle cx="58" cy="21" r="5" class="green"/>
<text class="title dim" x="{width/2}" y="25" text-anchor="middle">{escape(title)}</text>
<path d="M14 39H{width-14}" stroke="#27364b"/>{content}</svg>'''

hero = '''
<text x="34" y="70" class="code blue">$ whoami</text>
<text x="34" y="96" class="code white reveal" style="animation-delay:.25s">Jestin Shaji</text>
<text x="34" y="121" class="small dim reveal" style="animation-delay:.45s">MCA student · Kerala, India</text>
<text x="34" y="160" class="code blue reveal" style="animation-delay:.65s">$ focus --now</text>
<text x="34" y="186" class="code green reveal" style="animation-delay:.85s">Java / Spring / APIs</text>
<text x="34" y="222" class="small dim">building useful software</text>
<text x="247" y="222" class="code green blink">▌</text>
<text x="530" y="79" class="small dim">.-------------------------------------.</text>
<text x="530" y="101" class="code blue">|  { }   &lt;/&gt;   [ ]   =&gt;   ::   ##  |</text>
<text x="530" y="123" class="code white">|   .-----.       .----------.       |</text>
<text x="530" y="145" class="code purple">|   | API | --&gt;  | database |       |</text>
<text x="530" y="167" class="code white">|   '-----'      '----------'       |</text>
<text x="530" y="189" class="small dim">'-------------------------------------'</text>
<path class="scan" d="M510 65H866" stroke="#58a6ff" stroke-width="2"/>'''

pipeline = '''
<text x="34" y="75" class="small dim">A REQUEST'S JOURNEY</text>
<text x="34" y="116" class="code blue">[ browser ]</text>
<text x="208" y="116" class="code dim">------&gt;</text>
<text x="312" y="116" class="code purple">[ web app ]</text>
<text x="487" y="116" class="code dim">------&gt;</text>
<text x="590" y="116" class="code green">[ REST API ]</text>
<text x="730" y="116" class="code dim">---&gt;</text>
<text x="785" y="116" class="code white">[ DB ]</text>
<path d="M135 126H811" stroke="#58a6ff" stroke-width="2" fill="none" class="dash"/>
<circle r="6" class="green pulse"><animateMotion dur="3.5s" repeatCount="indefinite" path="M135 126H811"/></circle>
<text x="34" y="167" class="small dim">design</text><text x="313" y="167" class="small dim">build</text>
<text x="591" y="167" class="small dim">validate</text><text x="785" y="167" class="small dim">deliver</text>
<text x="34" y="205" class="small blue">clean interfaces</text>
<text x="312" y="205" class="small purple">maintainable services</text>
<text x="590" y="205" class="small green">reliable data</text>'''

projects = '''
<text x="30" y="77" class="small dim">PROJECT</text><text x="522" y="77" class="small dim">STACK / FOCUS</text><text x="805" y="77" class="small dim">STATE</text>
<path d="M24 88H876M24 133H876M24 178H876M24 223H876" stroke="#27364b"/>
<text x="30" y="117" class="code white">01  Event management</text><text x="522" y="117" class="small blue">full-stack · scheduling</text>
<circle cx="820" cy="111" r="5" class="green pulse"/><text x="834" y="116" class="small green">build</text>
<text x="30" y="162" class="code white">02  Lab management DB</text><text x="522" y="162" class="small purple">SQL · data modeling</text>
<circle cx="820" cy="156" r="5" class="blue pulse"/><text x="834" y="161" class="small blue">design</text>
<text x="30" y="207" class="code white">03  Attendance automation</text><text x="522" y="207" class="small green">React · barcode</text>
<circle cx="820" cy="201" r="5" class="purple pulse"/><text x="834" y="206" class="small purple">build</text>
<text x="30" y="249" class="small dim">$ git status</text><text x="150" y="249" class="small green">● three ideas in progress</text>
<rect x="30" y="265" width="0" height="4" rx="2" class="blue"><animate attributeName="width" values="0;410;410;0" dur="5s" repeatCount="indefinite"/></rect>'''

equalizer = '''
<text x="32" y="70" class="small dim">FOCUS MIX  /  NOW PLAYING</text>
<text x="32" y="108" class="code white">♪  code, tea &amp; a good playlist</text>
<text x="32" y="143" class="small dim">low-fi loop</text>
<text x="32" y="181" class="code purple">~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~</text>
<text x="32" y="214" class="small green">[▶]</text><text x="72" y="214" class="small dim">focus mode enabled</text>'''
# Animated spectrum bars, staggered so the movement feels like an equalizer.
bars = []
levels = [25, 47, 34, 63, 42, 72, 31, 55, 39, 68, 29, 49, 36, 60, 27]
for i, h in enumerate(levels):
    x = 515 + i * 22
    delay = (i % 6) * .13
    bars.append(f'<rect x="{x}" y="{204-h}" width="12" height="{h}" rx="3" class="bar" fill="{["#58a6ff","#3fb950","#d2a8ff"][i%3]}" style="animation-delay:{delay}s"/>')
equalizer += ''.join(bars)

footer = '''
<text x="42" y="73" class="code blue">$ echo "thanks for stopping by"</text>
<text x="42" y="103" class="code white">Thanks for visiting my profile.</text>
<text x="42" y="133" class="small dim">Feel free to explore a project or say hello.</text>
<text x="42" y="171" class="code green">jestin@dev:~$</text><text x="180" y="171" class="code green blink">▌</text>
<text x="675" y="102" class="code purple">{ &lt;/&gt; }</text>
<text x="645" y="132" class="small dim">keep building</text>
<circle cx="775" cy="78" r="3" class="blue pulse"/><circle cx="824" cy="154" r="3" class="green pulse" style="animation-delay:.7s"/>
<circle cx="738" cy="174" r="2" class="purple pulse" style="animation-delay:1.2s"/>'''

for name, title, width, height, body in [
    ("ascii-hero.svg", "jestin@dev: ~/profile", 900, 290, hero),
    ("ascii-focus-pipeline.svg", "request-flow --watch", 900, 235, pipeline),
    ("ascii-projects-board.svg", "projects --status", 900, 285, projects),
    ("ascii-equalizer.svg", "lofi --playing", 900, 245, equalizer),
    ("ascii-footer.svg", "session --close", 900, 205, footer),
]:
    (OUT / name).write_text(panel(title, width, height, body), encoding="utf-8")
