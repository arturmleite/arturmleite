#!/usr/bin/env python3
"""Generate a self-contained SVG dashboard from public GitHub repository data."""
from collections import Counter
from datetime import datetime, timezone
from html import escape
import json
import os
from pathlib import Path
import urllib.error
import urllib.request

OWNER = "arturmleite"
TOKEN = os.getenv("GITHUB_TOKEN", "")
OUT = Path("images/userstats.svg")
BG, PANEL, BORDER = "#0D1117", "#161B22", "#30363D"
TEXT, MUTED = "#F0F6FC", "#8B949E"
BLUE, CYAN = "#58A6FF", "#39D0D8"
PALETTE = [BLUE, CYAN, "#A5B4FC", "#F0883E", "#D29922", "#DB61A2", "#8B949E", "#7EE787"]


def api(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "arturmleite-profile-dashboard"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request("https://api.github.com" + path, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.load(response)


def txt(x, y, value, size=14, color=TEXT, weight=400, anchor="start"):
    return f'<text x="{x}" y="{y}" fill="{color}" font-family="Arial, sans-serif" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>'


def panel(x, y, w, h, title):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="15" fill="{PANEL}" stroke="{BORDER}"/>'
            + txt(x + 24, y + 34, title, 17, TEXT, 700))


def render(repos):
    total = len(repos)
    stars = sum(r.get("stargazers_count", 0) for r in repos)
    forks = sum(r.get("forks_count", 0) for r in repos)
    languages = Counter()
    for repo in repos:
        if repo.get("fork"):
            continue
        try:
            data = api(f"/repos/{OWNER}/{repo['name']}/languages")
            languages.update(data)
        except (urllib.error.URLError, TimeoutError, KeyError):
            continue

    top_repos = sorted(repos, key=lambda r: r.get("stargazers_count", 0), reverse=True)[:5]
    top_languages = languages.most_common(6)
    largest = sorted(repos, key=lambda r: r.get("size", 0), reverse=True)[:5]
    max_stars = max([r.get("stargazers_count", 0) for r in top_repos] + [1])
    max_size = max([r.get("size", 0) for r in largest] + [1])
    total_bytes = sum(languages.values()) or 1

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="760" viewBox="0 0 1200 760" role="img" aria-labelledby="title desc">',
        '<title id="title">Artur Leite GitHub analytics dashboard</title>',
        '<desc id="desc">A dark dashboard with public repository totals, most-starred repositories, language distribution and largest repositories.</desc>',
        f'<rect width="1200" height="760" rx="20" fill="{BG}"/>',
        txt(34, 42, "GITHUB / PUBLIC REPOSITORY INSIGHTS", 12, CYAN, 700),
        txt(34, 75, "A snapshot of what I'm building", 25, TEXT, 700),
    ]
    updated = datetime.now(timezone.utc).strftime("%d %b %Y · %H:%M UTC")
    parts.append(txt(1165, 47, f"UPDATED {updated}", 10, MUTED, 600, "end"))

    metrics = [("PUBLIC REPOSITORIES", total), ("TOTAL STARS", stars), ("TOTAL FORKS", forks)]
    for i, (label, value) in enumerate(metrics):
        x = 34 + i * 382
        parts.append(f'<rect x="{x}" y="100" width="358" height="100" rx="14" fill="{PANEL}" stroke="{BORDER}"/>')
        parts.append(txt(x + 22, 135, label, 11, MUTED, 700))
        parts.append(txt(x + 22, 176, value, 30, BLUE if i == 0 else CYAN, 700))

    # Top starred repositories
    parts.append(panel(34, 220, 555, 245, "Most starred repositories"))
    for i, repo in enumerate(top_repos):
        y = 270 + i * 34
        name = repo["name"][:27]
        count = repo.get("stargazers_count", 0)
        parts.append(txt(58, y + 4, name, 12, TEXT))
        parts.append(f'<rect x="245" y="{y-10}" width="245" height="13" rx="6" fill="#21262D"/>')
        width = 245 * count / max_stars if count else 2
        parts.append(f'<rect x="245" y="{y-10}" width="{width:.1f}" height="13" rx="6" fill="{BLUE}"/>')
        parts.append(txt(560, y + 2, count, 11, MUTED, 600, "end"))

    # Language distribution
    parts.append(panel(611, 220, 555, 245, "Top languages by source-code size"))
    if top_languages:
        cx, cy, radius = 760, 350, 78
        circumference = 2 * 3.141592653589793 * radius
        offset = 0
        for i, (lang, amount) in enumerate(top_languages):
            portion = amount / total_bytes
            dash = circumference * portion
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{PALETTE[i % len(PALETTE)]}" stroke-width="25" stroke-dasharray="{dash:.2f} {circumference-dash:.2f}" stroke-dashoffset="{-offset:.2f}" transform="rotate(-90 {cx} {cy})"/>')
            offset += dash
        for i, (lang, amount) in enumerate(top_languages):
            y = 276 + i * 27
            parts.append(f'<circle cx="890" cy="{y-4}" r="5" fill="{PALETTE[i % len(PALETTE)]}"/>')
            pct = amount * 100 / total_bytes
            parts.append(txt(905, y, lang, 12, TEXT))
            parts.append(txt(1138, y, f"{pct:.1f}%", 11, MUTED, 600, "end"))
    else:
        parts.append(txt(890, 350, "No language data available yet", 13, MUTED))

    # Largest repositories
    parts.append(panel(34, 485, 555, 240, "Largest repositories (KB)"))
    for i, repo in enumerate(largest):
        y = 540 + i * 34
        name = repo["name"][:25]
        size = repo.get("size", 0)
        parts.append(txt(58, y + 4, name, 12, TEXT))
        parts.append(f'<rect x="245" y="{y-10}" width="245" height="13" rx="6" fill="#21262D"/>')
        width = 245 * size / max_size if size else 2
        parts.append(f'<rect x="245" y="{y-10}" width="{width:.1f}" height="13" rx="6" fill="{CYAN}"/>')
        parts.append(txt(560, y + 2, size, 11, MUTED, 600, "end"))

    # Language count and methodology
    parts.append(panel(611, 485, 555, 240, "How to read this dashboard"))
    parts.append(txt(640, 545, f"{len(languages)} detected languages", 23, BLUE, 700))
    parts.append(txt(640, 580, "Data is collected from public repositories owned by", 13, MUTED))
    parts.append(txt(640, 602, OWNER + ".", 13, MUTED))
    parts.append(txt(640, 642, "Language shares use GitHub's byte counts. Forks are excluded", 12, MUTED))
    parts.append(txt(640, 663, "from the language breakdown to reduce duplicated code.", 12, MUTED))
    parts.append(txt(640, 700, "Generated automatically with GitHub Actions.", 11, CYAN, 600))

    parts.append("</svg>")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(parts), encoding="utf-8")


if __name__ == "__main__":
    repos = api(f"/users/{OWNER}/repos?type=owner&per_page=100&sort=updated")
    repos = [r for r in repos if not r.get("private", True)]
    render(repos)
