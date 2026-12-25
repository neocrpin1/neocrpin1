"""Shared pieces for the profile images: fonts, colours, panels and stars.

GitHub shows these as plain images, so nothing can be loaded from outside.
Letters are drawn as shapes, so they look the same everywhere.
"""
import random, re
from html import escape
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets"
W = 850
INK, TEXT, QUIET, PINK, LINE = "#ffffff", "#d3cdf2", "#a59dd0", "#e2c4ff", "#5b4bb0"
VIOLET, TEAL, AMBER = "#9b87ff", "#35b3ab", "#cf8726"
FONTS = {"serif": "ProfileSerif", "mono": "ProfileMono", "sans": "ProfileSans", "bold": "ProfileSansBold"}
LOADED = {k: TTFont(HERE / "fonts" / f"{v}.ttf") for k, v in FONTS.items()}


def width(s, font, size, gap=0):
    f = LOADED[font]
    cmap, widths = f.getBestCmap(), f["hmtx"]
    return sum(widths[cmap[ord(c)]][0] for c in s) * size / f["head"].unitsPerEm + gap * len(s)


class Image:
    def __init__(self, name, w, h, label, seed=1):
        self.name, self.w, self.h, self.label = name, w, h, label
        self.body, self.defs, self.css, self.letters, self.ids = [], [], [], {}, {}
        self.rng = random.Random(seed)

    def add(self, s):
        self.body.append(s)

    def text(self, x, y, s, font="sans", size=15, fill=TEXT, anchor="start", gap=0, extra=""):
        f = LOADED[font]; k = size / f["head"].unitsPerEm; cmap, glyphs, at, uses = f.getBestCmap(), f.getGlyphSet(), 0, []
        for c in s:
            name = cmap[ord(c)]
            if (font, name) not in self.letters:
                pen = SVGPathPen(glyphs); glyphs[name].draw(pen); self.letters[font, name] = pen.getCommands()
            if self.letters[font, name]:
                uses.append(f'<use href="#{font[:2]}{ord(c)}" x="{at:.0f}"/>')
                self.ids[font, name] = f"{font[:2]}{ord(c)}"
            at += f["hmtx"][name][0] + gap / k
        x -= {"start": 0, "middle": .5, "end": 1}[anchor] * (at * k - gap)
        # The outer group carries any animation, the inner one the position.
        self.add(f'<g fill="{fill}" {extra}><g transform="translate({x:.1f} {y:.1f}) scale({k:.5f} {-k:.5f})">{"".join(uses)}</g></g>')

    def sky(self, blobs, stars=46, bokeh=9, radius=16, glint=1):
        """The galaxy background: a dark panel, soft clouds of colour, blurred lights and stars."""
        w, h, r = self.w, self.h, self.rng
        self.defs.append(f'<clipPath id="panel"><rect width="{w}" height="{h}" rx="{radius}"/></clipPath>'
                         '<linearGradient id="base" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0c0526"/><stop offset=".55" stop-color="#150a42"/><stop offset="1" stop-color="#0a0422"/></linearGradient>'
                         '<radialGradient id="bokeh"><stop offset="0" stop-color="#c79bff" stop-opacity=".55"/><stop offset="1" stop-color="#a06bff" stop-opacity="0"/></radialGradient>')
        self.add(f'<g clip-path="url(#panel)"><rect width="{w}" height="{h}" fill="url(#base)"/>')
        for i, (x, y, rx, ry, colour, o) in enumerate(blobs):
            self.defs.append(f'<radialGradient id="c{i}"><stop offset="0" stop-color="{colour}" stop-opacity="{o}"/><stop offset=".5" stop-color="{colour}" stop-opacity="{o*.42:.2f}"/><stop offset="1" stop-color="{colour}" stop-opacity="0"/></radialGradient>')
            self.add(f'<ellipse class="drift" style="animation-delay:-{i*5}s" cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="url(#c{i})"/>')
        for _ in range(bokeh):
            self.add(f'<circle class="tw" style="animation-delay:-{r.random()*6:.1f}s;animation-duration:6s" cx="{r.uniform(0,w):.0f}" cy="{r.uniform(0,h):.0f}" r="{r.uniform(9,20):.0f}" fill="url(#bokeh)"/>')
        for i in range(stars):
            self.add(f'<circle cx="{r.uniform(0,w):.0f}" cy="{r.uniform(0,h):.0f}" r="{r.choice((.6,.8,1.1,1.4))}" fill="#fff" opacity="{r.uniform(.35,.95)*glint:.2f}"/>')
        self.css.append(".drift{animation:drift 22s ease-in-out infinite alternate}@keyframes drift{from{transform:translate(-14px,-6px)}to{transform:translate(16px,8px)}}")

    def end_sky(self, radius=16):
        self.add(f'</g><rect x=".5" y=".5" width="{self.w-1}" height="{self.h-1}" rx="{radius}" fill="none" stroke="#6a55d8" stroke-opacity=".45"/>')

    def glass(self, x, y, w, h, r=12):
        """A darker see-through box with a light line along its top."""
        if "shine" not in "".join(self.defs):
            self.defs.append('<linearGradient id="shine"><stop offset="0" stop-color="#cdbcff"/><stop offset="1" stop-color="#cdbcff" stop-opacity="0"/></linearGradient>')
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="#090320" fill-opacity=".68" stroke="#7d68e8" stroke-opacity=".32"/>'
                 f'<rect x="{x+r}" y="{y-.5}" width="{w*.55:.0f}" height="1.5" fill="url(#shine)"/>')

    def sparkle(self, x, y, r, fill="#fff", delay=0.0):
        k = r * .16
        p = f"M{x:g} {y-r:g}Q{x+k:g} {y-k:g} {x+r:g} {y:g}Q{x+k:g} {y+k:g} {x:g} {y+r:g}Q{x-k:g} {y+k:g} {x-r:g} {y:g}Q{x-k:g} {y-k:g} {x:g} {y-r:g}Z"
        self.add(f'<path class="tw" style="animation-delay:-{delay:g}s" d="{p}" fill="{fill}"/>')

    def icon(self, name, x, y, size, fill="#fff"):
        """A tool logo from Simple Icons (CC0)."""
        d = re.search(r'<path d="([^"]+)"', (HERE / "icons" / f"{name}.svg").read_text(encoding="utf-8")).group(1)
        self.add(f'<path transform="translate({x:g} {y:g}) scale({size/24:g})" d="{d}" fill="{fill}"/>')

    def save(self):
        self.defs += [f'<path id="{i}" d="{self.letters[k]}"/>' for k, i in sorted(self.ids.items())]
        css = (".tw{animation:tw 3.6s ease-in-out infinite alternate}@keyframes tw{from{opacity:.35}to{opacity:1}}" + "".join(self.css)
               + "@media(prefers-reduced-motion:reduce){*{animation:none!important}}")
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" aria-label="{escape(self.label, True)}">'
               f'<defs>{"".join(self.defs)}</defs><style>{css}</style>{"".join(self.body)}</svg>')
        OUT.mkdir(exist_ok=True)
        (OUT / f"{self.name}.svg").write_text(svg, encoding="utf-8", newline="\n")
        print(f"{self.name}.svg {len(svg)//1024} KB")
