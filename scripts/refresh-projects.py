#!/usr/bin/env python3
"""Refresh metadata for curated projects and public repos with websites."""

import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

OUTPUT = Path(__file__).resolve().parents[1] / "data/projects.json"
DESCRIPTION_URL = re.compile(r"""\b(?:https?://|www\.)[^\s<>"']+""", re.I)


def website_url(value):
    value = (value or "").strip()
    if not value or re.search(r"[\s\\]", value):
        return None
    if "://" not in value:
        value = "https://" + value
    try:
        url = urlsplit(value)
        if url.scheme in {"http", "https"} and "." in (url.hostname or "") and url.username is None:
            return value
    except ValueError:
        pass
    return None


def description_links(description):
    links = []
    for match in DESCRIPTION_URL.findall(description):
        value = match.rstrip(".,;:!?]")
        while value.endswith(")") and value.count(")") > value.count("("):
            value = value[:-1]
        url = website_url(value)
        if url and url not in links:
            links.append(url)
    return links


def collect(repositories, portfolio):
    projects = []
    for repo in repositories:
        name = repo["name"]
        if repo["private"] or repo["archived"] or repo["fork"] or name == "sglavoie.github.io":
            continue
        description = repo["description"] or ""
        website = website_url(repo["homepage"])
        project = dict(name=name, source=repo["html_url"], description=description)
        if website:
            project["website"] = website
        else:
            if repo["homepage"]:
                print(f"Review invalid website for {name}: {repo['homepage']}", file=sys.stderr)
            candidates = description_links(description)
            if candidates:
                project["candidates"] = candidates
                print(f"Review description links for {name}: {', '.join(candidates)}", file=sys.stderr)
            elif name.lower() not in portfolio:
                continue
        projects.append(project)
    return sorted(projects, key=lambda project: project["name"].casefold())


def main():
    # gh handles pagination and surfaces API failures before the snapshot is replaced.
    result = subprocess.check_output([
        "gh", "api", "--paginate", "--slurp", "users/sglavoie/repos?type=owner&per_page=100",
    ])
    portfolio = json.loads(OUTPUT.with_name("portfolio.json").read_text(encoding="utf-8"))
    projects = collect((repo for page in json.loads(result) for repo in page), portfolio)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=OUTPUT.parent, delete=False) as temp:
        json.dump(projects, temp, indent=2, ensure_ascii=False)
        temp.write("\n")
    snapshot = Path(temp.name)
    snapshot.chmod(0o644)
    snapshot.replace(OUTPUT)
    print(f"Updated {OUTPUT.name} with {len(projects)} repositories.")


if __name__ == "__main__":
    main()
