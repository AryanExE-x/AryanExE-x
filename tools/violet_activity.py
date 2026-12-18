"""Render a self-contained purple contribution summary from GitHub GraphQL."""
from datetime import date, timedelta
from pathlib import Path
import json
import os
from urllib.request import Request, urlopen

QUERY = """
query($name: String!) {
  user(login:$name) {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}"""

def fetch():
    request = Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"name": os.environ["GITHUB_REPOSITORY_OWNER"]}}).encode(),
        headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
                 "Content-Type": "application/json", "User-Agent": "violet-profile-calendar"})
    with urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise RuntimeError("Contribution data unavailable. Keeping the previous graphic.")
    weeks = payload['data']['user']['contributionsCollection']['contributionCalendar']['weeks']
    return {date.fromisoformat(d['date']): int(d['contributionCount'])
            for week in weeks for d in week['contributionDays']}

def render(counts):
    end = max(counts)
    start = end - timedelta(days=25*7 + (end.weekday()+1)%7)
    days = [start+timedelta(days=i) for i in range((end-start).days+1)]
    if not all(d in counts and counts[d]>=0 for d in days):
        raise ValueError('Incomplete contribution period')
    total = sum(counts[d] for d in days)
    active = sum(counts[d]>0 for d in days)
    span = f'{start:%d %b %Y} – {end:%d %b %Y}'
    out = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="260" viewBox="0 0 1040 260" role="img">
<title>{total} contributions over {active} active days, {span}</title>
<defs>
<linearGradient id="a" x2="1" y2=".45"><stop stop-color="#221338"/><stop offset=".6" stop-color="#100b1c"/><stop offset="1" stop-color="#090711"/></linearGradient>
</defs>
<rect x="1" y="1" width="1038" height="258" fill="url(#a)" rx="20" stroke="#392653" stroke-width="2"/>
<g font-family="Segoe UI,Arial,sans-serif">
<text x="36" y="57" fill="#c69afa" font-family="monospace" font-size="17" letter-spacing="2">GITHUB ACTIVITY</text>
<text x="33" y="119" font-weight="700" font-size="56" fill="#fbf8ff">{total}</text>
<text x="36" y="151" font-size="23" fill="#eae2fb">contributions</text>
<text x="36" y="186" fill="#bd95ff" font-size="21">{active} active days</text>
<text x="36" y="223" fill="#b8afc9" font-size="17">{span}</text>''']
    palette = ['#2c223f','#59338d','#8952de','#b686ff','#ebcaff']
    x0,y0,pitch=333,57,26
    previous = -40
    for i,d in enumerate(days):
        x,y=x0+(i//7)*pitch,y0+(i%7)*pitch
        n=counts[d]
        color=palette[(n>=1)+(n>=3)+(n>=5)+(n>=10)]
        if d.day==1 and x-previous>70 and x<964:
            out.append(f'<text x="{x}" y="40" font-size="17" fill="#cbbedd">{d:%b}</text>')
            previous=x
        out.append(f'<rect x="{x}" y="{y}" width="21" height="21" rx="4" fill="{color}"><title>{d} · {n}</title></rect>')
    out.append('</g></svg>')
    return '\n'.join(out)+'\n'

if __name__=='__main__':
    target = Path(__file__).resolve().parents[1] / "assets/violet/activity.svg"
    target.write_text(render(fetch()), encoding="utf-8")
