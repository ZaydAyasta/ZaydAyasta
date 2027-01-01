import json
import os
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

USERNAME = "ZaydAyasta"
ASSETS = Path(__file__).resolve().parents[1] / "assets"
FONT = "Inter, Geist, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"

ET.register_namespace("", "http://www.w3.org/2000/svg")

QUERY = """
query($username: String!) {
  user(login: $username) {
    contributionsCollection {
      contributionYears
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""


def fetch_user(token, query):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"username": USERNAME}}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "ZaydAyasta-Profile-Banner",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]


def fetch_stats():
    token = os.environ.get("GH_STATS_TOKEN")
    if not token:
        raise ValueError("Falta la variable de entorno GH_STATS_TOKEN")

    recent = fetch_user(token, QUERY)["contributionsCollection"]
    now = datetime.now(timezone.utc)
    yearly_fields = []
    for year in sorted(set(recent["contributionYears"])):
        start = f"{year:04d}-01-01T00:00:00Z"
        end = min(now, datetime(year, 12, 31, 23, 59, 59, tzinfo=timezone.utc))
        yearly_fields.append(
            f'y{year}: contributionsCollection(from: "{start}", to: "{end.isoformat()}") '
            "{ contributionCalendar { totalContributions } }"
        )

    total = 0
    if yearly_fields:
        fields = "\n".join(yearly_fields)
        query = f"query($username: String!) {{ user(login: $username) {{ {fields} }} }}"
        yearly = fetch_user(token, query)
        total = sum(collection["contributionCalendar"]["totalContributions"] for collection in yearly.values())
    return {"total": total, "current": calculate_streak(recent["contributionCalendar"])}


def calculate_streak(calendar):
    days = sorted(
        (day["date"], day["contributionCount"])
        for week in calendar["weeks"]
        for day in week["contributionDays"]
    )

    # Keep yesterday's streak while today is still in progress.
    today = datetime.now(timezone.utc).date().isoformat()
    days = [(date, count) for date, count in days if date <= today]
    current_streak = 0
    for date, count in reversed(days):
        if date == today and count == 0:
            continue
        if count == 0:
            break
        current_streak += 1

    return current_streak


def build_svg(stats, theme):
    if theme == "dark":
        bg = "#0D1117"
        grid = "#1E232B"
        text_main = "#F3F4F6"
        text_muted = "#8B949E"
        accent = "#A78BFA"
        border = "#2D333B"
    else:
        bg = "#FAFAFA"
        grid = "#ECEEF2"
        text_main = "#111827"
        text_muted = "#6B7280"
        accent = "#6D28D9"
        border = "#E5E7EB"

    total = stats["total"]
    total_text = "—" if total is None else f"{total:,}"
    total_desc = "All-time contributions pending refresh." if total is None else f"{total_text} all-time contributions."
    current = stats["current"]
    weeks, remaining_days = divmod(current, 7)
    week_label = f"{weeks} full week" if weeks == 1 else f"{weeks} full weeks"
    tiles = []
    for index in range(6):
        row, column = divmod(index, 3)
        x, y = 471 + column * 35, 119 + row * 33
        complete = index < weeks
        tiles.append(
            f'<rect x="{x - 13}" y="{y - 13}" width="26" height="26" rx="7" '
            f'fill="{accent}" fill-opacity="{0.1 if complete else 0}" '
            f'stroke="{accent if complete else border}" stroke-width="1.4"/>'
        )
        if complete:
            tiles.append(
                f'<path d="M{x - 4} {y}l3 3 5-6" stroke="{accent}" stroke-width="1.8" '
                'stroke-linecap="round" stroke-linejoin="round"/>'
            )
    tiles_svg = "\n      ".join(tiles)

    # Inline the artwork so the banner renders when embedded as an image.
    raccoon = ET.parse(ASSETS / "raccoon.svg").getroot()
    raccoon.attrib.update({
        "x": "658", "y": "59", "width": "264", "height": "152",
        "color": text_main, "style": f"--raccoon-cursor: {accent}",
    })
    ET.indent(raccoon, space="  ", level=1)
    raccoon_svg = ET.tostring(raccoon, encoding="unicode")

    return f'''<svg width="960" height="270" viewBox="0 0 960 270" fill="none" xmlns="http://www.w3.org/2000/svg" role="img">
  <title>Zayd Ayasta — GitHub activity</title>
  <desc>{total_desc} Current streak: {current} days, including {week_label}.</desc>
  <style>
    @media (prefers-reduced-motion: no-preference) {{
      .flame-core {{
        transform-box: fill-box;
        transform-origin: center bottom;
        animation: flicker 1.8s ease-in-out infinite;
      }}
    }}
    @keyframes flicker {{
      0%, 100% {{ transform: scale(1); }}
      35% {{ transform: skewX(-8deg) scale(0.9, 1.19); }}
      65% {{ transform: skewX(6deg) scale(1.05, 0.85); }}
    }}
  </style>
  <defs>
    <pattern id="bg-grid-{theme}" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M 32 0 L 0 0 0 32" fill="none" stroke="{grid}" stroke-width="1"/>
    </pattern>
  </defs>

  <rect width="960" height="270" rx="12" fill="{bg}" stroke="{border}"/>
  <rect width="960" height="270" rx="12" fill="url(#bg-grid-{theme})" opacity="0.65"/>

  <g font-family="{FONT}">
    <text x="48" y="88" fill="{text_main}" font-size="44" font-weight="700" letter-spacing="-0.03em">Zayd Ayasta</text>
    <text x="48" y="120" fill="{accent}" font-size="18" font-weight="500">zaydayasta.dev ↗</text>
    <text x="48" y="148" fill="{text_muted}" font-size="15">Software development &amp; UI design</text>

    <line x1="48" y1="170" x2="349" y2="170" stroke="{border}"/>

    <g fill="{text_main}" font-size="30" font-weight="700" letter-spacing="-0.02em">
      <text x="48" y="212">{total_text}</text>
    </g>
    <g transform="translate(496 42) scale(.83)" aria-hidden="true">
      <path d="M12 1C13 6 21 9 21 15a9 9 0 0 1-18 0c0-3 1.5-5.5 4.5-8 .2 2 1 3 2 3.5C9 7 12.5 5.5 12 1Z"
        stroke="{accent}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
      <path class="flame-core" fill="{accent}"
        d="M12 22c-2 0-3.5-1.4-3.5-3.2 0-2.5 2.7-4.1 3.5-6.3.8 2.2 3.5 3.8 3.5 6.3 0 1.8-1.5 3.2-3.5 3.2Z"/>
    </g>
    <g fill="{text_muted}" font-size="12" font-weight="500">
      <text x="48" y="232">Contributions · All time</text>
    </g>

    <text x="506" y="92" fill="{text_main}" font-size="21" font-weight="700" text-anchor="middle"><tspan fill="{accent}" font-size="34">{current}</tspan>-day streak</text>
    <g aria-hidden="true">
      {tiles_svg}
    </g>
    <text x="506" y="192" fill="{text_main}" font-size="15" font-weight="650" text-anchor="middle">{week_label}</text>
    <text x="506" y="213" fill="{text_muted}" font-size="12.5" text-anchor="middle">{remaining_days}/7 days toward the next</text>
  </g>

  {raccoon_svg}
</svg>
'''


def main():
    stats = fetch_stats()
    for theme in ("light", "dark"):
        out_path = ASSETS / f"banner-{theme}.svg"
        out_path.write_text(build_svg(stats, theme), encoding="utf-8", newline="\n")
        print(f"Generado assets/{out_path.name}")


if __name__ == "__main__":
    main()
