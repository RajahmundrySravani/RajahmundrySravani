
import json
import os
import urllib.request
from pathlib import Path
from datetime import date

USERNAME = "RajahmundrySravani"
TOKEN = os.environ["GITHUB_TOKEN"]

OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)

QUERY = """
query($login: String!) {
  user(login: $login) {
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


def get_contributions():
    payload = {
        "query": QUERY,
        "variables": {"login": USERNAME}
    }

    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": USERNAME
        }
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)

    if result.get("errors"):
        raise RuntimeError(result["errors"])

    user = result["data"]["user"]

    if user is None:
        raise RuntimeError(f"GitHub user not found: {USERNAME}")

    return user["contributionsCollection"]["contributionCalendar"]


def get_level(count):
    if count == 0:
        return 0
    if count <= 2:
        return 1
    if count <= 5:
        return 2
    if count <= 9:
        return 3
    return 4


COLORS = [
    "#0B1728",
    "#0C2D4A",
    "#12508A",
    "#2A88D8",
    "#7CC7FF"
]


def generate_3d_graph(calendar):
    weeks = calendar["weeks"]

    width = 1150
    height = 470

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#020617"/>',
        '<text x="40" y="42" fill="#7DD3FC" '
        'font-size="24" font-family="Arial" font-weight="bold">'
        'CONTRIBUTION SKYLINE</text>'
    ]

    # Draw the contribution blocks.
    for week_index, week in enumerate(weeks):
        for day_index, day in enumerate(week["contributionDays"]):
            count = day["contributionCount"]
            level = get_level(count)

            x = 70 + week_index * 15 + day_index * 7
            y = 250 - week_index * 2 + day_index * 7

            block_height = 3 if level == 0 else 5 + level * 8

            top = y - block_height
            color = COLORS[level]

            # Top face
            points_top = (
                f"{x},{top} "
                f"{x + 7},{top + 4} "
                f"{x},{top + 8} "
                f"{x - 7},{top + 4}"
            )

            # Left face
            points_left = (
                f"{x - 7},{top + 4} "
                f"{x},{top + 8} "
                f"{x},{y + 8} "
                f"{x - 7},{y + 4}"
            )

            # Right face
            points_right = (
                f"{x + 7},{top + 4} "
                f"{x},{top + 8} "
                f"{x},{y + 8} "
                f"{x + 7},{y + 4}"
            )

            parts.append(
                f'<polygon points="{points_left}" '
                f'fill="#08213A" stroke="#123B60" stroke-width="0.5"/>'
            )

            parts.append(
                f'<polygon points="{points_right}" '
                f'fill="#06172B" stroke="#123B60" stroke-width="0.5"/>'
            )

            parts.append(
                f'<polygon points="{points_top}" '
                f'fill="{color}" stroke="#38BDF8" stroke-opacity="0.2" '
                f'stroke-width="0.5">'
                f'<title>{day["date"]}: {count} contributions</title>'
                f'</polygon>'
            )

    total = calendar["totalContributions"]

    parts.append(
        f'<text x="40" y="425" fill="#CBD5E1" '
        f'font-size="16" font-family="Arial">'
        f'Total contributions: {total}</text>'
    )

    parts.append(
        '<text x="40" y="450" fill="#64748B" '
        'font-size="12" font-family="Arial">'
        'Generated automatically from GitHub contribution data'
        '</text>'
    )

    parts.append("</svg>")

    (OUTPUT_DIR / "contribution-3d.svg").write_text(
        "\n".join(parts),
        encoding="utf-8"
    )


def generate_activity_graph(calendar):
    days = []

    for week in calendar["weeks"]:
        days.extend(week["contributionDays"])

    if not days:
        raise RuntimeError("No contribution days were returned.")

    width = 1100
    height = 330

    left = 55
    right = 30
    top = 80
    bottom = 55

    chart_width = width - left - right
    chart_height = height - top - bottom

    counts = [day["contributionCount"] for day in days]
    maximum = max(max(counts), 1)

    points = []

    for index, count in enumerate(counts):
        x = left + index * chart_width / max(len(counts) - 1, 1)
        y = top + chart_height - (count / maximum) * chart_height
        points.append((x, y))

    line_points = " ".join(
        f"{x:.1f},{y:.1f}" for x, y in points
    )

    area_points = (
        f"{left},{top + chart_height} "
        + line_points
        + f" {left + chart_width},{top + chart_height}"
    )

    total = calendar["totalContributions"]
    active_days = sum(1 for count in counts if count > 0)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#020617"/>',

        '<text x="40" y="38" fill="#7DD3FC" '
        'font-size="23" font-family="Arial" font-weight="bold">'
        'GITHUB CODING ACTIVITY</text>',

        f'<text x="40" y="65" fill="#CBD5E1" '
        f'font-size="13" font-family="Arial">'
        f'{total} contributions  |  {active_days} active days</text>',

        f'<polygon points="{area_points}" fill="#0EA5E9" '
        f'fill-opacity="0.18"/>',

        f'<polyline points="{line_points}" fill="none" '
        f'stroke="#38BDF8" stroke-width="3" '
        f'stroke-linejoin="round" stroke-linecap="round"/>'
    ]

    # Add a few horizontal guide lines.
    for i in range(1, 5):
        y = top + chart_height * i / 5
        parts.append(
            f'<line x1="{left}" y1="{y:.1f}" '
            f'x2="{left + chart_width}" y2="{y:.1f}" '
            f'stroke="#1E3A5F" stroke-width="1"/>'
        )

    # Add month labels.
    previous_month = None

    for index, day in enumerate(days):
        current_date = date.fromisoformat(day["date"])

        if current_date.month != previous_month:
            x = left + index * chart_width / max(len(days) - 1, 1)

            parts.append(
                f'<text x="{x:.1f}" y="{height - 20}" '
                f'fill="#7DD3FC" font-size="12" '
                f'font-family="Arial">{current_date.strftime("%b")}</text>'
            )

            previous_month = current_date.month

    parts.append("</svg>")

    (OUTPUT_DIR / "activity-graph.svg").write_text(
        "\n".join(parts),
        encoding="utf-8"
    )


def main():
    calendar = get_contributions()

    generate_3d_graph(calendar)
    generate_activity_graph(calendar)

    print("Generated contribution-3d.svg")
    print("Generated activity-graph.svg")


if __name__ == "__main__":
    main()
