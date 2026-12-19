#!/usr/bin/env python3
"""Draw the last year of contributions as a snake, in the profile page's own design language.

Runs on GitHub Actions: fetches the public contribution calendar, redraws assets/snake.svg,
and exits without writing anything if the drawing is unchanged.
"""
import base64
import datetime
import math
import re
import sys
import urllib.request

USER = "Ganaswaroop09"
PAPER, INK, ACCENT, GREY = "#F6F2E9", "#1A1A17", "#8C3B2E", "#5C5850"
UA = {"User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                     "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")}


def get(url, binary=False):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    return data if binary else data.decode("utf-8", "replace")


def contributions():
    """Daily counts from the public contribution calendar (rolling year)."""
    html = get("https://github.com/users/%s/contributions" % USER)
    cells = re.findall(r'<td[^>]*data-date="([\d-]+)"[^>]*id="([^"]+)"[^>]*data-level="(\d)"', html)
    tips = dict(re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>(.*?)</tool-tip>', html, re.S))
    days = {}
    for date, cell_id, _level in cells:
        text = re.sub(r"<[^>]+>", "", tips.get(cell_id, "")).strip()
        m = re.match(r"(No|\d+) contributions? on", text)
        days[date] = 0 if (not m or m.group(1) == "No") else int(m.group(1))
    return dict(sorted(days.items()))


def font_face():
    """Instrument Serif, the face the rest of the page is set in, embedded so the type travels with the file."""
    try:
        css = get("https://fonts.googleapis.com/css2?family=Instrument+Serif&display=swap")
        url = re.findall(r"url\((https://fonts\.gstatic\.com/[^)]+\.woff2)\)", css)[-1]
        b64 = base64.b64encode(get(url, binary=True)).decode()
        return ("@font-face{font-family:'IS';src:url(data:font/woff2;base64,%s) format('woff2');"
                "font-weight:400;font-style:normal}" % b64)
    except Exception as exc:  # a card that renders in Georgia beats no card at all
        print("font fetch failed: %s" % exc, file=sys.stderr)
        return ""


def build():
    days = contributions()
    if len(days) < 300 or max(days.values()) == 0:
        raise SystemExit("could not read the contribution calendar (got %d days)" % len(days))
    dates = list(days)
    first = datetime.date.fromisoformat(dates[0])
    start = first - datetime.timedelta(days=(first.weekday() + 1) % 7)   # grid begins on a Sunday
    cols = ((datetime.date.fromisoformat(dates[-1]) - start).days // 7) + 1
    total = sum(days.values())

    W = 660
    mx = 22
    pitch = (W - 2 * mx) / (cols - 1)
    r = pitch * 0.30
    grid_top = 62.0
    legend_y = grid_top + 6 * pitch + 26
    H = int(round(legend_y + 18))

    def cell(date):
        d = datetime.date.fromisoformat(date)
        return (mx + ((d - start).days // 7) * pitch,
                grid_top + ((d.weekday() + 1) % 7) * pitch)

    # the body: one smooth glide across the year, head at the newest week
    body_w = r * 1.7
    amp = 1.25 * pitch
    lam = 5.6 * pitch
    x_end = mx + (cols - 1.5) * pitch
    x_start = mx - 3.0 * pitch
    steps = 320
    curve = []
    for i in range(steps + 1):
        x = x_start + (x_end - x_start) * i / steps
        y = grid_top + 3 * pitch + amp * math.sin(2 * math.pi * (x - x_start) / lam)
        curve.append((x, y))

    def covered(x, y):
        near = [cy for cx, cy in curve if abs(cx - x) < pitch * 1.2]
        return bool(near) and min(abs(y - cy) for cy in near) < body_w * 0.72

    opac = {0: 0.085, 1: 0.32, 2: 0.5, 3: 0.7, 4: 0.9}
    dots = []
    for date, count in days.items():
        x, y = cell(date)
        if covered(x, y):
            continue                       # the body has taken this one
        level = 0 if count == 0 else 1 if count == 1 else 2 if count <= 4 else 3 if count <= 9 else 4
        rr = r * (1.22 if count else 1.0)
        dots.append('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="%s" fill-opacity="%.2f"/>'
                    % (x, y, rr, INK, opac[level]))

    path = "M " + " L ".join("%.2f %.2f" % p for p in curve)

    # the body and its head travel the route together: one path each, same clock
    seg = 0.0
    for i in range(1, len(curve)):
        seg += math.dist(curve[i - 1], curve[i])
    body_len = seg * 0.62
    mid = body_len - seg * 0.5          # static fallback: the body sits mid-route
    dur, phase = "160s", "-40s"
    body = ('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" stroke-linecap="round" '
            'stroke-dasharray="%.1f %.1f" stroke-dashoffset="%.1f">'
            '<animate attributeName="stroke-dashoffset" values="%.1f;%.1f;%.1f" keyTimes="0;0.5;1" '
            'dur="%s" begin="%s" repeatCount="indefinite" calcMode="linear"/></path>'
            % (path, ACCENT, body_w, body_len, seg, mid,
               body_len, body_len - seg, body_len, dur, phase))
    head = ('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" stroke-linecap="round" '
            'stroke-dasharray="0.01 %.1f" stroke-dashoffset="%.1f">'
            '<animate attributeName="stroke-dashoffset" values="%.1f;%.1f;%.1f" keyTimes="0;0.5;1" '
            'dur="%s" begin="%s" repeatCount="indefinite" calcMode="linear"/></path>'
            % (path, ACCENT, r * 4.2, seg, mid - body_len,
               0.0, -seg, 0.0, dur, phase))

    header = ('<text x="%d" y="26" font-family="IS,Georgia,serif" font-size="20" letter-spacing="2.4" '
              'fill="%s">%d PUBLIC CONTRIBUTIONS</text>' % (mx, INK, total))
    span = ('<text x="%d" y="26" text-anchor="end" font-family="IS,Georgia,serif" font-size="18" '
            'letter-spacing="2.4" fill="%s">%s \u2014 %s</text>'
            % (W - mx, GREY,
               start.strftime("%b %Y").upper(),
               datetime.date.fromisoformat(dates[-1]).strftime("%b %Y").upper()))

    months = []
    last_x = -1e9
    seen = set()
    for date in days:
        d = datetime.date.fromisoformat(date)
        if (d.year, d.month) in seen:
            continue
        seen.add((d.year, d.month))
        col = ((d - start).days // 7)
        x = mx + col * pitch
        if x > W - mx - 26:
            continue
        if months and x - last_x < 36:
            continue
        last_x = x
        months.append('<text x="%.2f" y="%d" font-family="IS,Georgia,serif" font-size="17" letter-spacing="2.0" '
                      'fill="%s">%s</text>' % (x, grid_top - 14, GREY, d.strftime("%b").upper()))
    month_band = "".join(months)

    step = r * 3.6
    lx = mx + 52
    legend = "".join('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="%s" fill-opacity="%.2f"/>'
                     % (lx + i * step, legend_y, r, INK, opac[i]) for i in range(5))
    legend_text = ('<text x="%d" y="%d" font-family="IS,Georgia,serif" font-size="15" letter-spacing="2.0" '
                   'fill="%s">LESS</text>'
                   '<text x="%.2f" y="%d" font-family="IS,Georgia,serif" font-size="15" letter-spacing="2.0" '
                   'fill="%s">MORE</text>'
                   % (mx, legend_y + 4, GREY, lx + 4 * step + 30, legend_y + 4, GREY))

    return ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 %d %d" width="%d" height="%d" role="img" '
            'aria-label="%d contributions in the last year, drawn as a snake moving through the contribution grid">'
            '<defs><style>%s</style></defs>'
            '<rect width="%d" height="%d" fill="%s"/>'
            '%s%s%s'
            '<path id="route" d="%s" fill="none" stroke="none"/>'
            '%s%s%s%s%s</svg>') % (
        W, H, W, H, total, font_face(), W, H, PAPER,
        header, span, "".join(dots), path, "", body, head, month_band, legend + legend_text)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "snake.svg"
    svg = build()
    open(out, "w", encoding="utf-8").write(svg)
    print("wrote %s (%d bytes)" % (out, len(svg.encode())))
