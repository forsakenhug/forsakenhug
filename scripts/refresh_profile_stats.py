"""Refresh the public-only statistics artwork from GitHub's REST API."""
from collections import Counter
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
import json
import os

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "activity"
LOGIN = "forsakenhug"
API = "https://api.github.com"
IVORY, GOLD, BLUE = "#F1E6D1", "#D8B779", "#A8B9D5"
SERIF = "Georgia,serif"
SANS = "Verdana,DejaVu Sans,sans-serif"

def get(path, **params):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "forsakenhug-profile"}
    token = os.getenv("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    url = API + path + ("?" + urlencode(params) if params else "")
    with urlopen(Request(url, headers=headers), timeout=20) as response:
        return json.load(response)

def public_repositories():
    found, page = [], 1
    while True:
        batch = get(f"/users/{LOGIN}/repos", type="owner", per_page=100, page=page)
        found.extend(repo for repo in batch if not repo["private"] and not repo["fork"])
        if len(batch) < 100:
            return found
        page += 1

def text(x, y, content, *, size=13, fill=IVORY, family=SANS, align="start"):
    return (f'<text x="{x}" y="{y}" fill="{fill}" text-anchor="{align}" '
            f'font-family="{family}" font-size="{size}">{escape(str(content))}</text>')

def jewel(x, y, scale=1):
    return f'<path transform="translate({x} {y}) scale({scale})" fill="{GOLD}" d="M0-7 1.4-1.5 7 0 1.4 1.5 0 7-1.4 1.5-7 0-1.4-1.5z"/>'

def svg(w, h, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<title>{escape(title)}</title>'
            '<defs><linearGradient id="night" x2="100%" y2="100%"><stop stop-color="#101B34"/>'
            '<stop offset="1" stop-color="#172B48"/></linearGradient></defs>'
            f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="10" fill="url(#night)" stroke="#514A3D"/>'
            f'{body}</svg>\n')

def front(name, part, title):
    return text(22, 24, part, size=10, fill=GOLD) + text(22, 48, title, size=24, family=SERIF)

def render():
    repos = public_repositories()
    by_name = {r["name"]: r for r in repos}
    languages = Counter()
    for r in repos:
        if r["name"] != LOGIN:
            languages.update(get(f"/repos/{LOGIN}/{quote(r['name'], safe='')}/languages"))
    issues = get("/search/issues", q=f"author:{LOGIN} is:issue is:public", per_page=1)
    prs = get("/search/issues", q=f"author:{LOGIN} is:pr is:public", per_page=1)
    if any(r.get("incomplete_results") for r in (issues, prs)):
        raise RuntimeError("GitHub search was incomplete; keeping the previous snapshot")
    metrics = [("Public repositories",len(repos)),("Stars received",sum(r["stargazers_count"] for r in repos)),
               ("Public pull requests",prs["total_count"]),("Public issues opened",issues["total_count"])]
    count = front(LOGIN,"GITHUB  /  PUBLIC ACTIVITY","GitHub at a glance")
    count += jewel(343,30,.8) + jewel(320,24,.36) + jewel(331,45,.33)
    for i, (name,val) in enumerate(metrics):
        y=79+i*23
        count += text(22,y,name,fill=BLUE) + text(347,y,f"{val:,}",size=15,align="end")
    count += text(22,183,"Public records only  ·  "+datetime.now(timezone.utc).date().isoformat(),size=10,fill=GOLD)
    langs = front(LOGIN,"GITHUB  /  LANGUAGE SHARE","What the code is written in")
    choice = languages.most_common(4)
    visual_colors = ["#D8B779","#7EA6DD","#D28C7D","#A9BDAB"]
    total=sum(languages.values())
    for i, (name,b) in enumerate(choice):
        y=72+i*27
        percent=b/total*100
        langs += text(22,y,name,size=11) + text(347,y,f"{percent:.1f}%",size=11,align="end",fill=BLUE)
        langs += f'<rect x="22" y="{y+5}" width="325" height="4" rx="2" fill="#2D415E"/><rect x="22" y="{y+5}" width="{325*percent/100:.2f}" height="4" rx="2" fill="{visual_colors[i]}"/>'
    langs += text(22,183,"Bytes in public projects, not a skills ranking",size=10,fill=GOLD)
    outputs={"stats.svg":svg(370,198,"Public GitHub statistics: "+", ".join(f"{k} {v}" for k,v in metrics),count),
             "languages.svg":svg(370,198,"Top public languages: "+", ".join(f"{name} {b/total:.1%}" for name,b in choice),langs)}
    for slug, filename, title, description in [
        ("reaper-piano-humanizer","project-midi.svg","Piano Humanizer","Expressive MIDI phrasing for REAPER"),
        ("itau-backend-challenge","project-itau.svg","Itaú Backend Challenge","REST API with a rolling 60-second window"),
    ]:
        r=by_name[slug]
        label=escape(r.get("language") or "Source")
        body=text(21,32,title,size=21,family=SERIF)+text(21,53,description,size=12,fill=BLUE)
        body+=jewel(27,73,.47)+text(41,77,label,size=10,fill=GOLD)
        body+=text(348,77,f"{r['stargazers_count']} stars  ·  {r['forks_count']} forks",size=10,align="end",fill=BLUE)
        outputs[filename]=svg(370,91,title,body)
    ASSETS.mkdir(parents=True,exist_ok=True)
    for name,data in outputs.items():
        (ASSETS/name).write_text(data,encoding="utf-8",newline="\n")
    print(f"Updated {len(outputs)} assets from {len(repos)} public repositories.")

if __name__ == "__main__":
    render()
