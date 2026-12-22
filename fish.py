"""Draws a fish that swims over your contribution calendar and eats each active day."""
import json, math, os, urllib.request

CELL, STEP, LEFT, TOP = 12, 16, 30, 40
COLORS = {"NONE": "#161b22", "FIRST_QUARTILE": "#0e4429", "SECOND_QUARTILE": "#006d32",
          "THIRD_QUARTILE": "#26a641", "FOURTH_QUARTILE": "#39d353"}
QUERY = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{weekday contributionLevel}}}}}}"""


def fetch(user, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"u": user}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "fish-svg"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(body["errors"])
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def render(cal):
    weeks = cal["weeks"]
    width = LEFT * 2 + len(weeks) * STEP
    height = TOP + 7 * STEP + 34

    def centre(w, d):
        return LEFT + w * STEP + CELL / 2, TOP + d * STEP + CELL / 2

    # Eating order: week by week, snaking down then up.
    food, down = [], True
    for w, week in enumerate(weeks):
        days = [d["weekday"] for d in week["contributionDays"] if d["contributionLevel"] != "NONE"]
        if days:
            food += [(w, d) for d in sorted(days, reverse=not down)]
            down = not down

    start, end = (-30, TOP + 3 * STEP), (width + 30, TOP + 3 * STEP)
    points = [start] + [centre(*c) for c in food] + [end]
    dist = [0]
    for a, b in zip(points, points[1:]):
        dist.append(dist[-1] + math.dist(a, b))
    total = dist[-1] + width * 0.45  # the rest is the swim back
    duration = max(12, min(60, total / 90))
    times = [d / total for d in dist]
    eaten_at = {c: times[i + 1] for i, c in enumerate(food)}
    anim = f'dur="{duration:.1f}s" repeatCount="indefinite"'

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
           f'<rect width="{width}" height="{height}" rx="10" fill="#0d1117"/>',
           f'<text x="{LEFT}" y="24" fill="#70a5fd" font-family="Segoe UI,sans-serif" font-size="14">'
           f'Feeding on {cal["totalContributions"]} contributions</text>']

    for w, week in enumerate(weeks):
        for day in week["contributionDays"]:
            d, level = day["weekday"], day["contributionLevel"]
            rect = f'<rect x="{LEFT + w * STEP}" y="{TOP + d * STEP}" width="{CELL}" height="{CELL}" rx="3" fill='
            out.append(rect + f'"{COLORS["NONE"]}"/>')
            if (w, d) in eaten_at:
                out.append(rect + f'"{COLORS[level]}"><animate attributeName="opacity" calcMode="discrete" '
                           f'values="1;0;0" keyTimes="0;{eaten_at[(w, d)]:.5f};1" {anim}/></rect>')

    # Progress bar fills as the fish eats.
    bar_y, bar_w = TOP + 7 * STEP + 12, len(weeks) * STEP - 4
    out.append(f'<rect x="{LEFT}" y="{bar_y}" width="{bar_w}" height="5" rx="2" fill="#161b22"/>')
    if food:
        keys = [0] + [eaten_at[c] for c in food]
        vals = [bar_w * i / len(food) for i in range(len(food) + 1)]
        out.append(f'<rect x="{LEFT}" y="{bar_y}" height="5" rx="2" fill="#bf91f3"><animate attributeName="width" '
                   f'calcMode="discrete" values="{";".join(f"{v:.1f}" for v in vals)}" '
                   f'keyTimes="{";".join(f"{k:.5f}" for k in keys)}" {anim}/></rect>')

    path = ";".join(f"{x:.1f},{y:.1f}" for x, y in points + [start])
    keys = ";".join(f"{t:.5f}" for t in times + [1])
    out.append(f'''<g><animateTransform attributeName="transform" type="translate" values="{path}" keyTimes="{keys}" {anim}/>
<g><animateTransform attributeName="transform" type="scale" calcMode="discrete" values="1 1;-1 1" keyTimes="0;{times[-1]:.5f}" {anim}/>
<path fill="#ff9e64" d="M-9 0 L-20 -8 L-17 0 L-20 8 Z"><animate attributeName="d" dur="0.4s" repeatCount="indefinite"
 values="M-9 0 L-20 -8 L-17 0 L-20 8 Z;M-9 0 L-19 -4 L-16 0 L-19 4 Z;M-9 0 L-20 -8 L-17 0 L-20 8 Z"/></path>
<path fill="#ffb86c" d="M-4 -8 Q0 -15 6 -8 Z"/>
<ellipse rx="12" ry="9" fill="#ff9e64"/>
<path fill="#0d1117" d="M2 2 L13 -3 L13 7 Z"><animate attributeName="d" dur="0.3s" repeatCount="indefinite"
 values="M2 2 L13 -3 L13 7 Z;M2 2 L13 1 L13 3 Z;M2 2 L13 -3 L13 7 Z"/></path>
<circle cx="4" cy="-3" r="2.6" fill="#fff"/><circle cx="5" cy="-3" r="1.3" fill="#0d1117"/>
</g></g></svg>''')
    return "\n".join(out)


if __name__ == "__main__":
    cal = fetch(os.environ["GITHUB_USER"], os.environ["GITHUB_TOKEN"])
    os.makedirs("assets", exist_ok=True)
    with open("assets/fish.svg", "w", encoding="utf-8") as f:
        f.write(render(cal))
