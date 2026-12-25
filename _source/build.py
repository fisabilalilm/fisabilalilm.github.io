#!/usr/bin/env python3
"""Build fisabilalilm.com. Reads _source/content, writes the finished pages to the repository root.

    python3 _source/build.py              (SITE_OUT=/some/folder to build elsewhere)

Lecture files (notes, code, captions) and the transcript appear on a lecture's page as soon as
they exist in content/topology/NN/. Until then the page says they come with the premiere."""
import datetime as dt, html, json, os, re, shutil
from itertools import groupby
HERE = os.path.dirname(os.path.abspath(__file__))
C, A = f"{HERE}/content", f"{HERE}/site_assets"
OUT = os.environ.get("SITE_OUT") or os.path.dirname(HERE)
NOW = dt.datetime.now(dt.timezone.utc)
load = lambda p: json.load(open(p, encoding="utf-8"))
SITE, COURSE, VIDEOS = load(f"{C}/site.json"), load(f"{C}/course.json"), load(f"{C}/videos.json")
URL = "https://" + SITE["domain"]
SHOWS = {s["slug"]: s for s in SITE["shows"]}
E = lambda s: html.escape(str(s or ""), quote=True)
T = lambda ar, en: f'<span class="ar">{E(ar)}</span><span class="en" lang="en" dir="ltr">{E(en)}</span>'
AR = lambda s: f'<span lang="ar" dir="rtl">{E(s)}</span>'
MONTHS = "يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر".split()

def when(iso): return dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
def date(iso): d = when(iso); return T(f"{d.day} {MONTHS[d.month-1]} {d.year}", f"{d.day} {d:%B %Y}")
def clock(s): s = int(round(float(s))); return f"{s//3600}:{s%3600//60:02d}:{s%60:02d}" if s >= 3600 else f"{s//60}:{s%60:02d}"
def size(n): return f"{n/1e6:.1f} MB" if n >= 1e6 else f"{n/1e3:.0f} KB"
def upcoming(v): return bool(v.get("premiere")) and when(v["premiere"]) > NOW
def ld(o): return '<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False).replace("</", "<\\/") + "</script>"
def write(rel, text):
    p = f"{OUT}/{rel}"; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w", encoding="utf-8").write(text)

def page(path, title, desc, body, active="", image="/assets/logo-512.png", extra="", index=True):
    nav = "".join(f'<a href="{h}"{" class=active aria-current=page" if k == active else ""}>{T(a, e)}</a>' for h, k, a, e in
        (("/topology/", "course", "المقرّر", "Course"), ("/films/", "films", "الأفلام", "Films"), ("/shorts/", "shorts", "مقاطع قصيرة", "Shorts")))
    img = image if image.startswith("http") else URL + image
    brand = f'<a class="brand" href="/"><img src="/assets/logo.png" alt="" width="40" height="40">{T(SITE["name_ar"], SITE["name_en"])}</a>'
    return f"""<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc[:300])}">
{f'<link rel="canonical" href="{URL}{path}">' if index else '<meta name="robots" content="noindex">'}
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc[:300])}"><meta property="og:type" content="website">
<meta property="og:site_name" content="{E(SITE['name_ar'])}"><meta property="og:url" content="{URL}{path}"><meta property="og:image" content="{E(img)}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/assets/logo.png" type="image/png"><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=Tajawal:wght@400;500;700;800&display=swap" rel="stylesheet"><link rel="stylesheet" href="/assets/style.css">{extra}</head>
<body class="lang-ar"><header class="site-head"><div class="wrap bar">{brand}<button class="langtoggle" data-langtoggle type="button">English</button><nav class="nav">{nav}</nav></div></header>
<main>{body}</main>
<footer class="site-foot"><div class="wrap foot">{brand}<p>{T(SITE["lede_ar"], SITE["lede_en"])}</p><p><a href="{SITE['youtube']}">{T("قناتنا على يوتيوب", "Our YouTube channel")}</a></p></div></footer>
<script src="/assets/app.js"></script></body></html>"""

def body_text(v):
    lines = [l for l in v["text"].split("\n") if not re.fullmatch(r"\s*(#\S+\s*)*", l) or not l.strip()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
def linkify(s): return re.sub(r"https?://[^\s<]+", lambda m: f'<a href="{m.group(0)}" rel="noopener" dir="ltr">{m.group(0)}</a>', E(s))
def soon(iso): return f'<div class="soon" data-until="{E(iso)}">{T("العرض الأوّل", "Premieres")} {date(iso)}</div>'
def vcard(i, v):
    s = SHOWS[v["show"]]; q = "maxresdefault"
    return f"""<a class="card" href="/v/{i}/"><div class="thumb"><img loading="lazy" src="https://i.ytimg.com/vi/{i}/{q}.jpg" alt=""></div>
<div class="body"><div class="no">{T(s['ar'], s['en'])}</div><div class="ct">{AR(v['title'].split(' | ')[0])}</div>{soon(v['premiere']) if upcoming(v) else ''}</div></a>"""
def head(ar, en, sub="", crumbs=""):
    return f'<section class="pagehead"><div class="wrap">{crumbs}<h1>{T(ar, en)}</h1>{sub}</div></section>'
def block(ar, en, inner, more=""):
    m = f'<a class="more" href="{more}">{T("عرض الكلّ", "See all")}</a>' if more else ""
    return f'<section class="block"><div class="wrap"><div class="section-head"><h2>{T(ar, en)}</h2>{m}</div>{inner}</div></section>'
def crumbs(*items): return '<div class="crumbs">' + " / ".join(f'<a href="{h}">{t}</a>' if h else t for h, t in items) + "</div>"
HOME = ("/", T("الرئيسية", "Home"))

def lecture_dirs():
    out = {}
    for d in sorted(os.listdir(f"{C}/topology")):
        if os.path.exists(f"{C}/topology/{d}/page.json"): p = load(f"{C}/topology/{d}/page.json"); out[int(p["lecture"])] = (d, p)
    return out
def lcard(n, d, wide=False):
    v = d["video"]; dur = f'<span class="badge len" dir="ltr">{clock(v["duration_s"])}</span>' if v.get("duration_s") else ""
    return f"""<a class="card{' wide' if wide else ''}" href="/topology/{n}/"><div class="thumb"><img loading="lazy" src="/topology/{n}/cover.jpg" alt="">{dur}</div>
<div class="body"><div class="no">{T(f"المحاضرة {n}", f"Lecture {n}")}</div><div class="ct">{T(d['title']['ar'], d['title']['en'])}</div><div class="cq">{T(d['question']['ar'], d['question']['en'])}</div>{soon(v['premiere']) if upcoming(v) else ''}</div></a>"""

def lecture(n, folder, d, live):
    v = d["video"]; i = v["youtube_id"]; wait = upcoming(v); src = f"{C}/topology/{folder}"
    have = [f for f in d["files"] if f["kind"] != "cover" and os.path.exists(f"{src}/{f['name']}")]
    names = {"notes": ("ملاحظات المحاضرة (PDF)", "Lecture notes (PDF)"), "code": ("برامج المحاكاة (ZIP)", "Simulation code (ZIP)"),
             "captions_ar": ("الترجمة العربية (SRT)", "Arabic captions (SRT)"), "captions_en": ("الترجمة الإنجليزية (SRT)", "English captions (SRT)")}
    if have:
        for f in have: shutil.copy(f"{src}/{f['name']}", f"{OUT}/topology/{n}/{f['name']}")
        files = '<div class="downloads">' + "".join(f'<a class="dl{" primary" if f["kind"]=="notes" else ""}" href="{E(f["name"])}" download><span><b>{T(*names[f["kind"]])}</b>{f"<small>{T(f["ar"], f["en"])}</small>" if f.get("ar") else ""}</span><span class="s" dir="ltr">{size(f["bytes"])}</span></a>' for f in have) + "</div>"
    else:
        note = [f for f in d["files"] if f["kind"] in ("notes", "code")]
        files = '<ul class="plain">' + "".join(f"<li><b>{T(*names[f['kind']])}</b><br>{T(f['ar'], f['en'])}</li>" for f in note) + f"</ul><p class=note>{T('تُنشر هذه الملفّات هنا، على هذه الصفحة نفسها، مع العرض الأوّل للمحاضرة.', 'These files appear here, on this same page, when the lecture premieres.')}</p>"
    panel = lambda ar, en, inner: f'<div class="panel"><h2>{T(ar, en)}</h2>{inner}</div>'
    para = "".join(f"<p>{T(a, e)}</p>" for a, e in zip(d["summary"]["ar"], d["summary"]["en"]))
    refs = "".join(f"<li>{E(r['text'])}{f' <a href="{E(r["url"])}" rel="noopener">{E(re.sub("^https?://", "", r["url"]))}</a>' if r.get("url") else ''}</li>" for r in d["references"])
    tr = d.get("transcript"); trs = ""
    if tr:
        col = lambda L: f'<div class="{L} transcript" lang="{L}" dir="{"rtl" if L=="ar" else "ltr"}">' + "".join(f'<p><span class="tm" dir="ltr">{clock(x["t"])}</span>{E(x["text"])}</p>' for x in tr[L]) + "</div>"
        trs = panel("النصّ الكامل", "Full transcript", col("ar") + col("en"))
    pre = f'<p class="note" data-until="{v["premiere"]}">{T("العرض الأوّل يوم", "Premieres on")} {date(v["premiere"])} <time datetime="{v["premiere"]}">{when(v["premiere"]):%H:%M} UTC</time></p>' if wait else ""
    pn = "".join(f'<a href="/topology/{k}/">{T(f"المحاضرة {k}", f"Lecture {k}")}</a>' for k in (n - 1, n + 1) if k in live)
    body = head(d["title"]["ar"], d["title"]["en"], f'<p class="lec-q">{T(d["question"]["ar"], d["question"]["en"])}</p>',
        crumbs(HOME, ("/topology/", T("المقرّر", "Course")), (None, T(f"المحاضرة {n} من {COURSE['lectures']}", f"Lecture {n} of {COURSE['lectures']}")))) + f"""
<section class="block"><div class="wrap narrow"><iframe id="ytplayer" class="player" data-video="{i}" src="https://www.youtube-nocookie.com/embed/{i}?rel=0" title="{E(v['title_ar'])}" allowfullscreen allow="autoplay; encrypted-media; picture-in-picture; fullscreen"></iframe>
{pre}{panel("ملفّات المحاضرة", "Lecture files", files)}
{panel("عن المحاضرة", "About this lecture", para + f'<p class="kv"><b>{T("ما تحتاج إليه:", "What you need:")}</b> {T(d["needs"]["ar"], d["needs"]["en"])}</p>')}
{panel("النتائج الأساسية", "Main results", '<ol class="results">' + "".join(f"<li>{T(r['ar'], r['en'])}</li>" for r in d["results"]) + "</ol>")}
{panel("المحطّات", "Chapters", '<ul class="chapters">' + "".join(f'<li><button type="button" data-seek="{int(c["t"])}"><span class="tm" dir="ltr">{clock(c["t"])}</span><span>{T(c["ar"], c["en"])}</span></button></li>' for c in d["chapters"]) + "</ul>")}
{panel("المراجع", "References", f'<ol class="refs" dir="ltr" lang="en">{refs}</ol>')}{trs}<div class="pn">{pn}</div></div></section>"""
    meta = {"@context": "https://schema.org", "@type": "VideoObject", "name": v["title_ar"], "alternateName": v["title_en"], "description": " ".join(d["summary"]["ar"]),
            "thumbnailUrl": [f"{URL}/topology/{n}/cover.jpg"], "uploadDate": v["premiere"], "embedUrl": f"https://www.youtube.com/embed/{i}", "inLanguage": "ar"}
    if v.get("duration_s"): meta["duration"] = f"PT{int(round(v['duration_s']))}S"
    write(f"topology/{n}/index.html", page(f"/topology/{n}/", f"{d['title']['ar']} | المادة الطوبولوجية، المحاضرة {n}", d["summary"]["ar"][0], body, "course", f"/topology/{n}/cover.jpg", ld(meta)))

def main():
    for g in ("assets", "topology", "films", "shorts", "v"): shutil.rmtree(f"{OUT}/{g}", ignore_errors=True)
    shutil.copytree(A, f"{OUT}/assets"); write(".nojekyll", "")
    L = lecture_dirs(); index, urls = [], ["/", "/topology/", "/films/", "/shorts/"]
    order = sorted(VIDEOS.items(), key=lambda kv: kv[1]["date"] or "", reverse=True)
    of = lambda kind: [(i, v) for i, v in order if SHOWS[v["show"]]["kind"] == kind]
    from PIL import Image
    for n, (folder, d) in L.items():
        os.makedirs(f"{OUT}/topology/{n}", exist_ok=True)
        cover = next(f["name"] for f in d["files"] if f["kind"] == "cover")
        im = Image.open(f"{C}/topology/{folder}/{cover}").convert("RGB"); im.thumbnail((1280, 720)); im.save(f"{OUT}/topology/{n}/cover.jpg", quality=86)
        lecture(n, folder, d, L); urls.append(f"/topology/{n}/")
        tr = d.get("transcript") or {}
        index.append({"u": f"/topology/{n}/", "ka": f"المحاضرة {n}", "ke": f"Lecture {n}", "ar": d["title"]["ar"], "en": d["title"]["en"], "sa": d["question"]["ar"], "se": d["question"]["en"],
            "b": " ".join(d["summary"]["ar"] + d["summary"]["en"] + [x[k] for x in d["results"] + d["chapters"] for k in ("ar", "en")] + [x["text"] for k in ("ar", "en") for x in tr.get(k, [])])})
    # course: every planned lecture, those without a page marked as coming
    units = ""
    for u in COURSE["units"]:
        rows = ""
        for x in u["lectures"]:
            n = x["lecture"]; has = n in L
            inner = f'<span class="n">{n}</span><span><b>{T(x["title_ar"], x["title_en"])}</b><small>{T(x["question_ar"], x["question_en"])}</small></span>'
            rows += f'<li><a href="/topology/{n}/">{inner}</a></li>' if has else f'<li><div>{inner}<em>{T("قريبًا", "Coming")}</em></div></li>'
            if not has: index.append({"u": "/topology/", "ka": f"المحاضرة {n} (قريبًا)", "ke": f"Lecture {n} (coming)", "ar": x["title_ar"], "en": x["title_en"], "sa": x["question_ar"], "se": x["question_en"], "b": u["ar"] + " " + u["en"]})
        units += f'<div class="panel unit"><h3>{T(u["ar"], u["en"])}</h3><ul class="lectures">{rows}</ul></div>'
    ct = COURSE["title"]; newest = "".join(lcard(n, L[n][1], len(L) == 1) for n in sorted(L, reverse=True)[:3])
    pl = f'<p><a href="https://www.youtube.com/playlist?list={E(SITE["course_playlist"])}" rel="noopener">{T("قائمة المحاضرات على يوتيوب", "The lectures as a YouTube playlist")}</a></p>' if SITE.get("course_playlist") else ""
    body = head(ct["ar"], ct["en"], f'<p class="lede">{T(COURSE["every_lecture"]["ar"], COURSE["every_lecture"]["en"])}</p><p class="kv">{T("محاضرة جديدة كلّ اثنين وأربعاء، بدءًا من 4 يناير 2027", "A new lecture every Monday and Wednesday, from 4 January 2027")}</p>{pl}', crumbs(HOME, (None, T("المقرّر", "Course"))))
    body += block("أحدث المحاضرات", "Latest lectures", f'<div class="cards">{newest}</div>')
    body += block("ما تحتاج إليه", "What you need", f'<div class="panel"><p>{T(COURSE["needs"]["ar"], COURSE["needs"]["en"])}</p></div>') + block("خطّة المقرّر", "The full plan", units)
    write("topology/index.html", page("/topology/", f"{ct['ar']} | {SITE['name_ar']}", COURSE["every_lecture"]["ar"] + " " + COURSE["needs"]["ar"], body, "course", f"/topology/{min(L)}/cover.jpg",
        ld({"@context": "https://schema.org", "@type": "Course", "name": ct["ar"], "alternateName": ct["en"], "description": COURSE["every_lecture"]["ar"], "inLanguage": "ar", "isAccessibleForFree": True, "provider": {"@type": "Organization", "name": SITE["name_ar"], "url": URL}})))
    for kind, ar, en, act in (("films", "الأفلام", "Films", "films"), ("shorts", "مقاطع قصيرة", "Shorts", "shorts")):
        shows = [s for s in SITE["shows"] if s["kind"] == kind]
        jump = '<p class="jump">' + "".join(f'<a href="#{s["slug"]}">{T(s["ar"], s["en"])}</a>' for s in shows) + "</p>"
        body = head(ar, en, jump, crumbs(HOME, (None, T(ar, en))))
        for s in shows:
            vs = [(i, v) for i, v in of(kind) if v["show"] == s["slug"]]
            if kind == "films": vs.sort(key=lambda kv: kv[1]["date"])
            if vs: body += f'<div id="{s["slug"]}">' + block(s["ar"], s["en"], f'<div class="cards {kind}">' + "".join(vcard(*x) for x in vs) + "</div>") + "</div>"
        write(f"{kind}/index.html", page(f"/{kind}/", f"{ar} | {SITE['name_ar']}", "، ".join(s["ar"] for s in shows), body, act))
    for i, v in order:
        s = SHOWS[v["show"]]; text = body_text(v); first = next((l for l in text.split("\n") if l.strip()), v["title"])
        same = [(j, w) for j, w in order if w["show"] == v["show"] and j != i][:4]
        pre = f'<p class="note" data-until="{v["premiere"]}">{T("يُعرض لأوّل مرّة يوم", "Premieres on")} {date(v["premiere"])}</p>' if upcoming(v) else ""
        body = f'<section class="pagehead"><div class="wrap">{crumbs(HOME, (f"/{s["kind"]}/", T("الأفلام", "Films") if s["kind"]=="films" else T("مقاطع قصيرة", "Shorts")), (f"/{s["kind"]}/#{s["slug"]}", T(s["ar"], s["en"])))}<h1>{AR(v["title"].split(" | ")[0])}</h1></div></section>'
        body += f'<section class="block"><div class="wrap narrow"><iframe id="ytplayer" class="player{" tall" if s["kind"]=="shorts" else ""}" data-video="{i}" src="https://www.youtube-nocookie.com/embed/{i}?rel=0" title="{E(v["title"])}" allowfullscreen allow="autoplay; encrypted-media; picture-in-picture; fullscreen"></iframe>{pre}' + (f'<div class="panel vtext" lang="ar" dir="rtl">{linkify(text)}</div>' if text else "") + "</div></section>"
        if same: body += block(f"المزيد من {s['ar']}", f"More from {s['en']}", f'<div class="cards {s["kind"]}">' + "".join(vcard(*x) for x in same) + "</div>")
        q = f"https://i.ytimg.com/vi/{i}/" + "maxresdefault.jpg"
        write(f"v/{i}/index.html", page(f"/v/{i}/", f"{v['title'].split(' | ')[0]} | {s['ar']}", first, body, s["kind"], q,
            ld({"@context": "https://schema.org", "@type": "VideoObject", "name": v["title"], "description": text or v["title"], "thumbnailUrl": [q], **({"uploadDate": v["date"]} if v["date"] else {}), "embedUrl": f"https://www.youtube.com/embed/{i}", "inLanguage": "ar"})))
        urls.append(f"/v/{i}/")
        index.append({"u": f"/v/{i}/", "ka": s["ar"], "ke": s["en"], "ar": v["title"].split(" | ")[0], "en": v["title"].split(" | ")[0], "sa": first if first != v["title"] else "", "se": "", "b": re.sub(r"https?://\S+", " ", v["text"])})
    films = sorted(of("films"), key=lambda kv: (not upcoming(kv[1]), kv[1]["date"] if upcoming(kv[1]) else ""))
    out_now = [x for x in of("films") if not upcoming(x[1])][:1]; pick = (out_now + [x for x in films if upcoming(x[1])])[:3]
    seen, shorts = set(), []
    for x in of("shorts"):
        if x[1]["show"] not in seen: seen.add(x[1]["show"]); shorts.append(x)
    body = f"""<section class="hero"><div class="wrap"><h1>{T(SITE['tagline_ar'], SITE['tagline_en'])}</h1><p class="lede">{T(SITE['lede_ar'], SITE['lede_en'])}</p>
<form class="search" role="search"><div class="field"><input id="search-input" type="search" autocomplete="off" data-ph-ar="ابحث عن موضوع أو محاضرة" data-ph-en="Search a topic or a lecture" placeholder="ابحث عن موضوع أو محاضرة" aria-label="Search"><button class="go" type="submit">{T("بحث", "Search")}</button></div><div id="results" aria-live="polite"></div></form></div></section>"""
    body += block(ct["ar"], ct["en"], f'<div class="cards">{newest}</div>', "/topology/") + block("الأفلام", "Films", '<div class="cards films">' + "".join(vcard(*x) for x in pick) + "</div>", "/films/")
    body += block("مقاطع قصيرة", "Shorts", '<div class="cards shorts">' + "".join(vcard(*x) for x in shorts[:4]) + "</div>", "/shorts/")
    write("index.html", page("/", f"{SITE['name_ar']} | {SITE['tagline_ar']}", SITE["lede_ar"], body, "home", extra=ld({"@context": "https://schema.org", "@type": "Organization", "name": SITE["name_ar"], "alternateName": SITE["name_en"], "url": URL, "logo": f"{URL}/assets/logo-512.png", "sameAs": [SITE["youtube"]]})))
    write("404.html", page("/404.html", f"الصفحة غير موجودة | {SITE['name_ar']}", "", head("الصفحة غير موجودة", "Page not found", f'<p><a href="/">{T("إلى الصفحة الرئيسية", "Go to the home page")}</a></p>'), index=False))
    write("search-index.json", json.dumps(index, ensure_ascii=False))
    write("robots.txt", f"User-agent: *\nAllow: /\nDisallow: /_source/\nSitemap: {URL}/sitemap.xml\n")
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{URL}{u}</loc></url>" for u in urls) + "</urlset>\n")
    print(f"{len(L)} lecture page(s), {len(VIDEOS)} videos, {len(urls)} addresses in the sitemap -> {OUT}")
if __name__ == "__main__": main()
