"""Builds the animated SVGs used by README.md. Needs only Python, gh and (for hero) ffmpeg.

    python build.py heatmap            # assets/contributions.svg from your real calendar
    python build.py hero avatar.jpg    # assets/hero.svg with a dot portrait of the image
"""
import datetime as dt
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

LOGIN = os.environ.get("LOGIN", "uzbojo")
ASSETS = Path(__file__).parent / "assets"
FONT = "font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
ROWS = 86          # portrait grid is ROWS x ROWS dots
DUR = 12           # seconds per animation loop


def save(name, width, height, label, body):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}" role="img" aria-label="{label}" style="{FONT}">{body}</svg>')
    ET.fromstring(svg)  # fail here, not as a broken image on GitHub
    ASSETS.mkdir(exist_ok=True)
    (ASSETS / name).write_text(svg, encoding="utf-8", newline="\n")
    print(f"assets/{name}: {len(svg) // 1024} KB")


def window(start, end=0.93):
    """Visible from start to end (fractions of the loop). Without SMIL the element just stays visible."""
    return (f'<animate attributeName="opacity" values="0;1;0" keyTimes="0;{start:.4f};{end}" '
            f'calcMode="discrete" dur="{DUR}s" repeatCount="indefinite"/>')


def typed(ident, x, y, width, size, fill, text, start, end, weight=600):
    """A line of text that types itself between start and end."""
    steps = len(text)
    values = [0, 0] + [round(width * i / steps) for i in range(1, steps + 1)] + [0]
    times = [0, start] + [start + (end - start) * i / steps for i in range(1, steps + 1)] + [0.96]
    return (f'<clipPath id="{ident}"><rect x="{x}" y="{y - size}" width="{width + 4}" height="{size * 1.4:.0f}">'
            f'<animate attributeName="width" calcMode="discrete" dur="{DUR}s" repeatCount="indefinite" '
            f'values="{";".join(map(str, values))}" keyTimes="{";".join(f"{t:.4f}" for t in times)}"/></rect></clipPath>'
            f'<text x="{x}" y="{y}" textLength="{width}" lengthAdjust="spacingAndGlyphs" clip-path="url(#{ident})" '
            f'xml:space="preserve" style="font-size:{size}px;font-weight:{weight}" fill="{fill}">{text}</text>')


def portrait(image, x0, y0, step):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(image), "-vf", f"scale={ROWS}:{ROWS}:flags=area",
                          "-frames:v", "1", "-pix_fmt", "gray", "-f", "rawvideo", "-"],
                         check=True, capture_output=True).stdout
    assert len(raw) == ROWS * ROWS, "ffmpeg did not return the expected grid"
    # flood the near-black background in from the edges, so dark parts inside the figure keep their dots
    background = set()
    todo = [(x, y) for y in range(ROWS) for x in range(ROWS) if x in (0, ROWS - 1) or y == 0]
    while todo:
        x, y = todo.pop()
        if (x, y) in background or not (0 <= x < ROWS and 0 <= y < ROWS) or raw[y * ROWS + x] > 9:
            continue
        background.add((x, y))
        todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]

    out = []
    for y in range(ROWS):
        dots = []
        for x in range(ROWS):
            if (x, y) in background:
                continue
            lum = min(1, max(0, raw[y * ROWS + x] - 22) / 140)  # stretch contrast so eyes and muzzle read
            dots.append(f'<circle cx="{x0 + x * step:.1f}" cy="{y0 + y * step:.1f}" '
                        f'r="{0.75 + lum * 1.25:.2f}" fill-opacity="{0.38 + lum * 0.62:.2f}"/>')
        start = 0.04 + 0.58 * y / ROWS
        out.append(f'<g>{window(start)}{"".join(dots)}</g>')
    return f'<g fill="#7dffa0">{"".join(out)}</g>'


def hud(x, y):
    """The PRINTING n% and line n / ROWS counters, in step with the portrait rows."""
    out = []
    for line in range(1, ROWS + 1):
        start = 0.04 + 0.58 * (line - 1) / ROWS
        end = 0.93 if line == ROWS else round(0.04 + 0.58 * line / ROWS, 4)
        label = "COMPLETE" if line == ROWS else f"PRINTING {line * 100 // ROWS}%"
        hidden = "" if line == ROWS else ' opacity="0"'
        out.append(f'<g{hidden}>{window(start, end)}<text x="{x}" y="62" text-anchor="end">{label}</text>'
                   f'<text x="{x - 340}" y="{y}">&gt; portrait.svg line {line:02d} / {ROWS}</text></g>')
    return f'<g fill="#8dffb1" style="font-size:13px;font-weight:700;letter-spacing:1px">{"".join(out)}</g>'


def hero(image):
    badges, x = [], 56
    for index, name in enumerate(["JavaScript", "C#", "Chrome extension", "Windows", "Android"]):
        width = len(name) * 9 + 26
        badges.append(f'<g>{window(0.36 + index * 0.05)}<rect x="{x}" y="264" width="{width}" height="34" rx="6" '
                      f'fill="#0c1f10" stroke="#8dffb1" stroke-opacity=".8"/><text x="{x + width / 2}" y="286" '
                      f'text-anchor="middle" fill="#caff3c" style="font-size:14px;font-weight:700">{name}</text></g>')
        x += width + 10

    # typed() counts characters: pass plain characters, no XML entities or '&'
    body = (
        '<defs><radialGradient id="bg" cx="65%" cy="45%" r="80%"><stop offset="0" stop-color="#102417"/>'
        '<stop offset=".45" stop-color="#071109"/><stop offset="1" stop-color="#020403"/></radialGradient>'
        '<pattern id="scan" width="6" height="6" patternUnits="userSpaceOnUse">'
        '<path d="M0 5.5H6" stroke="#eaffef" stroke-opacity=".06"/></pattern></defs>'
        '<rect width="1200" height="420" fill="url(#bg)"/>'
        '<rect x="18" y="18" width="1164" height="384" rx="14" fill="#000" fill-opacity=".55" stroke="#8dffb1" stroke-opacity=".5"/>'
        '<rect x="770" y="42" width="388" height="340" rx="10" fill="none" stroke="#8dffb1" stroke-opacity=".3"/>'
        '<text x="56" y="62" fill="#8dffb1" style="font-size:13px;font-weight:700;letter-spacing:3px">PORTRAIT RASTER INPUT</text>'
        + typed("t1", 56, 112, 160, 17, "#8dffb1", "▶ HELLO, WORLD", 0.02, 0.09, 700)
        + typed("t2", 56, 184, 340, 62, "#eaffef", f"{LOGIN.upper()}_", 0.09, 0.22, 800)
        + typed("t3", 56, 232, 470, 20, "#baffca", "Builder of Yukla | Browser extensions", 0.22, 0.36)
        + "".join(badges)
        + typed("t4", 56, 344, 560, 16, "#78d88d", "$ shipping: video, subtitle and manga downloader", 0.62, 0.78)
        + f'<rect x="624" y="329" width="10" height="19" fill="#caff3c"><animate attributeName="opacity" values="1;0" '
          f'calcMode="discrete" dur="1s" repeatCount="indefinite"/></rect>'
        + portrait(image, 817, 66, 3.45)
        + hud(1140, 372)
        + '<rect width="1200" height="420" fill="url(#scan)"/>'
    )
    save("hero.svg", 1200, 420, f"{LOGIN}: builder of Yukla, with an animated dot portrait", body)


def calendar():
    query = ('query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{'
             'totalContributions weeks{contributionDays{date contributionCount contributionLevel weekday}}}}}}')
    out = subprocess.run(["gh", "api", "graphql", "-f", f"query={query}", "-f", f"login={LOGIN}"],
                         check=True, capture_output=True, text=True, encoding="utf-8").stdout
    return json.loads(out)["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def heatmap():
    data = calendar()
    weeks, total = data["weeks"], data["totalContributions"]
    assert 52 <= len(weeks) <= 54, f"unexpected calendar: {len(weeks)} weeks"
    colors = {"NONE": "#0f2414", "FIRST_QUARTILE": "#1c6b2f", "SECOND_QUARTILE": "#2ea043",
              "THIRD_QUARTILE": "#4ee06a", "FOURTH_QUARTILE": "#a6ff5c"}
    cells, months, last = [], [], None
    for i, week in enumerate(weeks):
        x = 62 + i * 21
        first = dt.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last:
            # skip a label that would collide with the next month's one
            if last is not None or first.day <= 14:
                months.append(f'<text x="{x}" y="66">{first.strftime("%b")}</text>')
            last = first.month
        column = "".join(
            f'<rect x="{x}" y="{78 + d["weekday"] * 19}" width="16" height="15" rx="4" fill="{colors[d["contributionLevel"]]}">'
            f'<title>{d["date"]}: {d["contributionCount"]}</title></rect>' for d in week["contributionDays"])
        # a bright wave runs left to right
        cells.append(f'<g>{column}<animate attributeName="opacity" values="1;1;.35;1;1" '
                     f'keyTimes="0;{i / 70:.4f};{(i + 2) / 70:.4f};{(i + 6) / 70:.4f};1" dur="6s" repeatCount="indefinite"/></g>')
    plural = "contribution" if total == 1 else "contributions"
    body = (
        '<rect width="1200" height="250" rx="14" fill="#040906"/>'
        f'<text x="24" y="36" fill="#eaffef" style="font-size:20px;font-weight:700">{total:,} {plural} in the last year</text>'
        '<rect x="1070" y="16" width="108" height="30" rx="6" fill="none" stroke="#8dffb1" stroke-opacity=".5"/>'
        '<text x="1124" y="36" fill="#baffca" text-anchor="middle" style="font-size:13px">Past year</text>'
        f'<g fill="#78d88d" style="font-size:12px">{"".join(months)}'
        '<text x="24" y="108">Mon</text><text x="24" y="146">Wed</text><text x="24" y="184">Fri</text></g>'
        f'{"".join(cells)}'
        '<text x="24" y="232" fill="#6dff94" style="font-size:13px;font-weight:700">'
        '&gt; github activity heatmap // contribution stream online</text>'
    )
    save("contributions.svg", 1200, 250, f"{total} contributions in the last year", body)


if __name__ == "__main__":
    command = sys.argv[1:]
    if command == ["heatmap"]:
        heatmap()
    elif len(command) == 2 and command[0] == "hero":
        hero(command[1])
    else:
        sys.exit(__doc__)
