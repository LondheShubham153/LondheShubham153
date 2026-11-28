"""Refreshes the auto-generated blocks in README.md (stdlib only).
Blocks: <!--START_SECTION:name--> ... <!--END_SECTION:name-->
  projects : live stars/forks for flagship repos (GitHub API)
  videos   : latest YouTube uploads (channel RSS)
  numbers  : live GitHub totals (followers, public repos, stars)
"""
import json, os, re, urllib.request, xml.etree.ElementTree as ET, pathlib

USER = "LondheShubham153"
ORG = "TrainWithShubham"
CHANNEL_ID = "UClboKaFwE4JHnga2hVmOasQ"
FLAGSHIP = [  # (owner/repo, one-line pitch, verified against each repo's README/description)
    ("TrainWithShubham/90DaysOfDevOps", "Structured 90-day DevOps challenge: daily tasks, real practice, job-ready skills"),
    ("LondheShubham153/kubestarter", "Kubernetes in One Shot: 12-hour tutorial companion, architecture guides, interview questions"),
    ("LondheShubham153/node-todo-cicd", "Node.js todo app for building CI/CD pipeline projects"),
    ("LondheShubham153/django-notes-app", "React + Django notes app for the TWS community to containerise and deploy"),
    ("LondheShubham153/two-tier-flask-app", "Flask + MySQL two-tier app with Docker setup"),
    ("LondheShubham153/Wanderlust-Mega-Project", "End-to-end three-tier MERN deployment on an EKS cluster"),
    ("TrainWithShubham/agentic-ai-for-devops", "Agentic AI for DevOps with local LLMs (Ollama), Kubernetes and Temporal"),
    ("TrainWithShubham/AI-BankApp-DevOps", "AI-powered Spring Boot banking app with CI/CD, Kubernetes, Helm, Terraform, monitoring and GitOps"),
]
STATS = pathlib.Path(__file__).resolve().parent.parent / "stats.json"
README = pathlib.Path(__file__).resolve().parent.parent / "README.md"

def get(url, json_=False):
    h = {"User-Agent": "profile-readme-updater"}
    if os.environ.get("GITHUB_TOKEN") and "api.github.com" in url:
        h["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
        data = r.read()
    return json.loads(data) if json_ else data

def fmt(n):
    return f"{n/1000:.1f}k".replace(".0k", "k") if n >= 1000 else str(n)

def projects():
    rows = ["| Project | What it is | ⭐ Stars | 🍴 Forks |", "| --- | --- | ---: | ---: |"]
    for full, pitch in FLAGSHIP:
        try:
            d = get(f"https://api.github.com/repos/{full}", True)
            rows.append(f"| [**{d['name']}**]({d['html_url']}) | {pitch} | {fmt(d['stargazers_count'])} | {fmt(d['forks_count'])} |")
        except Exception as e:
            print("skip", full, e)
    if len(rows) == 2: raise RuntimeError("no repos fetched")
    return "\n".join(rows)

def videos(n=6):
    ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
    root = ET.fromstring(get(f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"))
    cells = []
    for e in root.findall("a:entry", ns)[:n]:
        vid = e.find("yt:videoId", ns).text
        title = e.find("a:title", ns).text.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")
        short = title if len(title) <= 70 else title[:67] + "..."
        url = f"https://www.youtube.com/watch?v={vid}"
        cells.append(f'<td align="center" valign="top" width="33%"><a href="{url}"><img src="https://i.ytimg.com/vi/{vid}/mqdefault.jpg" width="250" alt="{title}"></a><br><a href="{url}"><sub><b>{short}</b></sub></a></td>')
    rows = ["<tr>" + "".join(cells[i:i+3]) + "</tr>" for i in range(0, len(cells), 3)]
    return "<table>\n" + "\n".join(rows) + "\n</table>"

def numbers():
    u = get(f"https://api.github.com/users/{USER}", True)
    repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100", True)
    org = get(f"https://api.github.com/orgs/{ORG}/repos?per_page=100", True)
    stars = sum(r["stargazers_count"] for r in repos + org)
    forks = sum(r["forks_count"] for r in repos + org)
    return (f"**{fmt(u['followers'])}** GitHub followers · **{u['public_repos']}** public repos · "
            f"**{fmt(stars)}** stars · **{fmt(forks)}** forks across personal + @{ORG} org")

def yt_subs():
    """Scrape the verified channel's subscriber count from its public page, matching the exact handle."""
    html = get("https://www.youtube.com/@TrainWithShubham").decode("utf8", "ignore")
    m = re.search(r"@TrainWithShubham\u2069 \u2022 \u2068([\d.,]+)([KMkm]?) subscribers", html) \
        or re.search(r'"label":"TrainWithShubham, verified[^"]*?([\d.,]+) (thousand|million) subscribers', html)
    if not m: raise RuntimeError("subscriber count not found")
    num, unit = m.group(1), m.group(2).lower()
    unit = {"thousand": "k", "million": "m"}.get(unit, unit)
    return f"{num}{unit.upper()}"

def apply_subs(text, subs):
    label = subs + "+"
    text = re.sub(r"(YouTube-)[\d.,]+[KM]?(?:\+|%2B)?(%20subscribers)", rf"\g<1>{subs}%2B\2", text)
    text = re.sub(r"(<h2>)[\d.,]+[KM]?\+?(</h2>YouTube)", rf"\g<1>{label}\2", text)
    text = re.sub(r"[\d.,]+[KM]?\+? YouTube subscribers", f"{label} YouTube subscribers", text)
    return text

def replace(text, name, body):
    pat = re.compile(rf"(<!--START_SECTION:{name}-->)(.*?)(<!--END_SECTION:{name}-->)", re.S)
    if not pat.search(text): raise SystemExit(f"marker {name} missing")
    return pat.sub(lambda m: f"{m.group(1)}\n{body}\n{m.group(3)}", text)

if __name__ == "__main__":
    t = README.read_text()
    try:
        subs = yt_subs()
        STATS.write_text(json.dumps({"youtube": subs + "+"}))
        t = apply_subs(t, subs)
        print("YouTube subscribers:", subs)
    except Exception as e:
        print(f"youtube subs failed, keeping old value: {e}")
    for name, fn in [("projects", projects), ("videos", videos), ("numbers", numbers)]:
        try: t = replace(t, name, fn())
        except SystemExit: raise
        except Exception as e: print(f"{name} failed, keeping old block: {e}")
    README.write_text(t)
    print("README updated")
