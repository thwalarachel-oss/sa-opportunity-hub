"""One header, footer and set of search tags for every page, including the hand-written guides.
build.py runs this each day. Edit the menu or footer here, not in the pages."""
import html, json, re, datetime

SITE = "https://www.saopportunity.co.za"
e = lambda s: html.escape(str(s or ""))
MENU = [("/bursaries.html", "Bursaries"), ("/jobs.html", "Jobs"), ("/learnerships.html", "Learnerships"), ("/funding.html", "Funding"),
        ("/tenders.html", "Tenders"), ("/guides.html", "Guides"), ("/templates.html", "Templates"), ("/checklists.html", "Checklists")]
FOOT = [("Find", MENU[:5]),
        ("Prepare", [("/guides.html", "Free guides"), ("/templates.html", "Templates"), ("/checklists.html", "Document checklists"), ("/funding-directory.html", "Funding directory"), ("/scam-guide.html", "Spot scams")]),
        ("About us", [("/about.html", "About"), ("/how-we-check.html", "How we check"), ("/advertise.html", "Advertise"), ("/contact.html", "Contact"), ("/privacy.html", "Privacy"), ("/terms.html", "Terms")])]

def header(path):
    links = "".join(f'<a class="nav-link{" active" if u[1:] == path else ""}"{" aria-current=page" if u[1:] == path else ""} href="{u}">{t}</a>' for u, t in MENU)
    return ('<header class="site-header"><a class="skip" href="#main">Skip to content</a><div class="nav-inner"><a class="brand" href="/"><img class="brand-logo" src="/assets/logo-132.png" width="44" height="44" alt=""><span>SA Opportunity Hub</span></a>'
            '<button class="menu-btn" type="button" aria-expanded="false" aria-controls="menu" hidden>Menu</button>'
            f'<nav class="nav-links" id="menu" aria-label="Main">{links}<a class="nav-link" href="/?saved=1">Saved <span id="saved-count"></span></a></nav></div></header>')

def footer():
    cols = "".join(f'<div><h2>{n}</h2><ul>{"".join(f"<li><a href={chr(34)}{u}{chr(34)}>{t}</a></li>" for u, t in links)}</ul></div>' for n, links in FOOT)
    year = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=2)).year
    return (f'<footer class="site-foot"><div class="footer-grid"><div><strong>SA Opportunity Hub</strong><p>Free to use. Never pay a fee to apply, and always confirm on the official website.</p></div>{cols}</div>'
            f'<div class="footer-bottom"><span>&copy; {year} SA Opportunity Hub</span></div></footer>')

def ld(data):
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") + "</script>"

def crumbs(*steps):
    return ld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": SITE + u} for i, (n, u) in enumerate(steps, 1)]})

def tags(path, title, desc):
    url = SITE + "/" + ("" if path == "index.html" else path)
    return (f'<link rel="canonical" href="{url}"><meta property="og:type" content="website"><meta property="og:site_name" content="SA Opportunity Hub"><meta property="og:title" content="{e(title)}">'
            f'<meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}/assets/share.png"><meta name="twitter:card" content="summary_large_image">'
            f'<meta name="theme-color" content="#0B192C"><link rel="icon" href="/assets/logo-132.png"><link rel="alternate" type="application/rss+xml" title="New listings" href="/feed.xml">')

def updated(text):
    m = re.search(r"Updated:</strong>\s*(\d{1,2} \w+ \d{4})", text)
    return datetime.datetime.strptime(m.group(1), "%d %B %Y").date().isoformat() if m else None

def dress(file):
    """Puts the shared parts into one hand-written page. Running it again changes nothing."""
    s = old = file.read_text(encoding="utf-8")
    path = file.name
    title = html.unescape(re.search(r"<title>(.*?)</title>", s, re.S).group(1).strip())
    desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', s).group(1))
    s = re.sub(r"\s*<!--shared-->.*?<!--/shared-->", "", s, flags=re.S)
    s = re.sub(r'\s*<link rel="(?:canonical|icon|stylesheet)"[^>]*>', "", s)
    extra = ""
    if path.endswith("-guide.html"):
        name = re.sub(r"\s*\|.*", "", title)
        extra = crumbs(("Home", "/"), ("Guides", "/guides.html"), (name, "/" + path))
        if updated(s):
            org = {"@type": "Organization", "name": "SA Opportunity Hub", "url": SITE}
            extra += ld({"@context": "https://schema.org", "@type": "Article", "headline": name, "description": desc, "dateModified": updated(s), "author": org, "publisher": org, "mainEntityOfPage": f"{SITE}/{path}"})
    shared = f'\n  <!--shared-->{tags(path, title, desc)}<link rel="stylesheet" href="/assets/style.css">{extra}<script src="/assets/site.js" defer></script><!--/shared-->'
    at = s.index("</title>") + 8
    s = s[:at] + shared + s[at:]
    s = re.sub(r"<header.*?</header>", lambda _: header(path), s, count=1, flags=re.S)
    s = re.sub(r"<footer.*</footer>", lambda _: footer(), s, count=1, flags=re.S)
    s = s.replace('<article class="panel article">', '<article class="panel article" id="main">', 1)
    if s != old: file.write_text(s, encoding="utf-8")
