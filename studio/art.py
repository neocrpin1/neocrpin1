"""Draws the images that only change when I change them: banner, ID card, dividers, tools and buttons.

Uses the cut-out photo and dots from my portfolio.  Run: python studio/art.py ../portfolio/public
Needs numpy, scipy, Pillow and fonttools.
"""
import base64, io, math, sys
from pathlib import Path

import numpy as np
from PIL import Image as Pic, ImageFilter
from scipy import ndimage

from kit import *

SRC = Path(sys.argv[1])
photo = Pic.open(SRC / "sahil-cutout.png").convert("RGBA")
dots = np.fromfile(SRC / "dots.bin", "<u2").reshape(-1, 3) / 65535


def purple(im, mix):
    """Colours the photo to match the panel, keeping its light and shade."""
    a = np.asarray(im).astype(float)
    light = (a[..., :3] @ [.3, .59, .11]) / 255
    light = np.clip((light - .10) / .62, 0, 1)
    stops = np.array([[13, 5, 44], [78, 44, 160], [206, 150, 226], [255, 240, 240]], float)
    tone = np.stack([np.interp(light, [0, .33, .68, 1], stops[:, c]) for c in range(3)], -1)
    a[..., :3] = a[..., :3] * (1 - mix) + tone * mix
    return Pic.fromarray(a.clip(0, 255).astype(np.uint8))


def data_uri(im, quality=84):
    b = io.BytesIO(); im.save(b, "WEBP", quality=quality, method=6)
    return "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode()


def banner():
    H = 400
    g = Image("banner", W, H, "Sahil Kumar, AI engineer in Hyderabad, India. I build AI systems and check they get it right.", 4)
    g.sky([(655, 215, 330, 280, "#7c5cf5", .95), (235, 95, 260, 150, "#8a3fb0", .6), (340, 400, 330, 150, "#2f49cf", .7), (60, 330, 200, 160, "#4a2bb0", .5)], stars=70, bokeh=12)

    # Photo with a soft light behind it, fading out at the bottom.
    pw = 418; k = pw / photo.width; ph = photo.height * k; px, py = W - pw, H - ph + 6
    pad = 60
    big = Pic.new("RGBA", (photo.width + pad * 2, photo.height + pad), (0, 0, 0, 0)); big.paste(photo, (pad, pad))
    alpha = np.asarray(big.getchannel("A"))
    halo = Pic.fromarray(alpha).filter(ImageFilter.GaussianBlur(26))
    glow = Pic.new("RGBA", big.size, (176, 140, 255, 0)); glow.putalpha(halo.point(lambda v: int(v * .85)))
    art = Pic.alpha_composite(glow, purple(big, .72))
    a = np.asarray(art).copy(); rows = np.linspace(0, 1, a.shape[0])
    a[..., 3] = (a[..., 3] * np.clip((1 - rows) / .17, 0, 1)[:, None]).astype(np.uint8)
    art = Pic.fromarray(a); art = art.resize((art.width * 9 // 10, art.height * 9 // 10), Pic.LANCZOS)

    # Dots gather into the portrait. Each group starts turned, stretched and pushed away.
    rng = np.random.default_rng(11)
    pick = dots[rng.choice(len(dots), 2900, replace=False)]
    cx, cy = px + pw * .5, py + ph * .52
    css, groups = [], []
    for i, part in enumerate(np.array_split(pick, 58)):
        tx, ty = rng.normal(-70, 62), rng.normal(-6, 32); turn = rng.uniform(-150, 150); size = rng.uniform(.35, 1.5); soon = rng.uniform(0, 5)
        far = f"translate({tx:.0f}px,{ty:.0f}px) rotate({turn:.0f}deg) scale({size:.2f})"
        near = f"translate({tx*.8:.0f}px,{ty*.7:.0f}px) rotate({turn*.72:.0f}deg) scale({size*.94:.2f})"
        css.append(f"@keyframes g{i}{{0%{{opacity:0;transform:{far}}}4%{{opacity:1}}{7+soon:.1f}%{{opacity:1;transform:{near};animation-timing-function:cubic-bezier(.6,0,.15,1)}}{17+soon:.1f}%,89%{{opacity:1;transform:none;animation-timing-function:cubic-bezier(.6,0,.8,.4)}}97%{{opacity:.9;transform:{near}}}100%{{opacity:0;transform:{far}}}}}")
        d = "".join(f"M{px + x*pw:.1f} {py + y*ph:.1f}h.01" for x, y, _ in part)
        colour = ("#ffffff", "#ffe6c9", "#d9c6ff", "#b79cff")[i % 4]
        groups.append(f'<path class="d" style="animation-name:g{i}" d="{d}" stroke="{colour}" stroke-width="{rng.uniform(1.1, 1.9):.1f}"/>')
    g.css += css
    g.css.append(f".d{{fill:none;stroke-linecap:round;transform-origin:{cx:.0f}px {cy:.0f}px;animation-duration:20s;animation-iteration-count:infinite;animation-fill-mode:both}}"
                 ".cloud{animation:cloud 20s infinite both}@keyframes cloud{0%,20%{opacity:1}28%,84%{opacity:0}89%,100%{opacity:1}}"
                 ".me{animation:me 20s infinite both}@keyframes me{0%,19%{opacity:0}27%,85%{opacity:1}91%,100%{opacity:0}}")
    g.add(f'<image class="me" x="{px - pad*k:.1f}" y="{py - pad*k:.1f}" width="{big.width*k:.1f}" height="{big.height*k:.1f}" href="{data_uri(art)}"/>')
    g.add(f'<g class="cloud" opacity="0">{"".join(groups)}</g>')

    # Bright specks along the outline.
    edge = (alpha > 128) & ~ndimage.binary_erosion(alpha > 128, iterations=3)
    ys, xs = np.nonzero(edge); inside = (ys < pad + photo.height * .84) & (xs < pad + photo.width - 6) & (xs > pad + 6)
    ys, xs = ys[inside], xs[inside]; order = rng.choice(len(xs), 560, replace=False)
    g.add('<g class="me">')
    for n, part in enumerate(np.array_split(order, 4)):
        d = "".join(f"M{px + (xs[j]-pad)*k + rng.normal(0,.9):.1f} {py + (ys[j]-pad)*k + rng.normal(0,.9):.1f}h.01" for j in part)
        g.add(f'<path class="tw" style="animation-delay:-{n*1.7:.1f}s;animation-duration:2.4s" d="{d}" fill="none" stroke="#fff" stroke-linecap="round" stroke-width="{(1.1,1.5,1.9,1.3)[n]}"/>')
    g.add("</g>")

    # The name appears one letter at a time.
    g.defs.append('<filter id="soft" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="7"/></filter><linearGradient id="under"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    g.css.append(".in{animation:in .7s ease-out both}@keyframes in{from{opacity:0}to{opacity:1}}.rise{animation:rise .9s ease-out both}@keyframes rise{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}.line{transform-origin:46px 0;animation:line 1.1s 1.9s ease-out both}@keyframes line{from{transform:scaleX(0)}to{transform:none}}")
    g.text(47, 98, "HI, I'M", "mono", 17, PINK, gap=5, extra='class="rise"')
    name, size, x = "Sahil Kumar", 72, 44
    g.text(x, 170, name, "serif", size, "#b79cff", extra='filter="url(#soft)" class="in" style="animation-delay:1.8s"')
    for i, c in enumerate(name):
        if c != " ": g.text(round(x, 1), 170, c, "serif", size, INK, extra=f'class="in" style="animation-delay:{.3+i*.14:.2f}s"')
        x += width(c, "serif", size)
    g.add('<rect class="line" x="46" y="192" width="350" height="1.6" fill="url(#under)"/>')
    g.text(47, 223, "AI ENGINEER · HYDERABAD, INDIA", "mono", 15, "#e6ddff", gap=1.2, extra='class="rise" style="animation-delay:2.1s"')
    g.text(47, 275, "I build AI systems and", "serif", 24, INK, extra='class="rise" style="animation-delay:2.5s"')
    g.text(47, 304, "check they get it right.", "serif", 24, INK, extra='class="rise" style="animation-delay:2.7s"')

    # A string of beads that moves like a wave.
    g.css.append(".b{animation:b 3.4s ease-in-out infinite alternate}@keyframes b{from{transform:translateY(-5px)}to{transform:translateY(6px)}}")
    for i in range(38):
        y = 354 + 9 * math.sin(i * .42) + 5 * math.sin(i * .19 + 1)
        g.add(f'<circle class="b" style="animation-delay:-{i*.17:.2f}s" cx="{30+i*10.4:.1f}" cy="{y:.1f}" r="{2.6 if i%3 else 3.4}" fill="#fff" opacity="{1-i*.018:.2f}"/>')
    for x, y, r, d in ((40, 48, 8, 0), (414, 60, 9, 1.4), (448, 330, 6, 2.2), (800, 40, 7, .8), (330, 36, 4, 3)): g.sparkle(x, y, r, delay=d)
    g.end_sky(); g.save()


def symbol(g, kind, x, y, ink):
    """Small drawings used beside the section names, about 34 px wide and centred on x, y."""
    line = f'fill="none" stroke="{ink}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
    if kind == "sparkle": g.sparkle(x - 3, y + 2, 14, ink); g.sparkle(x + 12, y - 11, 6, ink, 1.5)
    if kind == "chip":
        pins = "".join(f"M{x+o} {y-16}v5M{x+o} {y+11}v5M{x-16} {y+o}h5M{x+11} {y+o}h5" for o in (-6, 0, 6))
        g.add(f'<path {line} d="{pins}"/><rect x="{x-10}" y="{y-10}" width="20" height="20" rx="4" {line}/><rect class="tw" x="{x-4}" y="{y-4}" width="8" height="8" rx="1.5" fill="{ink}"/>')
    if kind == "links":
        p = [(-15, 6), (-6, -9), (4, 3), (14, -11), (13, 11)]
        g.add(f'<path {line} stroke-opacity=".6" d="M{p[0][0]+x} {p[0][1]+y}' + "".join(f"L{a+x} {b+y}" for a, b in p[1:4]) + f'M{p[2][0]+x} {p[2][1]+y}L{p[4][0]+x} {p[4][1]+y}"/>')
        for i, (a, b) in enumerate(p): g.add(f'<circle class="tw" style="animation-delay:-{i*.7:.1f}s" cx="{a+x}" cy="{b+y}" r="3.6" fill="{ink}"/>')
    if kind == "robot":
        g.add(f'<rect x="{x-13}" y="{y-8}" width="26" height="20" rx="6" {line}/><path {line} d="M{x} {y-8}v-6M{x-17} {y}v5M{x+17} {y}v5M{x-4} {y+7}h8"/><circle cx="{x}" cy="{y-15}" r="2.4" fill="{ink}"/>'
              f'<g class="tw"><circle cx="{x-5}" cy="{y}" r="2.4" fill="{ink}"/><circle cx="{x+5}" cy="{y}" r="2.4" fill="{ink}"/></g>')
    if kind == "globe":
        g.add(f'<circle cx="{x}" cy="{y}" r="14" {line}/><ellipse cx="{x}" cy="{y}" rx="6" ry="14" {line}/><path {line} d="M{x-14} {y}h28"/>')


def divider(name, title, kind):
    for theme, ink in (("dark", "#ffffff"), ("light", "#4a35b5")):
        g = Image(f"{name}-{theme}", W, 84, title); size = 32; half = width(title, "serif", size) / 2
        g.defs.append("".join(f'<linearGradient id="{i}" gradientUnits="userSpaceOnUse" x1="{a}" x2="{b}"><stop offset="0" stop-color="{ink}" stop-opacity="0"/><stop offset="1" stop-color="{ink}"/></linearGradient>' for i, a, b in (("l", 80, 425 - half - 30), ("r", 770, 425 + half + 30))))
        g.css.append(".go{animation:go 6s ease-in-out infinite alternate}.back{animation:back 6s ease-in-out infinite alternate}@keyframes go{from{transform:translateX(-46px)}}@keyframes back{from{transform:translateX(46px)}}")
        a, b = 425 - half - 30, 425 + half + 30
        g.add(f'<rect x="80" y="42" width="{a-80:.0f}" height="1.4" fill="url(#l)"/><rect x="{b:.0f}" y="42" width="{770-b:.0f}" height="1.4" fill="url(#r)"/>')
        g.add(f'<circle class="go" cx="{a-40:.0f}" cy="42.7" r="3.2" fill="{ink}"/><circle class="back" cx="{b+40:.0f}" cy="42.7" r="3.2" fill="{ink}"/>')
        g.text(425, 53, title, "serif", size, ink, "middle")
        symbol(g, kind, 40, 43, ink); symbol(g, kind, 810, 43, ink)
        for i, (x, y, r) in enumerate(((a - 8, 24, 4), (b + 6, 62, 4), (190, 62, 3), (655, 22, 3))): g.sparkle(round(x), y, r, ink, i * 1.1)
        g.save()


def about():
    H = 452
    g = Image("about", W, H, "ID card for Sahil Kumar, AI engineer, next to three projects: an AI agent with human approval, 604,386 records sorted with AI, and a support message sorter that is 96.4% right.", 9)
    g.sky([(175, 260, 260, 260, "#5b3be0", .8), (690, 70, 330, 200, "#8a3fb0", .55), (470, 460, 340, 150, "#2f49cf", .6)], stars=48, glint=.6)

    # The card hangs from a strap and swings a little.
    cx = 172
    g.css.append(f".swing{{transform-origin:{cx}px -60px;animation:swing 4.6s ease-in-out infinite alternate}}@keyframes swing{{from{{transform:rotate(-2.6deg)}}to{{transform:rotate(2.6deg)}}}}.eq{{animation:eq 1.6s ease-in-out infinite alternate}}@keyframes eq{{from{{transform:scaleY(.35)}}}}")
    g.defs.append(f'<linearGradient id="card" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2a1a7a"/><stop offset="1" stop-color="#0d0530"/></linearGradient><clipPath id="face"><rect x="{cx-68}" y="116" width="136" height="142" rx="16"/></clipPath><radialGradient id="lamp"><stop offset="0" stop-color="#7a5cf0"/><stop offset="1" stop-color="#160a45"/></radialGradient>')
    g.add('<g class="swing">')
    for s in (-1, 1):
        g.add(f'<path d="M{cx+s*46} -30L{cx+s*5} 68" stroke="#7257ee" stroke-width="15"/><path d="M{cx+s*46} -30L{cx+s*5} 68" stroke="#cbbcff" stroke-width="1.4" stroke-dasharray="2 7"/>')
    g.add(f'<rect x="{cx-15}" y="58" width="30" height="17" rx="4" fill="#a48dff"/><rect x="{cx-108}" y="72" width="216" height="354" rx="20" fill="url(#card)" stroke="#d8ccff" stroke-width="1.6"/><rect x="{cx-26}" y="81" width="52" height="6" rx="3" fill="#060214"/>')
    g.text(cx - 92, 107, "NEOCRPIN1", "mono", 11, PINK, gap=1); g.text(cx + 93, 107, "SINCE 2020", "mono", 11, QUIET, "end", gap=1)
    face = purple(photo.crop((150, 0, 750, 626)), .72).resize((408, 426), Pic.LANCZOS)
    g.add(f'<g clip-path="url(#face)"><rect x="{cx-68}" y="116" width="136" height="142" fill="url(#lamp)"/><image x="{cx-68}" y="116" width="136" height="142" href="{data_uri(face)}"/></g><rect x="{cx-68}" y="116" width="136" height="142" rx="16" fill="none" stroke="#e5dcff" stroke-width="1.4"/>')
    g.text(cx, 298, "Sahil Kumar", "serif", 31, INK, "middle"); g.text(cx, 324, "AI ENGINEER", "mono", 14, PINK, "middle", gap=1.6); g.text(cx, 346, "HYDERABAD, INDIA", "mono", 11.5, QUIET, "middle", gap=1.4)
    symbol(g, "chip", cx - 72, 390, "#e9e2ff")
    for i in range(20):
        h = 10 + 20 * abs(math.sin(i * 1.3) * math.cos(i * .37 + .6)); x = cx - 40 + i * 6.8
        g.add(f'<rect class="eq" style="animation-delay:-{i*.23:.2f}s;transform-origin:0 406px" x="{x:.1f}" y="{406-h:.1f}" width="4" height="{h:.1f}" rx="1" fill="#cbbcff"/>')
    g.add("</g>")

    x = 326
    g.text(x, 48, "SELECTED PROJECTS", "mono", 13.5, PINK, gap=2.2); g.text(x, 88, "What I've been building.", "serif", 37, INK)
    items = [("agent", "AI agent with human approval", ["Creates complete records from a chat.", "A person approves every one."], "CLAUDE API · MCP · PYTHON"),
             ("tree", "604,386 records sorted with AI", ["546,111 placed in a category tree. It said", "nothing fitted the other 58,275."], "GEMINI FLASH · PROMPT CACHING"),
             ("sort", "Support message sorter", ["96.4% right on 3,051 messages it had", "never seen. Asks a person when unsure."], "PYTHON · SCIKIT-LEARN")]
    for i, (kind, title, lines, made) in enumerate(items):
        y = 108 + i * 110; g.glass(x, y, 500, 100)
        ix, iy = x + 42, y + 50; line = 'fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"'
        g.add(f'<rect x="{ix-25}" y="{iy-25}" width="50" height="50" rx="13" fill="#6a4df0" fill-opacity=".38"/>')
        if kind == "agent": g.add(f'<path {line} d="M{ix-14} {iy-12}h28v18h-16l-7 7v-7h-5z"/><path class="tw" {line} d="M{ix-6} {iy-3}l4 4 8-8"/>')
        if kind == "tree": g.add(f'<path {line} d="M{ix} {iy-8}v7M{ix-13} {iy+6}v-7h26v7M{ix} {iy-1}v7"/><g class="tw" fill="#fff"><circle cx="{ix}" cy="{iy-12}" r="4"/><circle cx="{ix-13}" cy="{iy+10}" r="4"/><circle cx="{ix}" cy="{iy+10}" r="4"/><circle cx="{ix+13}" cy="{iy+10}" r="4"/></g>')
        if kind == "sort": g.add(f'<path {line} d="M{ix-14} {iy}h8M{ix-6} {iy}l8-10h10M{ix-6} {iy}h18M{ix-6} {iy}l8 10h10"/><circle class="tw" cx="{ix-15}" cy="{iy}" r="4" fill="#fff"/>')
        g.text(x + 84, y + 27, title, "bold", 17.5, INK)
        for n, s in enumerate(lines): g.text(x + 84, y + 48 + n * 18, s, "sans", 14.5, TEXT)
        g.text(x + 84, y + 88, made, "mono", 11, "#c9b6ff", gap=.8)
    g.end_sky(); g.save()


def tools():
    rows = [("AI", [("claude", "Claude API"), ("modelcontextprotocol", "MCP"), ("googlegemini", "Gemini"), (None, "Custom GPTs"), (None, "AI agents"), (None, "Prompt engineering")]),
            ("CODE", [("python", "Python"), (None, "SQL"), ("typescript", "TypeScript"), ("react", "React"), ("git", "Git"), ("github", "GitHub")]),
            ("DATA", [("pandas", "pandas"), ("scikitlearn", "scikit-learn"), (None, "Excel automation"), (None, "Data validation")]),
            ("APIS AND SHIPPING", [("fastapi", "FastAPI"), ("flask", "Flask"), ("openapiinitiative", "OpenAPI"), (None, "REST APIs"), ("docker", "Docker"), (None, "Playwright")])]
    H = 96 + len(rows) * 74 + 8
    g = Image("tools", W, H, "Tools I use. " + ". ".join(f"{t}: {', '.join(n for _, n in r)}" for t, r in rows), 21)
    g.sky([(120, 60, 330, 220, "#5b3be0", .6), (780, 330, 330, 240, "#8a3fb0", .5), (420, 420, 300, 130, "#2f49cf", .5)], stars=40, bokeh=7, glint=.45)
    g.add('<rect x="30" y="26" width="46" height="46" rx="12" fill="#6a4df0" fill-opacity=".38" stroke="#7d68e8" stroke-opacity=".5"/>')
    for i, (x, y) in enumerate(((41, 37), (55, 37), (41, 51), (55, 51))): g.add(f'<rect class="tw" style="animation-delay:-{i*.9}s" x="{x}" y="{y}" width="10" height="10" rx="3" fill="#fff"/>')
    g.text(92, 44, "WHAT I WORK WITH", "mono", 12.5, PINK, gap=2); g.text(92, 69, "AI Agents & Tools", "bold", 23, INK)
    g.add('<rect x="30" y="88" width="790" height="1" fill="#7d68e8" opacity=".35"/>')
    n = 0
    for r, (title, items) in enumerate(rows):
        y = 114 + r * 74; g.text(31, y, title, "mono", 12, "#c9b6ff", gap=1.6); x = 30
        for logo, label in items:
            w = width(label, "sans", 15.5) + (52 if logo else 32)
            g.add(f'<rect x="{x:.1f}" y="{y+11}" width="{w:.1f}" height="36" rx="18" fill="#1a0d52" fill-opacity=".85" stroke="#8b74f5" stroke-opacity=".55"/><rect class="lit" style="animation-delay:{n*.32:.2f}s" x="{x:.1f}" y="{y+11}" width="{w:.1f}" height="36" rx="18" fill="#a48dff" opacity="0"/>')
            if logo: g.icon(logo, x + 14, y + 20.5, 17)
            g.text(round(x + (38 if logo else 16), 1), y + 34.5, label, "sans", 15.5, INK); x += w + 10; n += 1
        assert x < W - 20, title
    g.css.append(f".lit{{animation:lit {n*.32+2:.1f}s infinite}}@keyframes lit{{0%{{opacity:0}}4%{{opacity:.4}}13%,100%{{opacity:0}}}}")
    g.end_sky(); g.save()


def button(name, label, kind):
    w = round(width(label, "bold", 17) + 76)
    g = Image(name, w, 54, label, 3)
    g.sky([(w * .3, 10, w * .6, 46, "#7c5cf5", .9), (w * .9, 54, w * .5, 40, "#8a3fb0", .7)], stars=0, bokeh=0, radius=27)
    line = 'fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
    if kind == "globe": g.add(f'<circle cx="33" cy="27" r="9" {line}/><ellipse cx="33" cy="27" rx="4" ry="9" {line}/><path {line} d="M24 27h18"/>')
    if kind == "play": g.add('<path d="M27 18l15 9-15 9z" fill="#fff"/>')
    if kind == "in": g.add(f'<rect x="24" y="18" width="18" height="18" rx="4" {line}/><path {line} d="M29 26v6M33.500 32v-6M33.500 28.500q3.500-4 4 0v3.500"/><circle cx="29" cy="22.600" r="1.300" fill="#fff"/>')
    g.text(52, 33, label, "bold", 17, INK); g.end_sky(27); g.save()


banner(); about(); tools()
for args in (("about-title", "About", "sparkle"), ("stats-title", "GitHub Stats & Graphs", "chip"), ("commits-title", "Commit Constellation", "links"), ("tools-title", "AI Agents & Tools", "robot"), ("connect-title", "Connect", "globe")): divider(*args)
button("portfolio", "Portfolio", "globe"); button("demo", "Try the message sorter", "play"); button("linkedin", "LinkedIn", "in")
