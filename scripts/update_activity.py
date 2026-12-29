"""Generate the profile activity dashboard from public GitHub contributions."""
import datetime as dt
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

LOGIN = "thenix09"
OUT = Path(__file__).resolve().parents[1] / "assets" / "dashboard.svg"
QUERY = """query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalPullRequestReviewContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}"""

def fetch():
    req = Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
                 "Content-Type": "application/json", "User-Agent": "thenix-profile"},
        method="POST",
    )
    with urlopen(req, timeout=45) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise RuntimeError(str(payload["errors"]))
    return payload["data"]["user"]["contributionsCollection"]

def render(data):
    cal = data["contributionCalendar"]
    weeks = cal["weeks"][-54:]
    values = [
        ("CONTRIBUTIONS", cal["totalContributions"]),
        ("COMMITS", data["totalCommitContributions"]),
        ("PULL REQUESTS", data["totalPullRequestContributions"]),
        ("PR REVIEWS", data["totalPullRequestReviewContributions"]),
    ]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="325" viewBox="0 0 1000 325" role="img" aria-label="GitHub activity over the past year">',
           '<rect x=".5" y=".5" width="999" height="324" rx="14" fill="#080405" stroke="#68252f"/>',
           '<text x="28" y="34" font-family="monospace" font-size="13" letter-spacing="3" fill="#ff6473">GITHUB / PAST YEAR</text>']
    for i,(label,value) in enumerate(values):
        x = 28 + 237*i
        svg.extend([
            f'<rect x="{x}" y="49" width="231" height="82" rx="8" fill="#16090d" stroke="#542229"/>',
            f'<text x="{x+13}" y="72" font-family="monospace" font-size="10" letter-spacing="1" fill="#d9afb7">{label}</text>',
            f'<text x="{x+13}" y="109" font-family="Arial,sans-serif" font-size="29" font-weight="700" fill="#fff4f4">{value:,}</text>',
            f'<path d="M{x+13} 118h46" stroke="#ef223e" stroke-width="2"/>',
        ])
    palette = ["#24151a", "#581a2a", "#96253b", "#d02d46", "#ff5063"]
    max_count = max((day["contributionCount"] for w in weeks for day in w["contributionDays"]), default=1) or 1
    for i,week in enumerate(weeks):
        for day in week["contributionDays"]:
            date = dt.date.fromisoformat(day["date"])
            row = (date.weekday()+1)%7
            n = day["contributionCount"]
            level = 0 if not n else min(4, 1 + (3*n)//max_count)
            x,y = 29 + i*17.45, 160 + row*18
            svg.append(f'<rect x="{x:.2f}" y="{y}" width="13.5" height="13.5" rx="2.5" fill="{palette[level]}"><title>{date}: {n} contributions</title></rect>')
    svg.extend([
        '<path d="M29 151V286" stroke="#ff6473" stroke-width="2" opacity=".65"><animateTransform attributeName="transform" type="translate" values="0 0;934 0;0 0" dur="11s" repeatCount="indefinite"/></path>',
        '<text x="28" y="307" font-family="monospace" font-size="11" fill="#bfa2aa">PUBLIC CONTRIBUTIONS · LOWER TO HIGHER INTENSITY</text>',
    ])
    for i,color in enumerate(palette):
        svg.append(f'<rect x="{880+i*18}" y="296" width="13" height="13" rx="2" fill="{color}"/>')
    svg.append("</svg>")
    return "\n".join(svg)+"\n"

if __name__ == "__main__":
    OUT.write_text(render(fetch()), encoding="utf-8")
