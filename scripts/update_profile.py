"""Refresh the public portfolio summary using GitHub's API."""
import datetime as dt
import json
import os
import pathlib
import re
import urllib.parse
import urllib.request

owner = os.environ["GITHUB_REPOSITORY_OWNER"]
token = os.environ["GH_TOKEN"]
base = "https://api.github.com"

def api(path):
    request = urllib.request.Request(base + path, headers={
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "profile-activity-workflow",
    })
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)

user = api("/users/" + urllib.parse.quote(owner))
repos = []
page = 1
while True:
    batch = api(f"/users/{owner}/repos?type=owner&per_page=100&page={page}")
    repos.extend(batch)
    if len(batch) < 100:
        break
    page += 1

projects = [r for r in repos if not r["fork"] and not r["archived"]
            and r["name"].lower() != owner.lower()]
recent = sorted(projects, key=lambda r: r.get("pushed_at") or "", reverse=True)[:5]
now = dt.datetime.now(dt.timezone.utc)
lines = [
    "## Portfolio at a glance",
    "",
    "| Public GitHub metric | Count |",
    "| --- | ---: |",
    f"| Public repositories | {user['public_repos']} |",
    f"| Active original public projects | {len(projects)} |",
    f"| Stars across public repositories | {sum(r['stargazers_count'] for r in repos)} |",
    f"| Forks across public repositories | {sum(r['forks_count'] for r in repos)} |",
    f"| Followers | {user['followers']} |",
    "",
    "### Recently pushed projects",
    "",
]
for repo in recent:
    name = repo["name"].replace("|", "&#124;")
    pushed = (repo.get("pushed_at") or "Unknown")[:10]
    lines.append(f"- [{name}]({repo['html_url']}) — last push: {pushed}")
if not recent:
    lines.append("No eligible public projects found.")
lines.extend([
    "",
    f"*Portfolio snapshot refreshed automatically on {now:%Y-%m-%d %H:%M} UTC.*",
    "",
    "*This is an automated metadata summary, not a record of daily manual coding. "
    "The profile repository is excluded from the recent-project list.*",
])
path = pathlib.Path("README.md")
old = path.read_text(encoding="utf-8")
start = "<!-- AUTO-ACTIVITY:START -->"
end = "<!-- AUTO-ACTIVITY:END -->"
pattern = re.escape(start) + r".*?" + re.escape(end)
new_section = start + "\n" + "\n".join(lines) + "\n" + end
updated, count = re.subn(pattern, lambda _: new_section, old, flags=re.S)
if count != 1:
    raise RuntimeError("Expected exactly one activity section in README.md")
path.write_text(updated, encoding="utf-8")
