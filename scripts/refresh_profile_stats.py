"""Refresh the public-only statistics artwork from GitHub's REST API."""
from collections import Counter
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

def overview(metrics, languages, mobile):
    w,h=(370,232) if mobile else (740,148)
    title="Public GitHub activity: "+", ".join(f"{label} {value}" for label,value in metrics)
    part_y,title_y,num_y,label_y=(25,53,92,108) if mobile else (25,51,100,120)
    body=text(22,part_y,"F O R S A K E N   /   G I T H U B",size=8,fill=GOLD)
    body+=text(22,title_y,"Public activity",size=28,family=SERIF)
    steps=112 if len(metrics)>2 else 137
    for i,(label,value) in enumerate(metrics):
        x=22+i*steps
        body+=text(x,num_y,f"{value:,}",size=32,family=SERIF)
        body+=text(x,label_y,label,size=10,fill=BLUE)
    if mobile:
        body+='<path d="M22 128h326" stroke="#D8B779" opacity=".25"/>'
        rx,ry,rw=22,151,326
    else:
        body+='<path d="M378 24v101" stroke="#D8B779" opacity=".25"/>'
        rx,ry,rw=406,30,305
    body+=text(rx,ry,"Code by language",size=20,family=SERIF)
    total=sum(languages.values())
    shown=languages.most_common(3)
    remaining=total-sum(v for _,v in shown)
    if remaining:
        shown.append(("Other",remaining))
    colors=["#D8B779","#80A3D6","#D28C7D","#9BB9AB"]
    if shown:
        x=rx
        for i,(name,value) in enumerate(shown):
            width=rw*value/total
            title+=f", {name} {value/total:.1%}"
            body+=f'<rect x="{x:.2f}" y="{ry+16}" width="{width:.2f}" height="5" fill="{colors[i]}"/>'
            x+=width
        for i,(name,value) in enumerate(shown):
            x=rx+(i%2)*151
            y=ry+40+(i//2)*17
            body+=f'<circle cx="{x+3}" cy="{y-3.2}" r="2.7" fill="{colors[i]}"/>'
            body+=text(x+10,y,f"{name}  {value/total:.1%}",size=10,fill=IVORY)
    else:
        body+=text(rx,ry+29,"No language data yet",size=10,fill=BLUE)
    body+=text(rx,ry+(69 if mobile else 99),"Share of code bytes in public projects",size=9,fill=BLUE)
    sx,sy=(293,33) if mobile else (344,37)
    body+=f'<path d="M{sx-28} {sy+22}q15 -26 36 -27" stroke="#D8B779" stroke-opacity=".23" fill="none"/>'
    body+=jewel(sx-4,sy,.6)+jewel(sx+5,sy-7,.3)+jewel(sx-21,sy+13,.3)
    return svg(w,h,title,body)

def render():
    repos = public_repositories()
    languages = Counter()
    for r in repos:
        if r["name"] != LOGIN:
            languages.update(get(f"/repos/{LOGIN}/{quote(r['name'], safe='')}/languages"))
    prs = get("/search/issues", q=f"author:{LOGIN} is:pr is:public", per_page=1)
    if prs.get("incomplete_results"):
        raise RuntimeError("GitHub search was incomplete; keeping the previous snapshot")
    metrics=[("Public repositories",len(repos)),("Public pull requests",prs["total_count"])]
    stars=sum(r["stargazers_count"] for r in repos)
    if stars:
        metrics.append(("Stars received",stars))
    outputs={"overview.svg":overview(metrics,languages,False),"overview-mobile.svg":overview(metrics,languages,True)}
    ASSETS.mkdir(parents=True,exist_ok=True)
    for name,data in outputs.items():
        (ASSETS/name).write_text(data,encoding="utf-8",newline="\n")
    print(f"Updated {len(outputs)} assets from {len(repos)} public repositories.")

if __name__ == "__main__":
    render()
