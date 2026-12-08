"""Refresh star counts in the IntelliSensing organization profile."""

import json
import os
import re
from pathlib import Path
from urllib.request import Request, urlopen

API_URL = "https://api.github.com/orgs/IntelliSensing/repos?type=public&per_page=100"
PROFILE = Path(__file__).resolve().parents[1] / "profile" / "README.md"
START = "<!-- research-repositories:start -->"
END = "<!-- research-repositories:end -->"

# Paper projects with publicly released code, datasets, or benchmark materials.
PROJECTS = {
    "UAV-VisLoc",
    "RS-Agent",
    "Self-in-Space",
    "GeoChrono",
    "UniRS",
    "HiRS-Agent",
    "Ground3",
    "BTCChat",
    "Graph-RHO",
    "StructGeo",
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
    missing = PROJECTS - stars.keys()
    if missing:
        raise SystemExit(f"Expected public repositories missing: {', '.join(sorted(missing))}")

    total = sum(stars[name] for name in PROJECTS)
    badge = (
        '<a href="https://github.com/orgs/IntelliSensing/repositories">'
        f'<img src="https://img.shields.io/badge/GitHub%20Stars-{total:,}-9C5700'
        '?style=flat-square&amp;logo=github" '
        f'alt="{total:,} GitHub stars across our paper and dataset repositories"></a>'
    )
    updated = f"{before}{START}\n  {badge}\n  {END}{after}"
    for name in ("UAV-VisLoc", "RS-Agent"):
        link = f"- **[{name}](https://github.com/IntelliSensing/{name})**"
        updated, matches = re.subn(
            rf"^{re.escape(link)} \([\d,]+ stars\)",
            f"{link} ({stars[name]:,} stars)",
            updated,
            flags=re.MULTILINE,
        )
        if matches != 1:
            raise SystemExit(f"Expected one featured star count for {name}.")
    if updated != readme:
        PROFILE.write_text(updated, encoding="utf-8")
    print(f"{total:,} GitHub stars across {len(PROJECTS)} research repositories")


if __name__ == "__main__":
    main()
