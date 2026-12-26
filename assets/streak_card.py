"""Render the profile's three-column contribution card as a standalone SVG."""

from html import escape


_MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def _date(day, year=False):
    label = f"{_MONTHS[day.month - 1]} {day.day}"
    return f"{label}, {day.year}" if year else label


def _range(first, last, today):
    if first is None or last is None:
        return _date(today)
    if first == last:
        return _date(first, first.year != today.year)
    crosses_year = first.year != last.year
    return f"{_date(first, crosses_year)} - {_date(last, crosses_year or last.year != today.year)}"


def render_card(total, joined, end, current, current_start, current_end,
                longest, longest_start, longest_end):
    """Return a card for the given lifetime count and streaks, measured in days."""
    pink, yellow, cyan = "#fe428e", "#f8d847", "#a9fef7"
    lifetime = f"{_date(joined, True)} - Present"
    current_dates = _range(current_start, current_end, end)
    longest_dates = _range(longest_start, longest_end, end)

    def text(x, y, label, size, color, weight=400):
        return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
                f'font-weight="{weight}">{escape(str(label))}</text>')

    def dates(x, y, label):
        return text(x, y, label, 11 if len(label) > 24 else 12, cyan)

    def number(x, value, color, width):
        label = f"{value:,}"
        size = min(27, int(width / (0.6 * len(label))))
        return text(x, round(71 + size * 0.35, 1), label, size, color, 700)

    return "\n".join([
        '<svg xmlns="http://www.w3.org/2000/svg" width="495" height="195" '
        'viewBox="0 0 495 195" role="img" aria-labelledby="title description" '
        'font-family="Segoe UI, Arial, sans-serif" text-anchor="middle">',
        '<title id="title">GitHub contribution streaks</title>',
        f'<desc id="description">{total:,} contributions since {_date(joined, True)}. '
        f'Current streak in days: {current}. Longest streak in days: {longest}.</desc>',
        '<rect x=".5" y=".5" width="494" height="194" rx="4" fill="#141321" stroke="#e4e2e2"/>',
        '<path d="M165 27v144 M330 27v144" stroke="#e4e2e2" stroke-opacity=".85"/>',
        number(82.5, total, pink, 143),
        text(82.5, 116, "Total Contributions", 14, pink),
        dates(82.5, 146, lifetime),
        '<path d="M234.5 33a40 40 0 1 0 26 0" fill="none" stroke="#fe428e" stroke-width="5"/>',
        '<path fill="#fe428e" fill-rule="evenodd" d="M248 20C250 26 249 28 245 29'
        'Q243 29 243 25C240 28 239 32 240 36C242 44 254 43 255 35'
        'Q256 28 248 20ZM251 28C251 32 246 32 244 33C242 36 246 39 249 38'
        'C253 37 254 32 251 28Z"/>',
        number(247.5, current, yellow, 62),
        text(247.5, 139, "Current Streak", 14, yellow, 700),
        dates(247.5, 166, current_dates),
        number(412.5, longest, pink, 143),
        text(412.5, 116, "Longest Streak", 14, pink),
        dates(412.5, 146, longest_dates),
        '</svg>',
        '',
    ])
