"""Build profile cards from public GitHub contributions. Python 3.10+, no packages."""
import json
import os
from datetime import date, timedelta
from itertools import groupby
from pathlib import Path
from urllib.request import Request, urlopen

OUT = Path(__file__).resolve().parent
USER = "hvthang-17"


def fetch():
    query = """query($login: String!) {
      user(login: $login) {
        repositories(privacy: PUBLIC, ownerAffiliations: [OWNER]) { totalCount }
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks { contributionDays { date contributionCount } }
          }
        }
      }
    }"""
    req = Request("https://api.github.com/graphql",
                  data=json.dumps({"query": query, "variables": {"login": USER}}).encode(),
                  headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                           "Content-Type": "application/json"})
    with urlopen(req, timeout=45) as r:
        data = json.load(r)
    if data.get("errors"):
        raise ValueError(data["errors"])
    user = data["data"]["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = {date.fromisoformat(d["date"]): d["contributionCount"]
            for w in cal["weeks"] for d in w["contributionDays"]}
    if sum(days.values()) != cal["totalContributions"]:
        raise ValueError("Incomplete calendar")
    return days, user["repositories"]["totalCount"]


def streaks(counts):
    runs = [len(list(g)) for active, g in groupby(counts, bool) if active]
    # Keep yesterday's streak if the current day is still empty.
    current = 0
    for count in reversed(counts if counts[-1] else counts[:-1]):
        if not count:
            break
        current += 1
    return current, max(runs, default=0)


def text(x, y, label, size, color, weight=500, anchor="middle"):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{label}</text>')


def render(days, repos, dark):
    dates = sorted(days)
    if len(days) < 360 or len(days) != (dates[-1] - dates[0]).days + 1:
        raise ValueError("Incomplete calendar")
    counts = [days[d] for d in dates]
    current, best = streaks(counts)
    active = sum(map(bool, counts))
    bg, ink, sub, edge, blue, teal, gold = (
        ("#0d1b2e", "#f1f6ff", "#afc5de", "#243a52", "#73baff", "#58e3c3", "#ffce70")
        if dark else
        ("#f7fafe", "#142b49", "#48617c", "#d5e2ef", "#1764bc", "#057769", "#a46000"))
    suffix = "-dark" if dark else ""

    def save(name, title, w, h, parts):
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" font-family="Segoe UI,Arial,sans-serif" role="img">',
            f'<title>{title}</title>',
            f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18" fill="{bg}" stroke="{edge}"/>',
            *parts, '</svg>']
        (OUT / f"{name}{suffix}.svg").write_text("\n".join(parts) + "\n", encoding="utf-8")

    stamp = dates[-1].strftime("%d/%m/%Y")
    for name, title, color, metrics, foot in [
        ("stats", "Thống kê GitHub", blue,
         [(sum(counts), "Đóng góp"), (active, "Ngày hoạt động"), (repos, "Kho công khai")],
         "Lịch đóng góp năm qua"),
        ("streak", "Chuỗi đóng góp", teal,
         [(current, "Hiện tại"), (best, "Dài nhất"), (sum(bool(n) for n in counts[-30:]), "Trong 30 ngày")],
         "Số ngày · Theo lịch GitHub năm qua")]:
        p = [text(24, 37, title, 22, ink, 700, "start"),
             text(454, 36, stamp, 15, sub, 500, "end")]
        for i, (n, label) in enumerate(metrics):
            x = 82 + 157 * i
            if i:
                p.append(f'<path d="M{x-79} 65v59" stroke="{edge}"/>')
            p += [text(x, 95, n, 36, color, 700), text(x, 124, label, 16, ink)]
        p.append(text(239, 162, foot, 15, sub))
        save(name, title + " · " + " · ".join(f"{k} {n}" for n, k in metrics), 478, 184, p)

    last = counts[-30:]
    top = max(4, ((max(last) + 3) // 4) * 4)
    p = [text(30, 41, "Đóng góp trong 30 ngày", 23, ink, 700, "start"),
         text(938, 41, f"Tổng cộng  {sum(last)}", 20, teal, 700, "end"),
         f'<defs><linearGradient id="fill" x2="0" y2="1"><stop stop-color="{teal}" stop-opacity=".38"/>'
         f'<stop offset="1" stop-color="{teal}" stop-opacity=".02"/></linearGradient></defs>']
    for i in range(5):
        y = 224 - 37 * i
        p += [text(40, y+5, i * top // 4, 16, sub, 500, "end"),
              f'<path d="M56 {y}H928" stroke="{edge}" stroke-dasharray="5 5"/>']
    pts = [(round(56 + 872 * i / 29, 1), round(224 - 148 * n / top, 1)) for i, n in enumerate(last)]
    path = 'M' + ' '.join(f'{x},{y}' for x, y in pts)
    p += [f'<path d="{path}V224H56Z" fill="url(#fill)"/>',
          f'<path d="{path}" fill="none" stroke="{teal}" stroke-linejoin="round" stroke-width="3"/>']
    for i, (x, y) in enumerate(pts):
        p.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{bg}" stroke="{teal}" stroke-width="2"/>')
        if i in (0, 5, 10, 15, 20, 25, 29):
            p.append(text(x, 256, dates[-30+i].strftime("%d/%m"), 17, sub))
    save("activity", f"{sum(last)} đóng góp trong 30 ngày đến {stamp}", 970, 276, p)

    p = []
    for i, (n, label, color) in enumerate([(sum(counts), "Đóng góp", gold),
                                          (active, "Ngày hoạt động", blue),
                                          (best, "Ngày liên tiếp", teal),
                                          (max(counts), "Kỷ lục một ngày", gold)]):
        x = 122 + i * 242
        if i:
            p.append(f'<path d="M{x-121} 32v135" stroke="{edge}"/>')
        p += [f'<g transform="translate({x} 61)" stroke="{color}" stroke-width="4" stroke-linejoin="round">',
              f'<circle r="42" fill="{color}" fill-opacity=".09" stroke="none"/>',
              '<path d="M-17-18H-29Q-29 3-14 3M17-18H29Q29 3 14 3M0 12V25M-14 26H14" fill="none"/>',
              f'<path d="M-18-24H18Q18 13 0 13Q-18 13-18-24Z" fill="{color}"/>',
              f'<path d="M0-19 3-12 10-12 5-7 6 0 0-4-6 0-5-7-10-12-3-12Z" fill="{bg}" stroke="none"/></g>',
              text(x, 140, n, 30, ink, 700), text(x, 169, label, 19, sub)]
    save("trophies", f"Thành tích năm qua · {sum(counts)} đóng góp · {active} ngày · "
         f"Chuỗi {best} ngày · Tối đa {max(counts)} đóng góp mỗi ngày", 970, 192, p)
    save("snake", "Rắn ăn các ô trên lịch đóng góp GitHub", 970, 178,
         snake(days, dark, edge))


def snake(days, dark, edge):
    # Each occupied column is traversed once, from the nearest end.
    start = min(days) - timedelta(days=(min(days).weekday()+1) % 7)
    cells = {divmod((d-start).days, 7): n for d, n in days.items()}
    width = max(x for x, _ in cells) + 1
    route = [(-1, 3)]
    for x in range(width):
        y = route[-1][1]
        route.append((x, y))
        rows = [j for j in range(7) if cells.get((x, j))]
        if rows:
            low, high = min(rows), max(rows)
            # Avoid doubling back: turn in the gap between columns instead.
            if low < y < high:
                route.pop()
                route.append((x-.5, y))
                target = min((low, high), key=lambda k: abs(k-y))
                while y != target:
                    y += 1 if y < target else -1
                    route.append((x-.5, y))
                route.append((x, y))
            target = high if y <= low else low
            while y != target:
                y += 1 if y < target else -1
                route.append((x, y))
    route.append((width, route[-1][1]))
    route = [(-1, 3)] * 6 + route + [route[-1]] * 12
    length = len(route)-1
    duration = round(length * .108, 2)
    pad = (970 - width*17) / 2
    def pos(x, y):
        return pad + x*17, 29.5 + y*17
    colors = ([edge, "#136459", "#159579", "#29c596", "#76f5ca"] if dark else
              ["#dfebf2", "#aceadd", "#50cbb0", "#0f9b87", "#036655"])
    head = "#ffbf5b" if dark else "#ed8219"
    p = [f'<defs><clipPath id="board"><rect x="{pad-1}" y="23" width="{width*17-1}" height="132"/></clipPath></defs>',
         '<g clip-path="url(#board)">']
    for (x, y), n in sorted(cells.items()):
        a, b = pos(x, y)
        color = colors[sum(n >= t for t in (1, 3, 6, 10))]
        p.append(f'<rect x="{a}" y="{b}" width="14" height="14" rx="3.5" fill="{color}">')
        if n:
            t = route.index((x, y)) / length
            p.append(f'<animate attributeName="fill" values="{color};{edge};{color}" '
                     f'keyTimes="0;{t:.6f};1" calcMode="discrete" dur="{duration}s" repeatCount="indefinite"/>')
        p.append('</rect>')
    coords = [f'{a:g} {b:g}' for a, b in (pos(*pt) for pt in route)]
    for j in range(5, -1, -1):
        values = ';'.join([coords[0]] * j + coords[:len(coords)-j])
        p += [f'<g transform="translate(-40 0)"><animateTransform attributeName="transform" type="translate" '
              f'values="{values}" dur="{duration}s" repeatCount="indefinite"/>',
              f'<rect x="{j*.55:g}" y="{j*.55:g}" width="{15-j*1.1:g}" height="{15-j*1.1:g}" '
              f'rx="4" fill="{head}" opacity="{1-j*.1:.1f}"/>']
        if not j:
            p.append('<path d="M9.5 4h2.5v2.5H9.5zm0 5h2.5v2.5H9.5z" fill="#12233a"/>')
        p.append('</g>')
    return p + ['</g>']


if __name__ == "__main__":
    calendar, public_repos = fetch()
    for night in (False, True):
        render(calendar, public_repos, night)
