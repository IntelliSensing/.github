"""Refresh star counts in the IntelliSensing organization profile."""

import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

API_URL = "https://api.github.com/orgs/IntelliSensing/repos?type=public&per_page=100"
PROFILE = Path(__file__).resolve().parents[1] / "profile" / "README.md"
START = "<!-- research-repositories:start -->"
END = "<!-- research-repositories:end -->"

# Paper projects with publicly released code, datasets, or benchmark materials.
PROJECTS = {
    "UAV-VisLoc": "Large-scale dataset for UAV visual localization",
    "RS-Agent": "Intelligent agent for automating remote sensing tasks",
    "Self-in-Space": "Benchmark for spatial cognition in UAV embodied intelligence",
    "GeoChrono": "Benchmark for long-term temporal understanding in remote sensing",
    "UniRS": "Vision-language models for multi-temporal remote sensing",
    "HiRS-Agent": "Hierarchical multi-agent system for long-horizon remote sensing tasks",
    "Ground3": "Multimodal reference-guided grounding in remote sensing",
    "BTCChat": "Multimodal change captioning for bitemporal remote sensing images",
    "Graph-RHO": "Critical-path-aware graph networks for job-shop scheduling",
    "StructGeo": "Scene structure consistency for UAV–satellite geolocalization",
}


def public_repositories():
    repositories = {}
    url = API_URL
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    while url:
        request = Request(url, headers=headers)
        with urlopen(request, timeout=20) as response:
            for repository in json.load(response):
                repositories[repository["name"]] = repository["stargazers_count"]
            links = response.headers.get("Link", "").split(",")
            url = next(
                (link.split(">", 1)[0].strip()[1:] for link in links if 'rel="next"' in link),
                None,
            )
    return repositories


def main():
    readme = PROFILE.read_text(encoding="utf-8")
    before, _, generated = readme.partition(START)
    _, end, after = generated.partition(END)
    if not end or readme.count(START) != 1 or readme.count(END) != 1:
        raise SystemExit("Expected one research repository section in the profile README.")

    stars = public_repositories()
    missing = PROJECTS.keys() - stars.keys()
    if missing:
        raise SystemExit(f"Expected public repositories missing: {', '.join(sorted(missing))}")

    total = sum(stars[name] for name in PROJECTS)
    lines = [
        f"**{total:,} GitHub stars across {len(PROJECTS)} research repositories**",
        "",
        "| Project | Code or data | Stars |",
        "| --- | --- | ---: |",
    ]
    for name in sorted(PROJECTS, key=lambda name: (-stars[name], name.lower())):
        link = f"[{name}](https://github.com/IntelliSensing/{name})"
        lines.append(f"| {link} | {PROJECTS[name]} | {stars[name]:,} |")

    section = "\n\n" + "\n".join(lines) + "\n\n"
    updated = before + START + section + END + after
    if updated != readme:
        PROFILE.write_text(updated, encoding="utf-8")
    print(lines[0])


if __name__ == "__main__":
    main()
