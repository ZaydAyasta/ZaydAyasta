import os
import json
import urllib.request
from datetime import datetime, timedelta, timezone

USERNAME = "ZaydAyasta"
TOKEN = os.environ.get("GH_STATS_TOKEN")

if not TOKEN:
    raise ValueError("Falta la variable de entorno GH_STATS_TOKEN")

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
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"username": USERNAME}}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "ZaydAyasta-Profile-Banner"
        },
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]

def calculate_stats(calendar):
    days = []
    for week in calendar["weeks"]:
        for day in week["contributionDays"]:
            days.append((day["date"], day["contributionCount"]))
    days.sort(key=lambda x: x[0])

    # Racha más larga
    longest = 0
    current_run = 0
    for _, count in days:
        if count > 0:
            current_run += 1
            if current_run > longest:
                longest = current_run
        else:
            current_run = 0

    # Racha actual (tolera que hoy aún tenga 0 si ayer sí hubo commits)
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    current_streak = 0
    for i in range(len(days) - 1, -1, -1):
        d_str, count = days[i]
        if d_str == today_str and count == 0:
            continue
        if count > 0:
            current_streak += 1
        else:
            break

    # Últimos 30 días para la mini-grilla
    last_30 = days[-30:]
    return {
        "total": calendar["totalContributions"],
        "current": current_streak,
        "longest": longest,
        "last_30": last_30,
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }

def build_svg(stats, theme):
    if theme == "dark":
        bg = "#0D1117"
        grid = "#1E232B"
        text_main = "#F3F4F6"
        text_muted = "#8B949E"
        accent = "#A78BFA"
        border = "#2D333B"
        cells = ["#1B1F27", "#3B2F63", "#5B3FA8", "#7C3AED", "#A78BFA"]
    else:
        bg = "#FAFAFA"
        grid = "#ECEEF2"
        text_main = "#111827"
        text_muted = "#6B7280"
        accent = "#6D28D9"
        border = "#E5E7EB"
        cells = ["#EBECEF", "#DDD6FE", "#C4B5FD", "#8B5CF6", "#6D28D9"]

    # Mini grilla 10x3 (últimos 30 días)
    cell_rects = []
    start_x = 468
    start_y = 186
    size = 13
    gap = 4
    for idx, (d_str, count) in enumerate(stats["last_30"]):
        col = idx % 10
        row = idx // 10
        if count == 0:
            color = cells[0]
        elif count <= 2:
            color = cells[1]
        elif count <= 5:
            color = cells[2]
        elif count <= 9:
            color = cells[3]
        else:
            color = cells[4]
        x = start_x + col * (size + gap)
        y = start_y + row * (size + gap)
        cell_rects.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="2" fill="{color}" />')

    grid_svg = "\n    ".join(cell_rects)

    return f'''<svg width="960" height="270" viewBox="0 0 960 270" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <pattern id="bg-grid-{theme}" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M 32 0 L 0 0 0 32" fill="none" stroke="{grid}" stroke-width="1"/>
    </pattern>
  </defs>

  <!-- Fondo base -->
  <rect width="960" height="270" rx="12" fill="{bg}" stroke="{border}" stroke-width="1"/>
  <rect width="960" height="270" rx="12" fill="url(#bg-grid-{theme})" opacity="0.65"/>

  <!-- Cabecera / Identidad -->
  <text x="48" y="88" fill="{text_main}" font-family="Inter, Geist, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="44" font-weight="700" letter-spacing="-0.03em">Zayd Ayasta</text>
  <text x="48" y="120" fill="{accent}" font-family="Inter, Geist, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="18" font-weight="500">zaydayasta.dev ↗</text>
  <text x="48" y="148" fill="{text_muted}" font-family="Inter, Geist, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="15" font-weight="400">Software development &amp; UI design</text>

  <!-- Línea divisoria horizontal -->
  <line x1="48" y1="170" x2="634" y2="170" stroke="{border}" stroke-width="1"/>

  <!-- Estadísticas integradas -->
  <text x="48" y="212" fill="{text_main}" font-family="Inter, Geist, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="30" font-weight="700" letter-spacing="-0.02em">{stats["total"]:,}</text>
  <text x="48" y="232" fill="{text_muted}" font-family="Inter, Geist, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="12" font-weight="500">Contributions (1y)</text>

  <text x="195" y="212" fill="{text_main}" font-family="Inter, Geist, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="30" font-weight="700" letter-spacing="-0.02em">{stats["current"]} d</text>
  <text x="195" y="232" fill="{text_muted}" font-family="Inter, Geist, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="12" font-weight="500">Current streak</text>

  <text x="330" y="212" fill="{text_main}" font-family="Inter, Geist, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="30" font-weight="700" letter-spacing="-0.02em">{stats["longest"]} d</text>
  <text x="330" y="232" fill="{text_muted}" font-family="Inter, Geist, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="12" font-weight="500">Longest streak</text>

  <!-- Actividad últimos 30 días -->
  <g>
    {grid_svg}
  </g>
  <text x="468" y="246" fill="{text_muted}" font-family="Inter, Geist, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="11">Last 30 days</text>

  <!-- Slot reservado para la ilustración (x: 660..920, y: 24..246) -->
  <g id="illustration-slot" transform="translate(675, 25)">
    <rect x="0" y="0" width="245" height="220" rx="8" fill="none" stroke="{border}" stroke-width="1" stroke-dasharray="5 5"/>
    <text x="122" y="106" text-anchor="middle" fill="{text_muted}" font-family="Inter, monospace" font-size="12">SVG slot</text>
    <text x="122" y="126" text-anchor="middle" fill="{text_muted}" font-family="Inter, monospace" font-size="10">245 × 220 px</text>
  </g>
</svg>
'''

def main():
    os.makedirs("assets", exist_ok=True)
    calendar = fetch_contributions()
    stats = calculate_stats(calendar)

    for theme in ("light", "dark"):
        svg_content = build_svg(stats, theme)
        out_path = os.path.join("assets", f"banner-{theme}.svg")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(svg_content)
        print(f"Generado {out_path}")

if __name__ == "__main__":
    main()
