"""Builds the static pages from data/opportunities.json.
data/checked.json holds your manual checks; it wins over the sheet and survives the daily sync."""
import json, re, datetime, html, pathlib
from email.utils import parsedate_to_datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://www.saopportunity.co.za"
TODAY = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=2)).date()
# Listings whose link is a third-party blog stay hidden until you use the official link.
THIRD_PARTY = ("studentroom.co.za", "graduates24.com", "fundiconnect.co.za", "allbursaries.co.za")
CATS = {"bursaries": ("Bursaries", ["Bursary"]), "jobs": ("Jobs", ["Job"]),
        "learnerships": ("Learnerships & Internships", ["Learnership", "Internship"]),
        "funding": ("Business Funding", ["Funding", "Grant"]), "tenders": ("Tenders", ["Tender"])}
e = lambda s: html.escape(str(s or ""))

def to_date(v):
    v = (v or "").strip()
    if not v: return None
    if re.match(r"\d{4}-\d\d-\d\d", v): return datetime.date.fromisoformat(v[:10])
    m = re.match(r"\w{3} (\w{3} \d\d \d{4})", v)
    return datetime.datetime.strptime(m.group(1), "%b %d %Y").date() if m else None

def load():
    checked = json.loads((ROOT / "data/checked.json").read_text())
    out, seen = [], set()
    for o in json.loads((ROOT / "data/opportunities.json").read_text()):
        o = {**o, **checked.get(o["id"], {})}
        url = o.get("source_url", "")
        if (o.get("status", "Published") != "Published" or o.get("category") == "Guide" or o.get("hold")
                or not url.startswith("https://") or any(d in url for d in THIRD_PARTY)):
            continue
        if o["id"] in seen:  # the sheet can repeat an ID
            continue
        seen.add(o["id"])
        o["slug"] = re.sub(r"[^a-z0-9-]", "-", o["id"].lower())
        o["date"] = to_date(o.get("deadline"))
        o["closed"] = bool(o["date"] and o["date"] < TODAY)
        out.append(o)
    return sorted(out, key=lambda o: (o["closed"], o["date"] or datetime.date.max, o["title"]))

def when(o):
    if not o["date"]: return "No closing date listed. Confirm on the official site."
    return ("Closed " if o["closed"] else "Closes ") + f'{o["date"].day} {o["date"]:%B %Y}'

ITEMS = load()
NAV = [(k, v) for k, v in CATS.items() if any(o["category"] in v[1] for o in ITEMS)]

def page(path, title, desc, body):
    nav = "".join(f'<a class="nav-link" href="/{k}.html">{e(v[0])}</a>' for k, v in NAV)
    url = SITE + "/" + ("" if path == "index.html" else path)
    out = ROOT / path
    out.parent.mkdir(exist_ok=True)
    out.write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}">
<link rel="icon" href="/logo.png"><link rel="stylesheet" href="/assets/style.css">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-2047215573048164" crossorigin="anonymous"></script>
</head><body>
<header class="site-header"><div class="nav-inner"><a class="brand" href="/"><img class="brand-logo" src="/logo.png" alt="SA Opportunity Hub"></a>
<nav class="nav-links">{nav}<a class="nav-link" href="/guides.html">Guides</a><a class="nav-link" href="/checklists.html">Checklists</a><a class="nav-link" href="/templates.html">Templates</a><a class="nav-link" href="/funding-directory.html">Funding Directory</a></nav></div></header>
<main>{body}</main>
<footer><div class="footer-bottom"><span>&copy; {TODAY.year} SA Opportunity Hub</span><span><a href="/about.html">About</a> &middot; <a href="/how-we-check.html">How we check</a> &middot; <a href="/contact.html">Contact</a> &middot; <a href="/privacy.html">Privacy</a> &middot; <a href="/terms.html">Terms</a></span><span>Never pay a fee to apply. Always confirm on the official website.</span></div></footer>
</body></html>
""", encoding="utf-8")

def checked_tag(o):
    return f'<p class="opp-meta">Checked on {e(o["checked_on"])}</p>' if o.get("checked_on") else ""

def cards(items):
    if not items: return "<p>Nothing here right now.</p>"
    return '<div class="cards-grid">' + "".join(
        f'<article class="opp-card"><span class="opp-meta">{e(o["category"])} &middot; {e(o.get("province"))}</span>'
        f'<h3><a href="/opportunities/{o["slug"]}.html">{e(o["title"])}</a></h3><p class="opp-meta"><strong>{when(o)}</strong></p>'
        f'{checked_tag(o)}<p class="opp-summary">{e(o.get("summary"))}</p><a class="btn btn-navy btn-sm" href="/opportunities/{o["slug"]}.html">View details</a></article>'
        for o in items) + "</div>"

def block(title, items):
    return f'<div class="container"><div class="section-head"><h2>{title}</h2></div>{cards(items)}</div>'

def ul(items):
    return "<ul>" + "".join(f"<li>{e(i)}</li>" for i in items or ["Confirm on the official website"]) + "</ul>"

folder = ROOT / "opportunities"
if folder.exists():
    for f in folder.glob("*.html"): f.unlink()
for o in ITEMS:
    checked = f'<p><strong>Checked on:</strong> {e(o["checked_on"])} &middot; <a href="/how-we-check.html">What this means</a></p>' if o.get("checked_on") else ""
    note = f'<div class="trust-notice">{e(o["note"])}</div>' if o.get("note") else ""
    if o.get("checked_sources"):
        note += '<p class="opp-meta">Checked against: ' + "; ".join(f'<a href="{e(x["url"])}" rel="noopener" target="_blank">{e(x["name"])}</a>' for x in o["checked_sources"]) + ".</p>"
    how = ""
    if o.get("how_to_apply"):
        how = (f'<h2>How to apply</h2>{ul(o["how_to_apply"])}<p class="opp-meta">Based on <a href="{e(o["how_source"])}" rel="noopener" target="_blank">{e(o["how_source_name"])}</a>, '
               f'read {e(o["how_read"])}. Rules can change.</p>')
    page(f'opportunities/{o["slug"]}.html', o["title"] + " | SA Opportunity Hub", o.get("summary", ""),
         f'<div class="container page"><article class="panel"><h1>{e(o["title"])}</h1><p><strong>{when(o)}</strong> &middot; {e(o.get("province"))}</p>{checked}{note}'
         f'<p>{e(o.get("summary"))}</p><h2>Who can apply</h2>{ul(o.get("eligibility"))}<h2>Documents to prepare</h2>{ul(o.get("documents"))}'
         f'{how}<h2>Official source</h2><p><a class="btn btn-gold" href="{e(o["source_url"])}" rel="noopener" target="_blank">Visit official website</a></p></article></div>')

READY = ('<div class="container"><div class="panel" style="margin-top:28px"><h2>Check that you are ready before you apply</h2>'
         '<p>Use our free 10-point check to find missing documents and common mistakes.</p>'
         '<p style="margin-top:12px"><a class="btn btn-gold" href="/funding-ready-guide.html">Start the free check</a></p></div></div>')
for k, (name, cats) in CATS.items():
    mine = [o for o in ITEMS if o["category"] in cats]
    if mine:
        page(f"{k}.html", f"{name} in South Africa | SA Opportunity Hub", f"{name} with eligibility, documents and official links.",
             (READY if k == "funding" else "") + block(f"{name}: open", [o for o in mine if not o["closed"]]) + (block("Closed", [o for o in mine if o["closed"]]) if any(o["closed"] for o in mine) else ""))

home = (ROOT / "scripts/home_extra.html").read_text()
page("index.html", "SA Opportunity Hub | South African bursaries, learnerships and jobs",
     "South African bursaries, learnerships, jobs, business funding and practical application guides.",
     '<section class="hero"><div class="hero-inner"><h1>Your Next Opportunity Starts Here.</h1><p>South African bursaries, learnerships, jobs and funding, with practical application guides.</p></div></section>'
     + block("Open opportunities", [o for o in ITEMS if not o["closed"]]) + home)

pages = [p for p in ["", "guides.html", "checklists.html", "funding-directory.html", "templates.html", "how-we-check.html", "about.html", "contact.html", "privacy.html", "terms.html"]]
pages += sorted(p.name for p in ROOT.glob("*-guide.html")) + [f"{k}.html" for k, _ in NAV] + [f'opportunities/{o["slug"]}.html' for o in ITEMS]
(ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"<url><loc>{SITE}/{p}</loc></url>\n" for p in pages) + "</urlset>\n")
print(len(ITEMS), "listings:", [o["id"] for o in ITEMS])
