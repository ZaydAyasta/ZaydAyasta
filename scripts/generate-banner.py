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


def fetch_contributions():
    token = os.environ.get("GH_STATS_TOKEN")
    if not token:
        raise ValueError("Falta la variable de entorno GH_STATS_TOKEN")

    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"username": USERNAME}}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "ZaydAyasta-Profile-Banner",
        },
        method="POST",
    )
    with urllib.request.urlopen(request) as response:
        data = json.load(response)
    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def calculate_stats(calendar):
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

    return {
        "total": calendar["totalContributions"],
        "current": current_streak,
        "last_30": days[-30:],
    }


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

    # Oldest to newest, using the same contribution bands as the previous grid.
    bars = []
    first_index = 30 - len(stats["last_30"])
    for index, (_, count) in enumerate(stats["last_30"], start=first_index):
        level = sum(count >= threshold for threshold in (1, 3, 6, 10))
        height = (2, 9, 15, 21, 28)[level]
        opacity = (0.55, 0.48, 0.65, 0.82, 1)[level]
        color = text_muted if level == 0 else accent
        bars.append(
            f'<rect x="{362 + index * 8.5:g}" y="{212 - height}" width="5.5" '
            f'height="{height}" rx="1.5" fill="{color}" opacity="{opacity}"/>'
        )
    activity_svg = "\n    ".join(bars)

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
  <desc>{stats["total"]:,} contributions in the last year. Current streak: {stats["current"]} days.</desc>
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

    <line x1="48" y1="170" x2="614" y2="170" stroke="{border}"/>

    <g fill="{text_main}" font-size="30" font-weight="700" letter-spacing="-0.02em">
      <text x="48" y="212">{stats["total"]:,}</text>
      <text x="230" y="212">{stats["current"]} d</text>
    </g>
    <g transform="translate(197 189)" aria-hidden="true">
      <path d="M12 1C13 6 21 9 21 15a9 9 0 0 1-18 0c0-3 1.5-5.5 4.5-8 .2 2 1 3 2 3.5C9 7 12.5 5.5 12 1Z"
        stroke="{accent}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
      <path class="flame-core" fill="{accent}"
        d="M12 22c-2 0-3.5-1.4-3.5-3.2 0-2.5 2.7-4.1 3.5-6.3.8 2.2 3.5 3.8 3.5 6.3 0 1.8-1.5 3.2-3.5 3.2Z"/>
    </g>
    <g fill="{text_muted}" font-size="12" font-weight="500">
      <text x="48" y="232">Contributions (1y)</text>
      <text x="199" y="232">Current streak</text>
      <text x="362" y="232">Last 30 days</text>
    </g>
  </g>

  <g aria-hidden="true">
    {activity_svg}
  </g>

  {raccoon_svg}
</svg>
'''


def main():
    stats = calculate_stats(fetch_contributions())
    for theme in ("light", "dark"):
        out_path = ASSETS / f"banner-{theme}.svg"
        out_path.write_text(build_svg(stats, theme), encoding="utf-8", newline="\n")
        print(f"Generado assets/{out_path.name}")


if __name__ == "__main__":
    main()
