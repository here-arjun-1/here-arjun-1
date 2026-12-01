"""Generates animated stats SVGs for the GitHub profile README.
No third-party servers: runs inside GitHub Actions using GITHUB_TOKEN."""
import os, json, datetime, urllib.request, urllib.parse
from html import escape

USER = os.environ.get("GH_USER", "here-arjun-1")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.environ.get("OUT_DIR", "assets")
os.makedirs(OUT, exist_ok=True)

def req(url, data=None):
    h = {"Accept": "application/vnd.github+json", "User-Agent": "profile-stats"}
    if TOKEN:
        h["Authorization"] = f"Bearer {TOKEN}"
    body = json.dumps(data).encode() if data else None
    r = urllib.request.Request(url, data=body, headers=h)
    with urllib.request.urlopen(r, timeout=30) as resp:
        return json.load(resp)

def safe(fn, default):
    try:
        return fn()
    except Exception as e:
        print("warn:", e)
        return default

user = safe(lambda: req(f"https://api.github.com/users/{USER}"), {})
repos, page = [], 1
while True:
    chunk = safe(lambda: req(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner&page={page}"), [])
    repos += chunk
    if len(chunk) < 100:
        break
    page += 1
own = [r for r in repos if not r.get("fork")]
stars = sum(r.get("stargazers_count", 0) for r in own)
n_repos = user.get("public_repos", len(own))

def count(q):
    return safe(lambda: req("https://api.github.com/search/" + q)["total_count"], 0)

commits = count(f"commits?q=author:{USER}&per_page=1")
prs = count(f"issues?q=author:{USER}+type:pr&per_page=1")
issues = count(f"issues?q=author:{USER}+type:issue&per_page=1")

langs = {}
for r in own[:60]:
    d = safe(lambda: req(f"https://api.github.com/repos/{USER}/{r['name']}/languages"), {})
    for k, v in d.items():
        langs[k] = langs.get(k, 0) + v

# streak (last 12 months of public contributions)
def get_days():
    q = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    d = req("https://api.github.com/graphql", {"query": q, "variables": {"login": USER}})
    cal = d["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [(x["date"], x["contributionCount"]) for w in cal["weeks"] for x in w["contributionDays"]]
    return cal["totalContributions"], sorted(days)

total_contrib, days = safe(get_days, (0, []))

def streaks(days):
    today = datetime.date.today().isoformat()
    days = [d for d in days if d[0] <= today]
    longest = run = 0
    for _, c in days:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)
    cur, i = 0, len(days) - 1
    if i >= 0 and days[i][1] == 0:
        i -= 1 
    while i >= 0 and days[i][1] > 0:
        cur += 1
        i -= 1
    return cur, longest

cur_streak, longest_streak = streaks(days)

BG, BORDER, TXT, MUTED, ACC = "#0d1117", "#30363d", "#c9d1d9", "#8b949e", "#58a6ff"
FONT = "'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif"
COLORS = {"Go": "#00ADD8", "Java": "#b07219", "Python": "#3572A5", "HTML": "#e34c26", "CSS": "#563d7c",
          "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "Shell": "#89e051", "Dockerfile": "#384d54",
          "PLpgSQL": "#336790", "SQL": "#e38c00", "Makefile": "#427819", "C++": "#f34b7d", "C": "#555555"}
FALLBACK = ["#8957e5", "#58a6ff", "#3fb950", "#d29922", "#f778ba", "#79c0ff"]

def fmt(n):
    return f"{n/1000:.1f}k" if n >= 1000 else str(n)

def stats_svg():
    W, H = 820, 210
    rows = [("", "Stars earned", stars), ("", "Total commits", commits), ("", "Pull requests", prs),
            ("", "Issues opened", issues), ("", "Public repos", n_repos)]
    items = ""
    for i, (ic, label, val) in enumerate(rows):
        y = 62 + i * 30
        items += (f'<g class="in" style="animation-delay:{0.15*i+0.2:.2f}s">'
                  f'<circle cx="36" cy="{y-5}" r="3.5" fill="{ACC}"/>'
                  f'<text x="58" y="{y}" fill="{MUTED}" font-size="14">{label}</text>'
                  f'<text x="330" y="{y}" fill="{TXT}" font-size="15" font-weight="600" text-anchor="end">{fmt(val)}</text></g>')
    cx, cy, r = 600, 105, 52
    circ = 2 * 3.14159 * r
    prog = min(1, cur_streak / max(longest_streak, cur_streak, 1))
    off = circ * (1 - prog)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">
<style>
.in{{animation:in .7s ease both}}
@keyframes in{{from{{opacity:0;transform:translateX(-14px)}}to{{opacity:1;transform:none}}}}
.ring{{animation:draw 1.6s cubic-bezier(.4,0,.2,1) both .4s}}
@keyframes draw{{from{{stroke-dashoffset:{circ:.1f}}}}}
.pulse{{animation:pulse 2.8s ease-in-out infinite;transform-origin:{cx}px {cy}px}}
@keyframes pulse{{0%,100%{{opacity:.55}}50%{{opacity:1}}}}
.fade{{animation:in .9s ease both 1s}}
</style>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="{BG}" stroke="{BORDER}"/>
<text x="32" y="34" fill="{TXT}" font-size="16" font-weight="600">GitHub Stats</text>
<line x1="420" y1="24" x2="420" y2="{H-24}" stroke="{BORDER}"/>
{items}
<text x="500" y="34" fill="{TXT}" font-size="16" font-weight="600">Contribution Streak</text>
<circle cx="{cx}" cy="{cy+8}" r="{r}" fill="none" stroke="{BORDER}" stroke-width="6"/>
<circle class="ring" cx="{cx}" cy="{cy+8}" r="{r}" fill="none" stroke="{ACC}" stroke-width="6" stroke-linecap="round"
 stroke-dasharray="{circ:.1f}" stroke-dashoffset="{off:.1f}" transform="rotate(-90 {cx} {cy+8})"/>
<circle class="pulse" cx="{cx}" cy="{cy+8}" r="{r+10}" fill="none" stroke="{ACC}" stroke-opacity=".25"/>
<text x="{cx}" y="{cy+8}" fill="{TXT}" font-size="34" font-weight="700" text-anchor="middle">{cur_streak}</text>
<text x="{cx}" y="{cy+28}" fill="{MUTED}" font-size="12" text-anchor="middle">day streak</text>
<g class="fade">
<text x="710" y="92" fill="{TXT}" font-size="20" font-weight="600" text-anchor="middle">{longest_streak}</text>
<text x="710" y="110" fill="{MUTED}" font-size="12" text-anchor="middle">longest</text>
<text x="710" y="146" fill="{TXT}" font-size="20" font-weight="600" text-anchor="middle">{fmt(total_contrib)}</text>
<text x="710" y="164" fill="{MUTED}" font-size="12" text-anchor="middle">past year</text>
</g>
</svg>'''

def langs_svg():
    W, H = 820, 150
    tot = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda x: -x[1])[:6]
    bx, bw, by, bh = 32, W - 64, 56, 12
    segs, legend, x, fi = "", "", bx, 0
    for i, (name, v) in enumerate(top):
        col = COLORS.get(name) or FALLBACK[fi % len(FALLBACK)]
        fi += 0 if name in COLORS else 1
        w = bw * v / tot
        segs += f'<rect x="{x:.1f}" y="{by}" width="{w+0.5:.1f}" height="{bh}" fill="{col}"/>'
        x += w
        lx = 32 + (i % 3) * 262
        ly = 98 + (i // 3) * 26
        pct = 100 * v / tot
        legend += (f'<g class="in" style="animation-delay:{0.12*i+0.5:.2f}s"><circle cx="{lx+5}" cy="{ly-4}" r="5" fill="{col}"/>'
                   f'<text x="{lx+18}" y="{ly}" fill="{TXT}" font-size="13">{escape(name)}</text>'
                   f'<text x="{lx+200}" y="{ly}" fill="{MUTED}" font-size="13" text-anchor="end">{pct:.1f}%</text></g>')
    if not top:
        legend = f'<text x="32" y="100" fill="{MUTED}" font-size="13">No language data yet</text>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">
<style>
.in{{animation:in .7s ease both}}
@keyframes in{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}
.cover{{animation:slide 1.6s cubic-bezier(.4,0,.2,1) both .3s}}
@keyframes slide{{from{{transform:translateX({-(bw+20)}px)}}}}
</style>
<defs><clipPath id="bar"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="6"/></clipPath></defs>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="{BG}" stroke="{BORDER}"/>
<text x="32" y="34" fill="{TXT}" font-size="16" font-weight="600">Top Languages</text>
<g clip-path="url(#bar)"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="{BORDER}"/>{segs}
<rect class="cover" x="{bx+bw+20}" y="{by-1}" width="{bw}" height="{bh+2}" fill="{BG}"/></g>
{legend}
</svg>'''

open(f"{OUT}/stats.svg", "w", encoding="utf-8").write(stats_svg())
open(f"{OUT}/langs.svg", "w", encoding="utf-8").write(langs_svg())
print(dict(stars=stars, commits=commits, prs=prs, issues=issues, repos=n_repos,
           streak=cur_streak, longest=longest_streak, langs=list(langs)[:6]))