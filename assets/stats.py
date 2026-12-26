"""Render the lifetime GitHub contribution and streak card."""

import re
from datetime import date, timedelta
from html.parser import HTMLParser
from itertools import groupby
from pathlib import Path
from urllib.request import Request, urlopen

from streak_card import render_card

CALENDAR_URL = "https://github.com/users/hvthang-17/contributions"
JOINED = date(2025, 1, 1)
DAY = timedelta(days=1)


class ContributionCalendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.heading = ""
        self.in_heading = False

    def handle_starttag(self, tag, attrs):
        if tag not in ("h2", "td"):
            return
        data = dict(attrs)
        if tag == "h2":
            self.in_heading = data.get("id") == "js-contribution-activity-description"
        elif data.get("data-date") and data.get("data-level") is not None:
            level = int(data["data-level"])
            if not 0 <= level <= 4:
                raise ValueError("Invalid contribution level")
            self.days[date.fromisoformat(data["data-date"])] = level

    def handle_data(self, data):
        if self.in_heading:
            self.heading += data

    def handle_endtag(self, tag):
        if tag == "h2":
            self.in_heading = False

    def year_total(self, year):
        # Cell colors measure intensity. The heading gives the exact count.
        match = re.search(r"([0-9,]+)\s+contributions?\s+in\s+(\d{4})", self.heading)
        if not match or int(match[2]) != year:
            raise ValueError(f"Missing contribution total for {year}")
        return int(match[1].replace(",", ""))


def fetch(url):
    request = Request(url, headers={"User-Agent": "hvthang-profile", "Accept-Language": "en-US"})
    with urlopen(request, timeout=25) as response:
        return response.read().decode("utf-8")


def calendar(html):
    data = ContributionCalendar()
    data.feed(html)
    data.close()
    if not data.days or (max(data.days) - min(data.days)).days + 1 != len(data.days):
        raise ValueError("Incomplete GitHub calendar")
    return data


def streaks(days, end):
    runs = []
    for active, group in groupby(sorted(days), key=lambda d: days[d] > 0):
        if active:
            dates = list(group)
            runs.append((len(dates), dates[0], dates[-1]))
    empty = (0, None, None)
    # Give the user until the end of today to extend yesterday's streak.
    current = runs[-1] if runs and runs[-1][2] >= end - DAY else empty
    return current, max(runs, key=lambda run: run[0], default=empty)


def refresh(load=fetch):
    recent = calendar(load(CALENDAR_URL)).days
    if len(recent) < 365:
        raise ValueError("Incomplete rolling calendar")
    end = max(recent)
    days, total = {}, 0
    # Use one non-overlapping calendar per year, including the current year.
    for year in range(JOINED.year, end.year + 1):
        data = calendar(load(f"{CALENDAR_URL}?from={year}-01-01&to={year}-12-31"))
        total += data.year_total(year)
        days.update((day, level) for day, level in data.days.items()
                    if day.year == year and JOINED <= day <= end)
    if len(days) != (end - JOINED).days + 1 or total < sum(map(bool, days.values())):
        raise ValueError("Incomplete contribution history")
    current, longest = streaks(days, end)
    card = render_card(total, JOINED, end, *current, *longest)
    Path(__file__).with_name("streak.svg").write_text(card, encoding="utf-8")


if __name__ == "__main__":
    refresh()
