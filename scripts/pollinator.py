"""Draw a rolling 37-week calendar of public commits authored by the profile owner."""
import datetime as dt
import json
import os
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
USER = "Yash-Tripath1"


def fetch(start, end):
    """Reject partial snapshots and deduplicate commits mirrored across repos."""
    query = f"author:{USER} is:public author-date:{start}..{end}"
    headers = {"Accept": "application/vnd.github+json"}
    if os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    commits = {}
    for page in range(1, 11):
        params = urllib.parse.urlencode(dict(q=query, per_page=100, page=page, sort="author-date", order="asc"))
        req = urllib.request.Request("https://api.github.com/search/commits?" + params, headers=headers)
        with urllib.request.urlopen(req, timeout=35) as response:
            data = json.load(response)
        total = data["total_count"]
        if data["incomplete_results"] or total > 1000:
            raise ValueError("Incomplete commit search")
        for item in data["items"]:
            if (item["author"] or {}).get("login", "").lower() != USER.lower():
                raise ValueError("Unexpected commit author")
            stamp = dt.datetime.fromisoformat(item["commit"]["author"]["date"].replace("Z", "+00:00"))
            commits[item["sha"]] = stamp.astimezone(dt.timezone.utc).date()
        if page * 100 >= total:
            break
    if not commits or len(commits) != total:
        raise ValueError("Commit search changed during pagination")
    return Counter((day-start).days for day in commits.values() if start <= day <= end)


ink, paper, rust = "#173e32", "#f7f3e7", "#ab4c2e"


def svg(bg, content, height):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 {height}">'
            '<title>The pollinator · Public commits by day</title>'
            f'<rect width="1000" height="{height}" fill="{bg}"/>{content}</svg>\n')


def months(start):
    labels = []
    for col in range(37):
        day = start + dt.timedelta(weeks=col)
        if day.day <= 7:
            labels.append(f'<text x="{35+25*col}" y="250" font-family="monospace" font-size="14" fill="{ink}">{day:%b}</text>')
    return "".join(labels)


def anim(key,frames,secs,extra=''):
 return f'<style>@media(prefers-reduced-motion:no-preference){{.{key}{{animation:{key} {secs}s linear infinite}}@keyframes {key}{{{frames}}}{extra}}}</style>'

def render(days, start):
    end = start + dt.timedelta(days=258)
    s = (f'<text x="35" y="39" font-family="Georgia,serif" font-size="28" fill="{ink}">The pollinator</text>'
         f'<text x="965" y="37" text-anchor="end" font-family="monospace" font-size="15" fill="{rust}">'
         f'{start:%d %b %Y} – {end:%d %b %Y} UTC</text>'
         '<path stroke="#cac7b4" d="M35 55H965"/>')
    stops=[];active=[d for d in sorted(days) if days[d]]
    for d in range(259):
        x=46+(d//7)*25.1+((d%7)%2)*12.55;y=81+(d%7)*21.6
        c=['#e5e4d3','#c4d3b1','#7ea386','#396c55',ink][min(days.get(d,0),4)]
        attr=''
        if days.get(d):
            i=active.index(d);p=90*i/len(active)
            stops.append((p,x,y));attr=f'class="nectar" style="--original:{c};animation-delay:{p*.16:.3f}s"'
        s+=f'<path {attr} fill="{c}" transform="translate({x:.1f} {y:.1f})" d="M0 -12L10.4 -6V6L0 12L-10.4 6V-6Z"/>'
    if not stops: return svg(paper,s+months(start),270)
    frames=''
    for i,(p,x,y) in enumerate(stops):
        frames+=f'{p:.2f}%{{transform:translate({x:.1f}px,{y:.1f}px)}}'
        if i+1<len(stops):
            _,X,Y=stops[i+1];frames+=f'{p+45/len(stops):.2f}%{{transform:translate({(x+X)/2:.1f}px,{(y+Y)/2-10:.1f}px)}}'
    frames+=f'90%,94%{{transform:translate({x:.1f}px,{y:.1f}px);opacity:1}}95%,100%{{transform:translate({x:.1f}px,{y:.1f}px);opacity:0}}'
    s+=anim('bee',frames,16,'.nectar{animation:honey 16s linear infinite}@keyframes honey{0%,5%{fill:#e8aa38}15%,42%{fill:#cf8543}55%,100%{fill:var(--original)}}.wing{animation:flutter .16s alternate infinite}@keyframes flutter{to{transform:scaleY(.48)}}')
    s+=f'<g class="bee" transform="translate({stops[0][1]} {stops[0][2]})"><g transform="rotate(-14)" stroke="#352c20" stroke-width="1.5"><path d="M-10 0l-9 -2 7 6"/><ellipse rx="13" ry="8" fill="#ffbd37"/><path d="M-7 -7Q-3 1 -7 7M1 -8Q5 0 1 8" stroke-width="4" fill="none"/><circle cx="11" r="5"/><g class="wing" fill="#fffdf1"><ellipse cx="-4" cy="-10" rx="6" ry="10" transform="rotate(-32 -4 -10)"/><ellipse cx="4" cy="-10" rx="5" ry="9" transform="rotate(22 4 -10)"/></g></g></g>'+months(start)
    return svg(paper, s, 270)


if __name__ == "__main__":
    today = dt.datetime.now(dt.timezone.utc).date()
    first = today - dt.timedelta(days=258)
    output = render(fetch(first, today), first)
    (ROOT / "assets/pollinator.svg").write_text(output, encoding="utf-8")
