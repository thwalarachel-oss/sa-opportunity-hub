"""Builds the listing pages from data/opportunities.json (synced daily from the Google Sheet).
data/checked.json   your manual checks; they win over the sheet and survive the daily sync
data/details.json   organisation, level of education, age limits and how each listing was checked
data/first_seen.json  the day each listing first appeared; new ones are added by this script
data/site.json      settings; alerts_url switches on email alerts"""
import json, re, datetime, html, pathlib
from email.utils import format_datetime
from urllib.parse import quote, urlencode
from shell import SITE, header, footer, tags, crumbs, ld, dress, updated

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAST = datetime.timezone(datetime.timedelta(hours=2))
TODAY = datetime.datetime.now(SAST).date()
# Listings whose link is a third-party blog stay hidden until you use the official link.
THIRD_PARTY = ("studentroom.co.za", "graduates24.com", "fundiconnect.co.za", "allbursaries.co.za")
CATS = {"bursaries": ("Bursaries", ["Bursary"]), "jobs": ("Jobs", ["Job"]),
        "learnerships": ("Learnerships & Internships", ["Learnership", "Internship"]),
        "funding": ("Business Funding", ["Funding", "Grant"]), "tenders": ("Tenders", ["Tender"])}
INTRO = {
    "bursaries": 'Funding for studies, with the closing date first. Before you apply, read <a href="/bursary-guide.html">how to apply for a bursary</a> and use the <a href="/checklists.html">document checklist</a>.',
    "jobs": 'Free official places to find work. For a government post you need the <a href="/z83-form-guide.html">Z83 form</a>. No experience yet? <a href="/no-experience-jobs-guide.html">Start here</a>.',
    "learnerships": 'Learn at work and earn an allowance. New to this? Read <a href="/learnership-guide.html">how learnerships work</a>. A real learnership never asks you to pay.',
    "funding": 'Grants and loans for small businesses. A loan must be paid back. Compare providers in the <a href="/funding-directory.html">funding directory</a>.',
    "tenders": 'Where government work is advertised. First time? Read <a href="/tender-guide.html">how to find and answer a tender</a> and <a href="/csd-guide.html">register on the CSD</a>.'}
LEVELS = {"matric": "In matric or finished matric", "tvet": "TVET college or N-courses", "student": "Accepted or studying at university or college", "graduate": "Diploma or degree completed", "any": "No set level, or it differs"}
CHECKS = {"official": ("Checked on an official source", "ok"), "reports": ("Checked against published reports", "part"), "general": ("Programme information, no open call confirmed", "part")}
PROVINCES = ["Eastern Cape", "Free State", "Gauteng", "KwaZulu-Natal", "Limpopo", "Mpumalanga", "Northern Cape", "North West", "Western Cape"]
e = lambda s: html.escape(str(s or ""))
data = lambda name: json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))
nice = lambda d: f"{d.day} {d:%B %Y}"
DETAILS, SEEN, SETTINGS = data("details.json"), data("first_seen.json"), data("site.json")

def to_date(v):
    v = (v or "").strip()
    if not v: return None
    if re.match(r"\d{4}-\d\d-\d\d", v): return datetime.date.fromisoformat(v[:10])
    m = re.match(r"\w{3} (\w{3} \d\d \d{4})", v)
    return datetime.datetime.strptime(m.group(1), "%b %d %Y").date() if m else None

def load():
    checked, out, ids = data("checked.json"), [], set()
    for o in data("opportunities.json"):
        o = {**o, **checked.get(o["id"], {}), **DETAILS.get(o["id"], {})}
        url = o.get("source_url", "")
        if (o.get("status", "Published") not in ("Published", "Closed") or o.get("category") == "Guide" or o.get("hold")
                or not url.startswith("https://") or any(d in url for d in THIRD_PARTY)):
            continue
        if o["id"] in ids: continue  # the sheet can repeat an ID
        ids.add(o["id"])
        o["slug"] = re.sub(r"[^a-z0-9-]", "-", o["id"].lower())
        o["date"] = to_date(o.get("deadline"))
        o["closed"] = o.get("status") == "Closed" or bool(o["date"] and o["date"] < TODAY)
        o["added"] = SEEN.setdefault(o["id"], TODAY.isoformat())
        o["key"], o["cat"] = next(((k, v[0]) for k, v in CATS.items() if o["category"] in v[1]), ("", ""))
        if not o["key"]: continue
        o["label"], o["tone"] = CHECKS.get(o.get("check"), CHECKS["reports"]) if o.get("checked_on") else ("Not checked yet", "none")
        out.append(o)
    return sorted(out, key=lambda o: (o["closed"], o["date"] or datetime.date.max, o["title"]))

def when(o):
    if not o["date"]: return "Closed" if o["closed"] else "No fixed closing date"
    return ("Closed " if o["closed"] else "Closes ") + nice(o["date"])

def age(o):
    lo, hi = o.get("age") or [None, None]
    return f"{lo} to {hi}" if lo and hi else f"{hi} or younger" if hi else f"{lo} or older" if lo else ""

ITEMS = load()
OPEN = [o for o in ITEMS if not o["closed"]]
NAV = [(k, v) for k, v in CATS.items() if any(o["key"] == k for o in ITEMS)]

def page(path, title, desc, body, head="", ads=True):
    out = ROOT / path
    out.parent.mkdir(exist_ok=True)
    ad = '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-2047215573048164" crossorigin="anonymous"></script>' if ads else ""
    out.write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">{tags(path, title, desc)}
<link rel="stylesheet" href="/assets/style.css"><script src="/assets/site.js" defer></script>{head}{ad}
</head><body>
{header(path)}
<main id="main">{body}</main>
{footer()}
</body></html>
""", encoding="utf-8")

def card(o):
    lo, hi = o.get("age") or [None, None]
    checked = f'{o["label"]}, {nice(to_date(o["checked_on"]))}' if o.get("checked_on") else o["label"]
    sponsor = f'<span class="sponsored">Sponsored by {e(o["sponsored"])}</span>' if o.get("sponsored") else ""
    return (f'<article class="opp-card" data-id="{e(o["id"])}" data-type="{e(o["category"])}" data-prov="{e(o.get("province") or "National")}" data-date="{o["date"] or ""}" data-added="{o["added"]}" '
            f'data-levels="{" ".join(o.get("levels", []))}" data-min="{lo or ""}" data-max="{hi or ""}" data-org="{e(o.get("org"))}" data-words="{e(" ".join(o.get("eligibility", [])))}">'
            f'<div class="card-top"><span class="opp-meta">{e(o["category"])} &middot; {e(o.get("province") or "National")}</span><span class="days-left" hidden></span></div>{sponsor}'
            f'<h3><a href="/opportunities/{o["slug"]}.html">{e(o["title"])}</a></h3>' + (f'<p class="opp-org">{e(o["org"])}</p>' if o.get("org") else "") +
            f'<p class="closes">{when(o)}</p><p class="opp-summary">{e(o.get("summary"))}</p><p class="check {o["tone"]}">{e(checked)}</p>'
            f'<div class="card-foot"><a class="btn btn-navy btn-sm" href="/opportunities/{o["slug"]}.html" aria-label="View details: {e(o["title"])}">View details</a><button type="button" class="save" data-save="{e(o["id"])}" aria-label="Save {e(o["title"])}" hidden>Save</button></div></article>')

grid = lambda items, short=False: f'<div class="cards-grid"{" data-short" if short else ""}>' + "".join(map(card, items)) + "</div>"
closed_block = lambda items: f'<section class="container" data-closed><h2 class="sub">Closed</h2><p class="lead">Kept so you can prepare for the next round.</p>{grid(items)}</section>' if items else ""

def finder(items, types):
    opt = lambda v, t: f'<option value="{e(v)}">{e(t)}</option>'
    pick = lambda label, name, options, first: f'<label>{label}<select name="{name}">{opt("", first)}{"".join(opt(*o) for o in options)}</select></label>'
    orgs = sorted({o["org"] for o in items if o.get("org")}, key=str.lower)
    return ('<form id="finder" class="finder" role="search" aria-label="Search listings" hidden>'
        '<label class="wide">Search<input class="input" type="search" name="q" placeholder="Try nursing, IT or Limpopo" autocomplete="off"></label>'
        + (pick("Type", "type", [("|".join(c), n) for n, c in types], "All types") if types else "")
        + pick("Province", "prov", [(p, p) for p in PROVINCES], "All provinces")
        + pick("Closing", "days", [("7", "In 7 days"), ("14", "In 14 days"), ("30", "In 30 days")], "Any time")
        + '<details id="more-filters" class="wide"><summary>More filters</summary><div class="more">'
        + pick("Your education", "level", [(k, v) for k, v in LEVELS.items() if k != "any"], "Any level")
        + '<label>Your age<input class="input" type="number" name="age" min="14" max="99" inputmode="numeric" placeholder="For example 21"></label>'
        + pick("Organisation", "org", [(o, o) for o in orgs], "All organisations")
        + pick("Sort by", "sort", [("new", "Newest first")], "Closing soonest")
        + '</div></details><label class="tick wide"><input type="checkbox" name="saved" value="1"> Show only listings I saved</label>'
        '<div class="finder-foot"><strong id="finder-count" role="status"></strong><span><button type="button" id="save-search" hidden>Save this search</button> <button type="reset">Clear</button></span></div></form>'
        '<div id="searches" class="searches" aria-label="Saved searches" hidden></div>')

def listing(items, heading, types, short=False):
    return (f'<section class="container" data-list><h2 class="{"" if short else "vh"}">{heading}</h2>{finder(items, types)}<p id="finder-none" class="empty" hidden></p>{grid(items, short)}'
            '<p class="center"><button type="button" id="show-all" class="btn btn-outline" hidden></button></p></section>')

ul = lambda items: "<ul>" + "".join(f"<li>{e(i)}</li>" for i in items or ["Confirm on the official website"]) + "</ul>"
FINDER_JS = '<script src="/assets/finder.js" defer></script>'

def calendar(o):
    """A closing date for the visitor's own calendar, with a reminder three days before."""
    day = lambda d: d.strftime("%Y%m%d")
    link, end = f'{SITE}/opportunities/{o["slug"]}.html', o["date"] + datetime.timedelta(days=1)
    esc = lambda s: re.sub(r"([\\;,])", r"\\\1", s).replace("\n", "\\n")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//SA Opportunity Hub//EN", "BEGIN:VEVENT", f'UID:{o["slug"]}@saopportunity.co.za', f"DTSTAMP:{day(TODAY)}T000000Z",
             f'DTSTART;VALUE=DATE:{day(o["date"])}', f"DTEND;VALUE=DATE:{day(end)}", "SUMMARY:" + esc("Closes today: " + o["title"]), "DESCRIPTION:" + esc(f"Check the closing time on the official website. {link}"), f"URL:{link}",
             "BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:-P3D", "DESCRIPTION:" + esc("Closes in 3 days: " + o["title"]), "END:VALARM", "END:VEVENT", "END:VCALENDAR"]
    folded = []
    for l in lines:
        while len(l.encode()) > 73:
            cut = 73
            while len(l[:cut].encode()) > 73: cut -= 1
            folded.append(l[:cut]); l = " " + l[cut:]
        folded.append(l)
    (ROOT / f'opportunities/{o["slug"]}.ics').write_bytes(("\r\n".join(folded) + "\r\n").encode())
    google = "https://calendar.google.com/calendar/render?" + urlencode({"action": "TEMPLATE", "text": "Closes today: " + o["title"], "dates": f"{day(o['date'])}/{day(end)}", "details": link})
    return (f'<section data-open-only><h2>Do not miss the date</h2><p>Add {nice(o["date"])} to your calendar.</p><div class="share-row"><a class="btn btn-outline" href="{e(google)}" rel="noopener" target="_blank">Google Calendar</a>'
            f'<a class="btn btn-outline" href="/opportunities/{o["slug"]}.ics">iPhone or Outlook</a></div></section>')

def related(o):
    same = [x for x in OPEN if x["key"] == o["key"] and x["id"] != o["id"]]
    score = lambda x: (-len(set(x.get("levels", [])) & set(o.get("levels", []))) - (x.get("province") == o.get("province")), x["date"] or datetime.date.max)
    return sorted(same, key=score)[:3]

def details(o):
    title, link = o["title"], f'{SITE}/opportunities/{o["slug"]}.html'
    facts = [("Organisation", o.get("org")), ("Closing date", nice(o["date"]) if o["date"] else "Not fixed. Confirm on the official website"), ("Where", o.get("province") or "National"),
             ("Education", "; ".join(LEVELS[l] for l in o.get("levels", []))), ("Age", age(o)), ("Listed here on", nice(to_date(o["added"]))),
             ("Last checked", nice(to_date(o["checked_on"])) if o.get("checked_on") else "Not yet")]
    table = '<dl class="facts">' + "".join(f"<div><dt>{k}</dt><dd>{e(v)}</dd></div>" for k, v in facts if v) + "</dl>"
    src = ""
    if o.get("checked_sources"):
        src = "<p>We looked at: " + "; ".join(f'<a href="{e(x["url"])}" rel="noopener" target="_blank">{e(x["name"])}</a>' for x in o["checked_sources"]) + ".</p>"
    trust = f'<div class="trust {o["tone"]}"><strong>{o["label"]}</strong>' + (f'<p>{e(o["note"])}</p>' if o.get("note") else "") + src + '<p><a href="/how-we-check.html">What our labels mean</a></p></div>'
    banner = f'<p class="closed-note"><strong>{when(o)}.</strong> <a href="/{o["key"]}.html">See what is open now</a></p>' if o["closed"] else ""
    if o.get("how_to_apply"):
        how = (f'<h2>How to apply</h2><ol>{"".join(f"<li>{e(i)}</li>" for i in o["how_to_apply"])}</ol><p class="opp-meta">Based on <a href="{e(o["how_source"])}" rel="noopener" target="_blank">{e(o["how_source_name"])}</a>, '
               f'read {e(o["how_read"])}. Rules can change.</p>')
    else:
        how = "" if o["closed"] else "<h2>How to apply</h2><p>We could not find published steps for this one. Follow the instructions on the official website.</p>"
    share = quote(f"{title}\n{when(o)}\n{link}", safe="")
    near = related(o)
    rel = "noopener sponsored" if o.get("sponsored") else "noopener"
    body = (f'<div class="container page"><nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / <a href="/{o["key"]}.html">{e(o["cat"])}</a></nav><article class="panel"><h1>{e(title)}</h1>'
            + (f'<p class="sponsored">Sponsored by {e(o["sponsored"])}</p>' if o.get("sponsored") else "") + banner
            + (f'<p class="closes" data-closes="{o["date"]}">{when(o)}</p>' if o["date"] and not o["closed"] else "")
            + f'<p class="big">{e(o.get("summary"))}</p>{table}<div class="share-row"><a class="btn btn-gold" href="{e(o["source_url"])}" rel="{rel}" target="_blank">Visit official website</a>'
            f'<button type="button" class="btn btn-outline" data-save="{e(o["id"])}" hidden>Save</button><a class="btn btn-outline" href="https://wa.me/?text={share}" rel="noopener" target="_blank">Share on WhatsApp</a></div>'
            f'<h2>Who can apply</h2>{ul(o.get("eligibility"))}<h2>Documents to prepare</h2>{ul(o.get("documents"))}{how}<p class="share-row"><a class="btn btn-gold" href="{e(o["source_url"])}" rel="{rel}" target="_blank">Visit official website</a></p>{calendar(o) if o["date"] and not o["closed"] else ""}'
            f'<h2>How we checked this</h2>{trust}'
            f'<details class="report"><summary>Report a mistake in this listing</summary><form data-send="Listing problem" data-about="{e(o["id"])}" data-thanks="Thank you. Your report was sent, and we will look at it.">'
            '<label>What is wrong?<select name="reason" required><option value="">Choose one</option><option>The link does not work</option><option>The closing date is wrong</option><option>It has closed</option><option>It looks like a scam</option><option>Something else</option></select></label>'
            '<label>Details (you can leave this empty)<textarea class="input" name="message" rows="3" maxlength="1500"></textarea></label><input class="trap" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">'
            '<button class="btn btn-navy" type="submit">Send report</button><div class="status-banner" role="status"></div></form></details></article>'
            + (f'<section class="near"><h2>More {e(o["cat"].lower())}</h2>{grid(near)}</section>' if near else "") + "</div>")
    page(f'opportunities/{o["slug"]}.html', f"{title} | SA Opportunity Hub", f'{when(o)}. {o.get("summary", "")}'[:300], body,
         crumbs(("Home", "/"), (o["cat"], f'/{o["key"]}.html'), (title, f'/opportunities/{o["slug"]}.html')) + FINDER_JS)

folder = ROOT / "opportunities"
folder.mkdir(exist_ok=True)
for f in [*folder.glob("*.html"), *folder.glob("*.ics")]: f.unlink()
for o in ITEMS: details(o)

READY = ('<div class="container slim"><div class="panel"><h2>Check that you are ready before you apply</h2><p>Use our free 10-point check to find missing documents and common mistakes.</p>'
         '<p style="margin-top:12px"><a class="btn btn-gold" href="/funding-ready-guide.html">Start the free check</a></p></div></div>')
for k, (name, cats) in CATS.items():
    mine = [o for o in ITEMS if o["key"] == k]
    if not mine: continue
    now = [o for o in mine if not o["closed"]]
    main = listing(now, "Open listings", [(c + "s", [c]) for c in cats] if len(cats) > 1 else []) if now else '<div class="container"><p class="empty">Nothing is open right now. We add new listings when we find them.</p></div>'
    page(f"{k}.html", f"{name} in South Africa | SA Opportunity Hub", f"{len(now)} open {name.lower()} listings for South Africans, with who can apply, documents, closing dates and official links.",
         f'<div class="container intro"><h1>{e(name)}</h1><p class="lead">{INTRO[k]}</p></div>' + main + (READY if k == "funding" else "") + closed_block([o for o in mine if o["closed"]]),
         crumbs(("Home", "/"), (name, f"/{k}.html")) + FINDER_JS)

count = lambda k: sum(o["key"] == k for o in OPEN)
quick = "".join(f'<a href="/{k}.html"><strong>{e(v[0].split(" &")[0].replace("Business ", ""))}</strong><span>{count(k)} open</span></a>' for k, v in NAV if count(k))
home = (ROOT / "scripts/home_extra.html").read_text(encoding="utf-8")
if SETTINGS.get("alerts_url"):  # the email alerts script is running: ask for topics too
    boxes = "".join(f'<label class="tick"><input type="checkbox" name="topic" value="{k}"> {e(v[0])}</label>' for k, v in CATS.items())
    signup = (f'<form id="alerts" action="{e(SETTINGS["alerts_url"])}" method="post" target="_blank"><fieldset><legend>Send me</legend>{boxes}<label class="tick"><input type="checkbox" name="closing" value="1" checked> Reminders before closing dates</label></fieldset>'
              f'<label>Province<select name="province"><option value="">All provinces</option>{"".join(f"<option>{p}</option>" for p in PROVINCES)}</select></label><label>Email address<input class="input" type="email" name="email" autocomplete="email" required></label>'
              '<label class="tick"><input type="checkbox" name="consent" value="yes" required> <span>Email me the listings I chose. I can unsubscribe from any email. <a href="/privacy.html">Privacy policy</a></span></label><input class="trap" name="website" tabindex="-1" autocomplete="off" aria-hidden="true"><button class="btn btn-gold" type="submit">Get alerts</button></form>')
    home = re.sub(r"<!--signup-->.*?<!--/signup-->", lambda _: signup, home, flags=re.S)
org = {"@type": "Organization", "name": "SA Opportunity Hub", "url": SITE + "/", "logo": SITE + "/logo.png"}
page("index.html", "SA Opportunity Hub | South African bursaries, learnerships and jobs",
     "Find South African bursaries, learnerships, jobs, business funding and tenders, sorted by closing date, with free application guides.",
     f'<section class="hero"><div class="hero-inner"><h1>Your Next Opportunity Starts Here.</h1><p>Bursaries, learnerships, jobs and funding for South Africans, sorted by closing date. Every listing shows how we checked it.</p><nav class="quick" aria-label="Types of opportunity">{quick}</nav></div></section>'
     + listing(OPEN, "Open now", [v for _, v in NAV], short=True) + home,
     ld({"@context": "https://schema.org", "@graph": [org, {"@type": "WebSite", "name": "SA Opportunity Hub", "url": SITE + "/", "inLanguage": "en-ZA"}]}) + FINDER_JS)

page("404.html", "Page not found | SA Opportunity Hub", "This page does not exist.",
     '<div class="container page"><article class="panel"><h1>We cannot find that page</h1><p>The listing may have been removed, or the address may be wrong.</p><p class="share-row"><a class="btn btn-gold" href="/">See open listings</a><a class="btn btn-outline" href="/guides.html">Read the guides</a></p></article></div>', '<meta name="robots" content="noindex">', ads=False)

static = sorted(p for p in ROOT.glob("*.html") if p.name not in {"index.html", "404.html", *(f"{k}.html" for k in CATS)})
for p in static: dress(p)

# A public copy of the open listings, for the news feed and the email alerts
(ROOT / "data/listings.json").write_text(json.dumps([{"id": o["id"], "title": o["title"], "type": o["key"], "province": o.get("province") or "National", "closes": str(o["date"] or ""), "added": o["added"],
    "summary": o.get("summary", ""), "url": f'{SITE}/opportunities/{o["slug"]}.html'} for o in OPEN], ensure_ascii=False, indent=1), encoding="utf-8")
(ROOT / "data/first_seen.json").write_text(json.dumps(SEEN, indent=1), encoding="utf-8")
new = sorted(OPEN, key=lambda o: o["added"], reverse=True)[:30]
stamp = lambda d: format_datetime(datetime.datetime.combine(datetime.date.fromisoformat(d), datetime.time(6), SAST))
(ROOT / "feed.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>SA Opportunity Hub: new listings</title>' + f"<link>{SITE}/</link><description>New South African bursaries, learnerships, jobs and funding</description><language>en-za</language>\n"
    + "".join(f'<item><title>{e(o["title"])}</title><link>{SITE}/opportunities/{o["slug"]}.html</link><guid isPermaLink="false">{e(o["id"])}</guid><pubDate>{stamp(o["added"])}</pubDate><description>{e(when(o) + ". " + o.get("summary", ""))}</description></item>\n' for o in new) + "</channel></rss>\n", encoding="utf-8")

urls = [("", max((o["checked_on"] for o in OPEN if o.get("checked_on")), default=""))] + [(f"{k}.html", "") for k, _ in NAV]
urls += [(p.name, updated(p.read_text(encoding="utf-8")) or "") for p in static] + [(f'opportunities/{o["slug"]}.html', max(o["added"], o.get("checked_on") or "")) for o in ITEMS]
(ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"<url><loc>{SITE}/{p}</loc>{f'<lastmod>{d}</lastmod>' if d else ''}</url>\n" for p, d in urls) + "</urlset>\n", encoding="utf-8")
print(len(ITEMS), "listings,", len(OPEN), "open")
