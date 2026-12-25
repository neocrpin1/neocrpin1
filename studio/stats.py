"""Draws the two images that change by themselves: the stats and the year of commits.

Reads only public GitHub pages.  Run: python studio/stats.py
A GitHub Action runs this every day (.github/workflows/refresh.yml). Needs fonttools.
"""
import json, math, os, re, urllib.request
from datetime import date

from kit import *

USER = "neocrpin1"
# From the tests of my support message sorter (results.json in that project), at "at least 80% sure".
SORTER = [("Sorted, and right", 2784, VIOLET), ("Passed to a person", 243, TEAL), ("Sorted, but wrong", 24, AMBER)]
# From my work project, https://sahilkumar-dev.vercel.app/projects/ai-data-sorting
RECORDS = [("Placed in a category", 546111, VIOLET), ("Said nothing fitted", 58275, TEAL)]


def read(url):
    head = {"User-Agent": "profile-images"}
    if url.startswith("https://api.github.com") and os.environ.get("GITHUB_TOKEN"):
        head["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=head), timeout=40) as r:
        return r.read().decode()


def collect():
    page = read(f"https://github.com/users/{USER}/contributions")
    days = {}
    for cell in re.findall(r"<td[^>]*data-date[^>]*>", page):
        key = re.search(r'\bid="([^"]+)"', cell).group(1)
        days[key] = [date.fromisoformat(re.search(r'data-date="([^"]+)"', cell).group(1)), None]
    for key, words in re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>\s*([^<]+)<', page):
        if key in days:
            n = re.match(r"([\d,]+|No) contribution", words)
            days[key][1] = 0 if n.group(1) == "No" else int(n.group(1).replace(",", ""))
    days = sorted(days.values())
    total = int(re.search(r"([\d,]+)\s+contributions?\s+in the last year", page).group(1).replace(",", ""))
    # If GitHub changes its page, stop here and leave the old images alone.
    assert len(days) > 360 and all(n is not None for _, n in days) and sum(n for _, n in days) == total, "could not read the contributions"
    repos = json.loads(read(f"https://api.github.com/users/{USER}/repos?per_page=100"))
    languages = {r["language"] for r in repos if r["language"] and not r["fork"]}
    return days, total, len(repos), sorted(languages)


def box(g, x, y, w, h, small, title):
    g.glass(x, y, w, h); g.text(x + 20, y + 29, small, "mono", 11, PINK, gap=1.2); g.text(x + 20, y + 54, title, "serif", 23, INK)


def curve(g, key, x, y, w, h, values, labels, note):
    """An area chart with its highest or last point named."""
    top = max(4, math.ceil(max(values) / 4) * 4); left, base = x + 44, y + h - 34; wide, tall = w - 68, h - 118
    px = [left + wide * i / (len(values) - 1) for i in range(len(values))]; py = [base - tall * v / top for v in values]
    for i in range(3):
        v = top * i // 2; yy = base - tall * i / 2
        g.add(f'<rect x="{left}" y="{yy:.1f}" width="{wide}" height="1" fill="#8b74f5" opacity="{.5 if i == 0 else .18}"/>'); g.text(left - 9, yy + 4, str(v), "mono", 11, QUIET, "end")
    path = "M" + "L".join(f"{a:.1f} {b:.1f}" for a, b in zip(px, py))
    g.add(f'<path class="fill" d="{path}L{px[-1]:.1f} {base}L{px[0]:.1f} {base}Z" fill="url(#area)"/><path class="draw" pathLength="100" d="{path}" fill="none" stroke="#b9a6ff" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>')
    for i, s in labels: g.text(px[i], base + 20, s, "mono", 11, QUIET, "middle")
    i, words = note; end = px[i] > x + w * .6
    g.add(f'<circle class="tw" cx="{px[i]:.1f}" cy="{py[i]:.1f}" r="8" fill="#b9a6ff" fill-opacity=".4"/><circle cx="{px[i]:.1f}" cy="{py[i]:.1f}" r="4.4" fill="#fff" stroke="#0f0730" stroke-width="2"/>')
    g.text(px[i] + (-13 if end else 13), py[i] + 4, words, "bold", 13, INK, "end" if end else "start")


def ring(g, x, y, r, parts, big, small):
    whole = sum(p[1] for p in parts); at = 0; around = 2 * math.pi * r
    g.add(f'<circle cx="{x}" cy="{y}" r="{r-11}" fill="url(#area)" opacity=".8"/>')
    for i, (_, v, colour) in enumerate(parts):
        size = max(v / whole * around - 2, 2)
        g.add(f'<circle class="turn" style="animation-delay:{i*.15:.2f}s" cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{colour}" stroke-width="15" stroke-dasharray="{size:.1f} {around-size:.1f}" stroke-dashoffset="{-at:.1f}" transform="rotate(-90 {x} {y})"/>')
        at += v / whole * around
    g.text(x, y + 7, big, "serif", 27, INK, "middle"); g.text(x, y + 23, small, "mono", 9, QUIET, "middle", gap=1)


def legend(g, x, end, y, parts):
    whole = sum(p[1] for p in parts)
    for i, (name, v, colour) in enumerate(parts):
        yy = y + i * 28; share = v / whole * 100
        g.add(f'<rect x="{x}" y="{yy-10}" width="11" height="11" rx="3" fill="{colour}"/>'); g.text(x + 19, yy, name, "sans", 14, INK)
        g.text(end, yy, "<1%" if share < 1 else f"{share:.0f}%", "mono", 13, TEXT, "end")


def stats(days, total, repos, languages):
    H = 600
    active = sum(n > 0 for _, n in days)
    months = {}
    for d, n in days: months[(d.year, d.month)] = months.get((d.year, d.month), 0) + n
    keys = sorted(months)[-12:]; by_month = [months[k] for k in keys]; name = lambda k: date(k[0], k[1], 1).strftime("%b")
    running, add = [], 0
    for _, n in days: add += n; running.append(add)
    g = Image("stats", W, H, f"My GitHub in numbers: {total} contributions on {active} days in the last 12 months, {repos} public repositories, {len(languages)} main languages.", 14)
    g.sky([(425, 210, 300, 190, "#5b3be0", .75), (790, 560, 330, 260, "#8a3fb0", .55), (90, 480, 280, 220, "#2f49cf", .5)], stars=40, bokeh=8, glint=.5)
    g.defs.append('<linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9b87ff" stop-opacity=".75"/><stop offset="1" stop-color="#9b87ff" stop-opacity=".04"/></linearGradient>')
    g.css.append(".draw{stroke-dasharray:100;animation:draw 2.6s ease-in-out both}@keyframes draw{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}.fill{animation:show 1.4s 1.6s both}@keyframes show{from{opacity:0}}.turn{animation:show 1s both}")
    tiles = [("CONTRIBUTIONS", total, "last 12 months"), ("ACTIVE DAYS", active, "last 12 months"), ("PUBLIC REPOS", repos, "on GitHub"), ("LANGUAGES", len(languages), "across my repos"), ("MEMBER SINCE", 2020, "on GitHub")]
    for i, (small, n, under) in enumerate(tiles):
        x = 22 + i * 163; g.glass(x, 22, 154, 102); g.text(x + 15, 47, small, "mono", 11, PINK, gap=.6); g.text(x + 14, 86, str(n), "serif", 37, INK); g.text(x + 15, 109, under, "sans", 13, TEXT)
    peak = by_month.index(max(by_month))
    box(g, 22, 138, 397, 226, "ACTIVITY · LAST 12 MONTHS", "Contributions per month")
    curve(g, "m", 22, 138, 397, 226, by_month, [(i, name(keys[i])) for i in (0, 4, 8, 11)], (peak, f"{by_month[peak]} in {name(keys[peak])}"))
    box(g, 431, 138, 397, 226, "ACTIVITY · LAST 12 MONTHS", "Adding up over the year")
    last = len(days) - 1; curve(g, "r", 431, 138, 397, 226, running, [(i, days[i][0].strftime("%b")) for i in (0, last // 3, last * 2 // 3, last)], (last, f"{total} so far"))
    box(g, 22, 378, 397, 184, f"FROM WORK · {sum(v for _, v, _ in RECORDS):,} RECORDS", "What my AI sorting did"); ring(g, 92, 500, 42, RECORDS, "604K", "RECORDS"); legend(g, 172, 396, 486, RECORDS)
    n = sum(v for _, v, _ in SORTER)
    box(g, 431, 378, 397, 184, f"TESTED ON {n:,} MESSAGES", "What my message sorter does"); ring(g, 501, 500, 42, SORTER, "80%", "SURE"); legend(g, 581, 805, 478, SORTER)
    g.text(828, 584, "GITHUB NUMBERS REFRESH DAILY", "mono", 10.5, QUIET, "end", gap=1)
    g.end_sky(); g.save()


def commits(days, total):
    H = 262; step, x0, y0, loop = 14.9, 30, 100, 14
    first = days[0][0]; shift = (first.weekday() + 1) % 7
    spot = lambda d: (x0 + ((d - first).days + shift) // 7 * step, y0 + ((d - first).days + shift) % 7 * step)
    busy = [(d, n) for d, n in days if n]; most = max(busy, key=lambda i: i[1]); weeks = ((days[-1][0] - first).days + shift) // 7 + 1
    end = x0 + weeks * step
    g = Image("commits", W, H, f"My year on GitHub as a star map: {total} contributions on {len(busy)} days. The biggest day was {most[0]:%B} {most[0].day} with {most[1]}.", 31)
    g.sky([(230, 60, 330, 170, "#5b3be0", .65), (700, 240, 330, 170, "#8a3fb0", .5)], stars=26, bokeh=0, glint=.5)
    g.defs.append('<linearGradient id="beam"><stop offset="0" stop-color="#cdbcff" stop-opacity="0"/><stop offset="1" stop-color="#fff" stop-opacity=".75"/></linearGradient>')
    g.css.append(f".beam{{animation:beam {loop}s linear infinite}}@keyframes beam{{from{{transform:translateX(-60px)}}to{{transform:translateX({end-x0:.0f}px)}}}}"
                 f".on{{animation:on {loop}s linear infinite}}@keyframes on{{0%{{opacity:1;fill:#fff}}22%{{opacity:.9}}94%{{opacity:.55}}100%{{opacity:.55}}}}"
                 f".path{{stroke-dasharray:100;animation:path {loop}s linear infinite}}@keyframes path{{from{{stroke-dashoffset:100}}84%,100%{{stroke-dashoffset:0}}}}")
    g.text(30, 40, "MY YEAR ON GITHUB, AS A STAR MAP", "mono", 12.5, PINK, gap=1.4)
    g.text(30, 72, f"{total} contributions on {len(busy)} days", "bold", 23, INK)
    g.text(820, 40, f"{weeks} WEEKS", "mono", 12.5, QUIET, "end", gap=1.4)
    shades = ("#2a1c63", "#251857", "#30206e")
    for shade in range(3):
        cells = "".join("M{:.1f} {:.1f}h12v12h-12z".format(*spot(d)) for i, (d, n) in enumerate(days) if not n and (i * 7 + i // 5) % 3 == shade)
        g.add(f'<path d="{cells}" fill="{shades[shade]}" fill-opacity=".9"/>')
    mid = lambda d: (spot(d)[0] + 6, spot(d)[1] + 6)
    g.add('<path class="path" pathLength="100" fill="none" stroke="#c9b6ff" stroke-width="1.4" stroke-opacity=".8" d="M' + "L".join("{:.1f} {:.1f}".format(*mid(d)) for d, _ in busy) + '"/>')
    for d, n in busy:
        x, y = spot(d); wait = (x - x0 + 60) / (end - x0 + 60) * loop; big = n / most[1]
        g.add(f'<circle class="tw" cx="{x+6:.1f}" cy="{y+6:.1f}" r="{12+9*big:.0f}" fill="url(#bokeh)"/><rect class="on" style="animation-delay:{wait-loop:.2f}s" x="{x:.1f}" y="{y:.1f}" width="12" height="12" rx="3.5" fill="{"#ffffff" if big > .6 else "#d3c4ff" if big > .3 else "#ab95ff"}"/>')
    g.add(f'<rect class="beam" x="{x0}" y="{y0-5}" width="60" height="{7*step+7:.0f}" fill="url(#beam)" opacity=".8"/>')
    g.text(30, 238, f"Biggest day: {most[1]} on {most[0]:%b} {most[0].day}. Most of my work is in private systems, so it isn't counted here.", "sans", 14, TEXT)
    g.end_sky(); g.save()


if __name__ == "__main__":
    days, total, repos, languages = collect()
    print(total, "contributions", repos, "repos", languages)
    stats(days, total, repos, languages); commits(days, total)
