"""Generates an animated contribution-streak card for the GitHub profile README.
Runs inside GitHub Actions using GITHUB_TOKEN. No third-party servers."""
import os, json, datetime, urllib.request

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

def get_days():
    q = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    d = req("https://api.github.com/graphql", {"query": q, "variables": {"login": USER}})
    cal = d["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [(x["date"], x["contributionCount"]) for w in cal["weeks"] for x in w["contributionDays"]]
    return cal["totalContributions"], sorted(days)

try:
    total_contrib, days = get_days()
except Exception as e:
    print("warn:", e)
    total_contrib, days = 0, []

def streaks(days):
    today = datetime.date.today().isoformat()
    days = [d for d in days if d[0] <= today]
    longest = run = 0
    for _, c in days:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)
    cur, i = 0, len(days) - 1
    if i >= 0 and days[i][1] == 0:
        i -= 1  # today not done yet, keep streak alive
    while i >= 0 and days[i][1] > 0:
        cur += 1
        i -= 1
    return cur, longest

cur_streak, longest_streak = streaks(days)

BG, BORDER, TXT, MUTED, ACC = "#0d1117", "#30363d", "#c9d1d9", "#8b949e", "#58a6ff"
FONT = "'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif"

def fmt(n):
    return f"{n/1000:.1f}k" if n >= 1000 else str(n)

def streak_svg():
    W, H = 820, 190
    cx, cy, r = 410, 112, 46
    circ = 2 * 3.14159 * r
    prog = min(1, cur_streak / max(longest_streak, cur_streak, 1))
    off = circ * (1 - prog)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">
<style>
.in{{animation:in .8s ease both}}
@keyframes in{{from{{opacity:0;transform:translateY(10px)}}to{{opacity:1;transform:none}}}}
.ring{{animation:draw 1.6s cubic-bezier(.4,0,.2,1) both .4s}}
@keyframes draw{{from{{stroke-dashoffset:{circ:.1f}}}}}
.pulse{{animation:pulse 2.8s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{opacity:.2}}50%{{opacity:.7}}}}
</style>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="{BG}" stroke="{BORDER}"/>
<text x="{W/2}" y="34" fill="{TXT}" font-size="16" font-weight="600" text-anchor="middle">Contribution Streak</text>
<g class="in" style="animation-delay:.3s">
<text x="170" y="116" fill="{TXT}" font-size="32" font-weight="700" text-anchor="middle">{fmt(total_contrib)}</text>
<text x="170" y="140" fill="{MUTED}" font-size="13" text-anchor="middle">contributions, past year</text>
</g>
<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{BORDER}" stroke-width="6"/>
<circle class="ring" cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{ACC}" stroke-width="6" stroke-linecap="round"
 stroke-dasharray="{circ:.1f}" stroke-dashoffset="{off:.1f}" transform="rotate(-90 {cx} {cy})"/>
<circle class="pulse" cx="{cx}" cy="{cy}" r="{r+9}" fill="none" stroke="{ACC}"/>
<text x="{cx}" y="{cy+4}" fill="{TXT}" font-size="34" font-weight="700" text-anchor="middle">{cur_streak}</text>
<text x="{cx}" y="{cy+24}" fill="{MUTED}" font-size="12" text-anchor="middle">day streak</text>
<g class="in" style="animation-delay:.6s">
<text x="650" y="116" fill="{TXT}" font-size="32" font-weight="700" text-anchor="middle">{longest_streak}</text>
<text x="650" y="140" fill="{MUTED}" font-size="13" text-anchor="middle">longest streak (days)</text>
</g>
</svg>'''

open(f"{OUT}/stats.svg", "w", encoding="utf-8").write(streak_svg())
print(dict(total=total_contrib, streak=cur_streak, longest=longest_streak))