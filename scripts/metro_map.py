#!/usr/bin/env python3
"""Draws assets/metro-map.svg: one metro line per language, one stop per repo.
Reads public repos from the GitHub API (stdlib only). For local layout tests:
  python scripts/metro_map.py --user NAME --repos sample.json --avatar photo.jpg"""
import argparse, base64, json, os, sys, urllib.request
from xml.sax.saxutils import escape

COLORS = {"JavaScript":"#f1e05a","TypeScript":"#3178c6","HTML":"#e34c26","CSS":"#a37bd6",
          "Python":"#4b8bbe","Java":"#e8742a","Kotlin":"#a97bff","Swift":"#f05138",
          "Dart":"#00b4ab","C++":"#f34b7d","C":"#8a8a8a","Shell":"#89e051","Go":"#00add8"}
LIME = "#b9ef6a"
W, H, CX, CY = 1200, 520, 600, 262
# (side, y) slots, filled in order of repo count
SLOTS = [(1,150),(-1,150),(1,374),(-1,374),(1,262),(-1,262)]
FEATURED = ["skill-circle","private-coded-chat","fixit","faculty-expense-tracker","smart-notes"]

def get(url, token=None, raw=False):
    req = urllib.request.Request(url, headers={"User-Agent":"metro-map","Accept":"application/vnd.github+json"})
    if token: req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    return data if raw else json.loads(data)

def short(name, n=22):
    return name if len(name) <= n else name[:n-1] + "…"

def build(user, repos, avatar_b64):
    own = [r for r in repos if not r.get("fork") and not r.get("archived")
           and r.get("language") and r["name"].lower() != user.lower()]
    groups = {}
    def rank(r):
        n = r["name"].lower()
        return (0, FEATURED.index(n)) if n in FEATURED else (1, 0)
    for r in sorted(own, key=lambda r: r.get("pushed_at",""), reverse=True):
        groups.setdefault(r["language"], []).append(r)
    for g in groups.values():
        g.sort(key=rank)
    langs = sorted(groups, key=lambda l: (-len(groups[l]), l))[:len(SLOTS)]
    out = []
    a = out.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{escape(user)} repositories as a metro map, one line per language">')
    a('<defs><clipPath id="av"><circle cx="%d" cy="%d" r="44"/></clipPath>'
      '<radialGradient id="glow"><stop offset="0" stop-color="%s" stop-opacity=".22"/><stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient></defs>' % (CX, CY, LIME, LIME))
    a(f'<rect width="{W}" height="{H}" rx="14" fill="#0b0d10"/>')
    a(f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="none" stroke="#ffffff" stroke-opacity=".08"/>')
    a(f'<text x="32" y="44" font-family="Georgia,serif" font-size="24" fill="#f4f4ef">Every line is a language, <tspan font-style="italic" fill="{LIME}">every stop a project</tspan></text>')
    a(f'<circle cx="{CX}" cy="{CY}" r="130" fill="url(#glow)"/>')
    labels = []
    for i, lang in enumerate(langs):
        side, y = SLOTS[i]
        col = COLORS.get(lang, "#9a9a95")
        dy = y - CY
        x0 = CX + side * 52
        x1 = CX + side * 70
        x2 = x1 + side * abs(dy)
        first = x2 + side * 70 if dy else x1 + side * 60
        limit = CX + side * (CX - 165)          # last stop must stay inside the card
        avail = abs(limit - first)
        n = max(1, min(len(groups[lang]), 6, int(avail // 84) + 1))
        stops = groups[lang][:n]
        gap = 112 if n == 1 else min(112, avail / (n - 1))
        xs = [first + side * gap * k for k in range(n)]
        end = xs[-1] + side * 44
        pts = [(x0, CY), (x1, CY)]
        if dy: pts.append((x2, y))
        pts.append((end, y))
        d = "M" + " L".join(f"{px:.0f},{py:.0f}" for px, py in pts)
        pid = f"p{i}"
        a(f'<path id="{pid}" d="{d}" fill="none" stroke="{col}" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>')
        a(f'<circle r="6" fill="#fff"><animateMotion dur="{7+i}s" repeatCount="indefinite" begin="{i*0.8:.1f}s"><mpath xlink:href="#{pid}"/></animateMotion></circle>')
        for k, (sx, r) in enumerate(zip(xs, stops)):
            a(f'<circle cx="{sx:.0f}" cy="{y}" r="9" fill="#0b0d10" stroke="#fff" stroke-width="3"/>')
            up = (k % 2 == 0)
            ty = y - 20 if up else y + 32
            labels.append(f'<text x="{sx:.0f}" y="{ty}" text-anchor="middle" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="12" fill="#e8e8e3">{escape(short(r["name"]))}</text>')
        tx = end + side * 14
        a(f'<text x="{tx:.0f}" y="{y+4}" text-anchor="{"start" if side>0 else "end"}" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="10" letter-spacing="2" fill="{col}">{escape(lang.upper())}</text>')
    a("".join(labels))
    a(f'<circle cx="{CX}" cy="{CY}" r="52" fill="#0b0d10" stroke="{LIME}" stroke-width="4"/>')
    if avatar_b64:
        a(f'<image href="data:image/jpeg;base64,{avatar_b64}" x="{CX-44}" y="{CY-44}" width="88" height="88" clip-path="url(#av)" preserveAspectRatio="xMidYMid slice"/>')
    a(f'<text x="{CX}" y="{CY+74}" text-anchor="middle" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="12" fill="{LIME}">@{escape(user)}</text>')
    a(f'<text x="{W-24}" y="{H-18}" text-anchor="end" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="10" fill="#6b6b66">{len(own)} repositories · {len(langs)} languages</text>')
    a("</svg>")
    return "\n".join(x for x in out if x)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default=os.environ.get("GITHUB_REPOSITORY_OWNER"))
    ap.add_argument("--repos"); ap.add_argument("--avatar")
    ap.add_argument("--out", default="assets/metro-map.svg")
    o = ap.parse_args()
    if not o.user: sys.exit("need --user")
    token = os.environ.get("GITHUB_TOKEN")
    if o.repos:
        repos = json.load(open(o.repos))
    else:
        repos = get(f"https://api.github.com/users/{o.user}/repos?per_page=100&type=owner&sort=pushed", token)
    try:
        raw = open(o.avatar, "rb").read() if o.avatar else get(f"https://github.com/{o.user}.png?size=160", raw=True)
        av = base64.b64encode(raw).decode()
    except Exception as e:
        print("avatar skipped:", e); av = ""
    svg = build(o.user, repos, av)
    os.makedirs(os.path.dirname(o.out) or ".", exist_ok=True)
    open(o.out, "w", encoding="utf-8").write(svg)
    print("wrote", o.out, len(svg), "bytes")

if __name__ == "__main__":
    main()
