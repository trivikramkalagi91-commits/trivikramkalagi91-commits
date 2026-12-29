#!/usr/bin/env python3
"""Generate light/dark editorial SVGs and refresh recent activity for Trivikram's GitHub profile README."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import pathlib
import re
import urllib.error
import urllib.parse
import urllib.request

USERNAME = "trivikramkalagi91-commits"
ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
README_PATH = ROOT / "README.md"

EXCLUDED_REPOS = {
    f"{USERNAME}/{USERNAME}".lower(),
    "revafyp/introtogitgithub-trivikramkalagi91-commits",
}

FONT_SANS = '-apple-system, BlinkMacSystemFont, "Segoe UI", "Helvetica Neue", Helvetica, Arial, sans-serif'
FONT_MONO = 'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace'

PALETTES = {
    "dark": {
        "text": "#e6edf3",
        "text_secondary": "#9ca6b2",
        "text_muted": "#6e7681",
        "border": "#2a313a",
        "accent": "#58a6ff",
        "status": "#3fb950",
        "node_line": "#30363d",
        "node_dim": "#484f58",
        "dots": ["#1b2028", "#163b5c", "#1f6feb", "#58a6ff", "#a5d6ff"],
    },
    "light": {
        "text": "#1f2328",
        "text_secondary": "#57606a",
        "text_muted": "#6e7781",
        "border": "#d8dee4",
        "accent": "#0969da",
        "status": "#1a7f37",
        "node_line": "#d0d7de",
        "node_dim": "#afb8c1",
        "dots": ["#eff2f5", "#c6e0ff", "#79b8ff", "#2188ff", "#0969da"],
    },
}


def http_get_json(url: str, headers: dict[str, str] | None = None) -> dict | list:
    req_headers = {"User-Agent": "profile-readme-generator"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def github_headers() -> dict[str, str]:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def fetch_merged_prs() -> list[dict]:
    query = urllib.parse.quote(f"author:{USERNAME} type:pr is:merged")
    url = f"https://api.github.com/search/issues?q={query}&per_page=100&sort=updated"
    data = http_get_json(url, github_headers())
    items = data.get("items", []) if isinstance(data, dict) else []
    prs: list[dict] = []
    for item in items:
        repo = item.get("repository_url", "").replace("https://api.github.com/repos/", "")
        if not repo or repo.lower() in EXCLUDED_REPOS:
            continue
        merged_at = (item.get("pull_request") or {}).get("merged_at") or item.get("closed_at") or ""
        prs.append(
            {
                "repo": repo,
                "number": item.get("number"),
                "title": item.get("title", "").strip(),
                "url": item.get("html_url", ""),
                "date": merged_at[:10],
            }
        )
    prs.sort(key=lambda p: (p["date"], p["number"] or 0), reverse=True)
    return prs


def fetch_contributions() -> tuple[list[dict], int]:
    """Return list of {date, count, level} over last year and total count."""
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        try:
            gql = json.dumps(
                {
                    "query": """
                    query($login: String!) {
                      user(login: $login) {
                        contributionsCollection {
                          contributionCalendar {
                            totalContributions
                            weeks {
                              contributionDays {
                                date
                                contributionCount
                                contributionLevel
                              }
                            }
                          }
                        }
                      }
                    }
                    """,
                    "variables": {"login": USERNAME},
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                "https://api.github.com/graphql",
                data=gql,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                    "User-Agent": "profile-readme-generator",
                },
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            cal = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]
            level_map = {
                "NONE": 0,
                "FIRST_QUARTILE": 1,
                "SECOND_QUARTILE": 2,
                "THIRD_QUARTILE": 3,
                "FOURTH_QUARTILE": 4,
            }
            days: list[dict] = []
            for week in cal["weeks"]:
                for day in week["contributionDays"]:
                    days.append(
                        {
                            "date": day["date"],
                            "count": day["contributionCount"],
                            "level": level_map.get(day["contributionLevel"], 0),
                        }
                    )
            return days, int(cal["totalContributions"])
        except Exception as exc:
            print(f"[warn] GraphQL contributions failed ({exc}); falling back to public API.")

    data = http_get_json(f"https://github-contributions-api.jogruber.de/v4/{USERNAME}?y=last")
    days = data.get("contributions", [])
    total = int((data.get("total") or {}).get("lastYear") or sum(d.get("count", 0) for d in days))
    return days, total


def render_hero(mode: str, merged_pr_count: int) -> str:
    p = PALETTES[mode]
    # Subtle constellation / dependency graph motif on the right side
    nodes = [
        (710, 96, 2.6, False),
        (756, 74, 3.0, False),
        (748, 146, 4.4, True),
        (798, 114, 3.2, False),
        (828, 76, 2.8, False),
        (838, 168, 3.0, False),
        (882, 128, 4.8, True),
        (878, 86, 2.4, False),
        (932, 92, 3.0, False),
        (942, 152, 3.6, True),
        (984, 118, 2.8, False),
        (786, 198, 2.6, False),
        (908, 204, 2.6, False),
        (694, 186, 2.2, False),
        (978, 188, 2.2, False),
        (856, 212, 2.2, False),
        (916, 66, 2.2, False),
    ]
    edges = [
        (0, 1), (0, 2), (1, 3), (1, 4), (2, 3), (2, 11), (2, 13),
        (3, 4), (3, 5), (3, 6), (4, 7), (5, 6), (5, 11), (5, 15),
        (6, 7), (6, 8), (6, 9), (6, 12), (7, 8), (7, 16), (8, 10),
        (8, 16), (9, 10), (9, 12), (9, 14), (10, 14), (11, 13), (12, 15),
    ]
    edge_svg = "".join(
        f'<line x1="{nodes[a][0]}" y1="{nodes[a][1]}" x2="{nodes[b][0]}" y2="{nodes[b][1]}" '
        f'stroke="{p["node_line"]}" stroke-width="1"/>'
        for a, b in edges
    )
    node_svg = []
    for idx, (cx, cy, r, accent) in enumerate(nodes):
        if accent:
            delay = f"{idx * 0.35:.2f}s"
            node_svg.append(
                f'<circle cx="{cx}" cy="{cy}" r="{r + 5}" fill="{p["accent"]}" fill-opacity="0.14" '
                f'class="pulse" style="animation-delay:{delay}"/>'
                f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{p["accent"]}"/>'
            )
        else:
            node_svg.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{p["node_dim"]}"/>')

    proof_line = f"4× hackathon podium  ·  {merged_pr_count} PRs merged  ·  Top 250 GSSoC '26"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="254" viewBox="0 0 1000 254" role="img" aria-label="Trivikram Kalagi — AI/GenAI builder and CSIT undergrad at REVA University">
<style>
  .fade {{ animation: fadeUp 0.7s ease-out both; }}
  .d1 {{ animation-delay: 0.08s; }}
  .d2 {{ animation-delay: 0.16s; }}
  .pulse {{ animation: pulse 3.2s ease-in-out infinite; }}
  @keyframes fadeUp {{
    from {{ opacity: 0; transform: translateY(6px); }}
    to {{ opacity: 1; transform: translateY(0); }}
  }}
  @keyframes pulse {{
    0%, 100% {{ opacity: 0.9; }}
    50% {{ opacity: 0.25; }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    .fade, .pulse {{ animation: none; }}
  }}
</style>

<!-- Top metadata bar -->
<text x="0" y="22" font-family='{FONT_MONO}' font-size="11" letter-spacing="1.4" fill="{p['text_muted']}">BENGALURU · IN</text>
<circle cx="718" cy="18" r="3.5" fill="{p['status']}" class="pulse"/>
<text x="1000" y="22" text-anchor="end" font-family='{FONT_MONO}' font-size="11" letter-spacing="1.2" fill="{p['text_muted']}">OPEN TO ML / GENAI INTERNSHIPS · 2027</text>
<line x1="0" y1="36" x2="1000" y2="36" stroke="{p['border']}" stroke-width="1"/>

<!-- Right dependency-graph motif -->
<g opacity="0.9">
  {edge_svg}
  {"".join(node_svg)}
</g>

<!-- Hero typography -->
<text x="0" y="84" class="fade" font-family='{FONT_MONO}' font-size="11" letter-spacing="1.6" fill="{p['accent']}">00 / PROFILE</text>
<text x="0" y="146" class="fade d1" font-family='{FONT_SANS}' font-size="54" font-weight="700" letter-spacing="-1.6" fill="{p['text']}">Trivikram Kalagi</text>
<text x="0" y="182" class="fade d1" font-family='{FONT_SANS}' font-size="18.5" font-weight="400" fill="{p['text_secondary']}">AI / GenAI builder &amp; CSIT undergrad. I build systems that ship.</text>
<text x="0" y="218" class="fade d2" font-family='{FONT_MONO}' font-size="12.5" fill="{p['text_muted']}">{html.escape(proof_line)}</text>

<line x1="0" y1="248" x2="1000" y2="248" stroke="{p['border']}" stroke-width="1"/>
</svg>
'''


def render_record(mode: str, merged_pr_count: int) -> str:
    p = PALETTES[mode]
    cells = [
        ("01", "2nd Place", "Sarvam Hackathon · Ripple · REVA Univ"),
        ("02", "3rd Place", "YC Fall '26 × Moss · Litigo · BLR"),
        ("03", "Top 250", f"GSSoC '26 · {merged_pr_count} PRs merged upstream"),
        ("04", "4× Podium", "Team lead in national & college events"),
        ("05", "9.74 SGPA", "B.Tech CSIT · REVA Univ (2025–2029)"),
        ("06", "50-Day Badge", "LeetCode 2026 · C++ & SQL practice"),
    ]
    cell_svgs: list[str] = []
    col_w = 333.33
    row_ys = [56, 134]
    for idx, (num, title, subtitle) in enumerate(cells):
        col = idx % 3
        row = idx // 3
        x = col * col_w + (0 if col == 0 else 24)
        y = row_ys[row]
        cell_svgs.append(
            f'<text x="{x:.1f}" y="{y}" font-family=\'{FONT_MONO}\' font-size="10.5" letter-spacing="1" fill="{p["accent"]}">{num}</text>'
            f'<text x="{x:.1f}" y="{y + 26}" font-family=\'{FONT_SANS}\' font-size="22" font-weight="600" letter-spacing="-0.4" fill="{p["text"]}">{html.escape(title)}</text>'
            f'<text x="{x:.1f}" y="{y + 46}" font-family=\'{FONT_SANS}\' font-size="12.5" fill="{p["text_muted"]}">{html.escape(subtitle)}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="198" viewBox="0 0 1000 198" role="img" aria-label="Record: 2nd Place Sarvam Hackathon, 3rd Place YC Fall 2026 x Moss, Top 250 GSSoC 26, 4x Hackathon Podium, 9.74 SGPA, LeetCode 50-Day Badge">
<text x="0" y="18" font-family='{FONT_MONO}' font-size="11" letter-spacing="1.6" fill="{p['text']}">RECORD</text>
<text x="1000" y="18" text-anchor="end" font-family='{FONT_MONO}' font-size="10.5" letter-spacing="1.2" fill="{p['text_muted']}">VERIFIED HIGHLIGHTS</text>
<line x1="0" y1="30" x2="1000" y2="30" stroke="{p['border']}" stroke-width="1"/>

<line x1="333" y1="30" x2="333" y2="196" stroke="{p['border']}" stroke-width="1"/>
<line x1="666" y1="30" x2="666" y2="196" stroke="{p['border']}" stroke-width="1"/>
<line x1="0" y1="112" x2="1000" y2="112" stroke="{p['border']}" stroke-width="1"/>

{"".join(cell_svgs)}

<line x1="0" y1="196" x2="1000" y2="196" stroke="{p['border']}" stroke-width="1"/>
</svg>
'''


def render_signal(mode: str, days: list[dict], total: int, today_str: str) -> str:
    p = PALETTES[mode]
    if not days:
        return ""
    active_days = sum(1 for d in days if d.get("count", 0) > 0)

    # Group days into Sunday-starting columns
    first_date = dt.date.fromisoformat(days[0]["date"])
    pad_start = (first_date.weekday() + 1) % 7  # Sunday=0 .. Saturday=6
    grid_items: list[dict | None] = [None] * pad_start + list(days)
    num_weeks = (len(grid_items) + 6) // 7

    dot_size = 13.0
    step_x = (1000.0 - dot_size) / max(num_weeks - 1, 1)
    step_y = 17.5
    grid_y0 = 56.0

    # Month labels (placed at the first week containing day 1..7 of each new month)
    month_svgs: list[str] = []
    last_month = None
    last_label_x = -999.0
    for w in range(num_weeks):
        week_slice = grid_items[w * 7 : w * 7 + 7]
        for item in week_slice:
            if item is None:
                continue
            d_obj = dt.date.fromisoformat(item["date"])
            if d_obj.month != last_month and d_obj.day <= 7:
                x = w * step_x
                if x - last_label_x >= 44:
                    month_svgs.append(
                        f'<text x="{x:.1f}" y="47" font-family=\'{FONT_MONO}\' font-size="10" fill="{p["text_muted"]}">{d_obj.strftime("%b")}</text>'
                    )
                    last_label_x = x
                last_month = d_obj.month
                break

    rect_svgs: list[str] = []
    for idx, item in enumerate(grid_items):
        if item is None:
            continue
        w = idx // 7
        row = idx % 7
        x = w * step_x
        y = grid_y0 + row * step_y
        lvl = max(0, min(4, int(item.get("level", 0))))
        fill = p["dots"][lvl]
        cnt = item.get("count", 0)
        label = f"{item['date']}: {cnt} contribution{'s' if cnt != 1 else ''}"
        rect_svgs.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{dot_size:.1f}" height="{dot_size:.1f}" rx="3" fill="{fill}">'
            f"<title>{html.escape(label)}</title></rect>"
        )

    # Legend swatches strictly flush-right to x=1000
    more_x = 1000.0
    swatches_end_x = more_x - 36.0
    swatch_w = 11.0
    swatch_step = 15.0
    legend_x0 = swatches_end_x - (4 * swatch_step + swatch_w)
    legend_svgs = [
        f'<text x="{legend_x0 - 8:.1f}" y="196" text-anchor="end" font-family=\'{FONT_MONO}\' font-size="10" fill="{p["text_muted"]}">Less</text>'
    ]
    for i, color in enumerate(p["dots"]):
        lx = legend_x0 + i * swatch_step
        legend_svgs.append(
            f'<rect x="{lx:.1f}" y="187" width="{swatch_w:.0f}" height="{swatch_w:.0f}" rx="2.5" fill="{color}"/>'
        )
    legend_svgs.append(
        f'<text x="{more_x:.1f}" y="196" text-anchor="end" font-family=\'{FONT_MONO}\' font-size="10" fill="{p["text_muted"]}">More</text>'
    )

    stats_text = f"{total:,} contributions  ·  {active_days} active days"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="206" viewBox="0 0 1000 206" role="img" aria-label="Signal: {total} GitHub contributions over the last 12 months">
<text x="0" y="18" font-family='{FONT_MONO}' font-size="11" letter-spacing="1.6" fill="{p['text']}">SIGNAL</text>
<text x="64" y="18" font-family='{FONT_SANS}' font-size="12" fill="{p['text_muted']}">last 12 months</text>
<text x="1000" y="18" text-anchor="end" font-family='{FONT_MONO}' font-size="11" fill="{p['text_muted']}">{html.escape(stats_text)}</text>
<line x1="0" y1="30" x2="1000" y2="30" stroke="{p['border']}" stroke-width="1"/>

{"".join(month_svgs)}
{"".join(rect_svgs)}

<text x="0" y="196" font-family='{FONT_MONO}' font-size="10" fill="{p['text_muted']}">Updated {today_str}</text>
{"".join(legend_svgs)}
</svg>
'''


def render_footer(mode: str, year: int) -> str:
    p = PALETTES[mode]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="48" viewBox="0 0 1000 48" role="img" aria-label="Ship fast. Verify always. Bengaluru.">
<line x1="0" y1="8" x2="1000" y2="8" stroke="{p['border']}" stroke-width="1"/>
<text x="0" y="32" font-family='{FONT_MONO}' font-size="10.5" letter-spacing="1.4" fill="{p['text_muted']}">SHIP FAST  ·  VERIFY ALWAYS  ·  BENGALURU</text>
<text x="1000" y="32" text-anchor="end" font-family='{FONT_MONO}' font-size="10.5" letter-spacing="1.4" fill="{p['text_muted']}">TRIVIKRAM KALAGI  ·  {year}</text>
</svg>
'''


def update_readme_activity(prs: list[dict], today_str: str) -> None:
    if not README_PATH.exists():
        return
    content = README_PATH.read_text(encoding="utf-8")
    start_marker = "<!-- ACTIVITY:START -->"
    end_marker = "<!-- ACTIVITY:END -->"
    if start_marker not in content or end_marker not in content:
        return

    repos = sorted({p["repo"].split("/")[-1] for p in prs})
    lines = [
        start_marker,
        "",
        f"_Updated automatically on {today_str} (IST) from public GitHub activity._",
        "",
        f"**Merged pull requests:** {len(prs)} across {', '.join(repos)}.",
        "",
    ]
    for pr in prs[:5]:
        title = pr["title"]
        if len(title) > 78:
            title = title[:75].rstrip() + "…"
        lines.append(f"- `{pr['date']}` · [{pr['repo']} #{pr['number']}]({pr['url']}): {title}")
    lines.extend(["", end_marker])

    new_block = "\n".join(lines)
    pattern = re.compile(rf"{re.escape(start_marker)}.*?{re.escape(end_marker)}", re.DOTALL)
    updated = pattern.sub(new_block, content, count=1)
    if updated != content:
        README_PATH.write_text(updated, encoding="utf-8")


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    ist = dt.timezone(dt.timedelta(hours=5, minutes=30))
    now_ist = dt.datetime.now(ist)
    today_str = now_ist.strftime("%Y-%m-%d")

    prs = fetch_merged_prs()
    days, total = fetch_contributions()

    print(f"Fetched {len(prs)} merged PRs and {total} contributions across {len(days)} days.")

    for mode in ("dark", "light"):
        (ASSETS_DIR / f"hero-{mode}.svg").write_text(render_hero(mode, len(prs)), encoding="utf-8")
        (ASSETS_DIR / f"record-{mode}.svg").write_text(render_record(mode, len(prs)), encoding="utf-8")
        if days:
            (ASSETS_DIR / f"signal-{mode}.svg").write_text(
                render_signal(mode, days, total, today_str), encoding="utf-8"
            )
        (ASSETS_DIR / f"footer-{mode}.svg").write_text(render_footer(mode, now_ist.year), encoding="utf-8")

    update_readme_activity(prs, today_str)
    print("Assets updated successfully.")


if __name__ == "__main__":
    main()
