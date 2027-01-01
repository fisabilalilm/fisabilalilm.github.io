#!/usr/bin/env python3
"""Build fisabilalilm.com. Reads _source/content, writes the finished pages to the repository root.

    python3 _source/build.py

Arabic pages live at their plain address (/topology/1/), the English version of the same page at /en/... (/en/topology/1/).
Single videos (/v/<id>/) are Arabic only. Courses are listed in content/site.json under "courses":
  kind "lectures": one folder per lecture (page.json, files) in content/<slug>/NN/
  kind "lessons":  every lesson is a video already on the channel, listed in the course file itself
Lecture files (notes, code, captions) and the transcript appear as soon as they exist in the lecture's folder."""
import datetime as dt, hashlib, html, json, os, re, shutil
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE)
C, A = f"{HERE}/content", f"{HERE}/site_assets"
NOW = dt.datetime.now(dt.timezone.utc)
load = lambda p: json.load(open(p, encoding="utf-8"))
SITE, VIDEOS = load(f"{C}/site.json"), load(f"{C}/videos.json")
TERMS = load(f"{C}/terms.json")      # the English names people search for: titles of the videos, standard terms of the lectures
URL = "https://" + SITE["domain"]; SUB = SITE["youtube"] + "?sub_confirmation=1"
SHOWS = {s["slug"]: s for s in SITE["shows"]}
COURSES = [dict(c, data=load(f"{C}/{c['data']}")) for c in SITE["courses"]]
E = lambda s: html.escape(str(s or ""), quote=True)
T = lambda ar, en: f"\x01{E(ar)}\x02{E(en)}\x03"            # both languages; localize() keeps one
AR = lambda s: f'<bdi lang="ar" dir="rtl">{E(s)}</bdi>'
plain = lambda s: re.sub("[\u064b-\u0652]", "", s)           # titles for search engines without vowel marks
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D\u2B00-\u2BFF]+")
name = lambda v: re.sub(r"\s+", " ", EMOJI.sub("", v["title"].split(" | ")[0])).strip()      # a video's title as the site shows it
MONTHS = "يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر".split()
STYLE = re.sub(r"\s*\n\s*", "", open(f"{A}/fonts.css").read() + open(f"{A}/style.css").read())
JSV = hashlib.md5(open(f"{A}/app.js", "rb").read()).hexdigest()[:8]
PAGES, INDEX = [], []

def when(iso): return dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
def date(iso): d = when(iso); return T(f"{d.day} {MONTHS[d.month-1]} {d.year}", f"{d.day} {d:%B %Y}")
def clock(s): s = int(round(float(s))); return f"{s//3600}:{s%3600//60:02d}:{s%60:02d}" if s >= 3600 else f"{s//60}:{s%60:02d}"
def size(n): return f"{n/1e6:.1f} MB" if n >= 1e6 else f"{n/1e3:.0f} KB"
def nearest(ps, page=lambda p: p): return sorted(ps, key=lambda p: abs(when(page(p)["video"]["premiere"]) - NOW))[:3]      # around today: just premiered, or next
def upcoming(v): return bool(v.get("premiere")) and when(v["premiere"]) > NOW
def write(rel, text):
    p = f"{OUT}/{rel}"; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w", encoding="utf-8").write(text)
def localize(s, lang):
    s = re.sub("\x01(.*?)\x02(.*?)\x03", lambda m: m.group(1 if lang == "ar" else 2), s, flags=re.S)
    if lang == "en": s = re.sub(r'href="(/[^"#?]*)', lambda m: f'href="/en{m.group(1)}' if m.group(1) in BOTH else m.group(0), s)
    return s

def add(path, title, desc, body, active="", image=None, ld=None, video=None, en=True, index=True, preload=""):
    """title, desc: (ar, en). ld: function of the language giving a list of schema.org objects. video: for the video sitemap."""
    PAGES.append(dict(path=path, title=title, desc=desc, body=body, active=active, image=image or ("/assets/share-ar.jpg", "/assets/share-en.jpg", 1200, 630), ld=ld, video=video, en=en, index=index, preload=preload))

def render(p, lang):
    k = 0 if lang == "ar" else 1; pre = "/en" if lang == "en" else ""; o = "en" if lang == "ar" else "ar"
    title, desc, url = plain(p["title"][k]), plain(re.sub(r"\s+", " ", p["desc"][k])).strip(), URL + pre + p["path"]
    if len(desc) > 200: desc = desc[:197].rsplit(" ", 1)[0] + "…"
    img = p["image"][k]; img = img if img.startswith("http") else URL + img
    other = (("/en" + p["path"] if lang == "ar" else p["path"]) if p["en"] else {"films": "/en/films/", "shorts": "/en/shorts/"}.get(p["active"], "/en/"))
    many = len(COURSES) > 1
    items = [("/courses/" if many else f"/{COURSES[0]['slug']}/", "course", "المقرّرات" if many else "المقرّر", "Courses" if many else "Course"), ("/films/", "films", "الأفلام", "Films"), ("/shorts/", "shorts", "مقاطع قصيرة", "Shorts")]
    nav = "".join(f'<a href="{h}"{" class=active aria-current=page" if a == p["active"] else ""}>{T(x, y)}</a>' for h, a, x, y in items)
    brand = f'<a class="brand" href="/"><img src="/assets/logo-96.webp" alt="" width="40" height="40">{T(SITE["name_ar"], SITE["name_en"])}</a>'
    alt = "".join(f'<link rel="alternate" hreflang="{h}" href="{URL}{u}{p["path"]}">' for h, u in (("ar", ""), ("en", "/en"), ("x-default", ""))) if p["en"] else ""
    robots = '<meta name="robots" content="max-image-preview:large">' if p["index"] else '<meta name="robots" content="noindex">'
    ld = "".join('<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", **x}, ensure_ascii=False).replace("</", "<\\/") + "</script>" for x in (p["ld"](lang) if p["ld"] else []))
    fonts = ("tajawal-arabic-400", "tajawal-arabic-800") if lang == "ar" else ("inter-latin-400_800",)
    doc = f"""<!doctype html>
<html lang="{lang}" dir="{'rtl' if lang == 'ar' else 'ltr'}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}">{robots}
{f'<link rel="canonical" href="{url}">{alt}' if p["index"] else ''}
<meta property="og:title" content="{E(p['title'][k].split(' | ')[0])}"><meta property="og:description" content="{E(desc)}"><meta property="og:type" content="{'video.other' if p['video'] else 'website'}"><meta property="og:url" content="{url}">
<meta property="og:site_name" content="{E(SITE['name_' + lang])}"><meta property="og:locale" content="{'ar_AR' if lang == 'ar' else 'en_US'}"><meta property="og:image" content="{E(img)}"><meta property="og:image:width" content="{p['image'][2]}"><meta property="og:image:height" content="{p['image'][3]}"><meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0c1734"><link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" href="/assets/logo.png" type="image/png" sizes="192x192"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
{"".join(f'<link rel="preload" href="/assets/fonts/{f}.woff2" as="font" type="font/woff2" crossorigin>' for f in fonts)}{p['preload']}
<style>{STYLE}</style><script defer src="/assets/app.js?{JSV}"></script>{ld}</head>
<body><a class="skip" href="#main">{T("إلى المحتوى", "Skip to content")}</a><header class="site-head"><div class="wrap bar">{brand}<a class="langtoggle" href="{other}" hreflang="{o}" lang="{o}">{'English' if o == 'en' else 'العربية'}</a><nav class="nav" aria-label="{T('الأقسام', 'Sections')}">{nav}</nav></div></header>
<main id="main">{p['body']}</main>
<footer class="site-foot"><div class="wrap foot">{brand}<p>{T(SITE["lede_ar"], SITE["lede_en"])}</p><p><a href="{SUB}" rel="noopener">{T("اشترك في قناتنا على يوتيوب", "Subscribe to our YouTube channel")}</a></p><p><a href="/scholarship/">{T("منحة للطلّاب (لم تُفتح بعد)", "Student scholarship (not open yet)")}</a></p></div></footer></body></html>"""
    # the language button already points to its exact address: hide it from the link rewriting
    doc = doc.replace(f'class="langtoggle" href="{other}"', 'class="langtoggle" href="\x04"')
    return localize(doc, lang).replace("\x04", other)

# ---------- small pieces ----------
def linkify(s): return re.sub(r"https?://[^\s<]+", lambda m: f'<a href="{m.group(0)}" rel="noopener" dir="ltr">{m.group(0)}</a>', E(s))
def body_text(v):
    lines = [l for l in v["text"].split("\n") if not re.fullmatch(r"\s*(#\S+\s*)*", l) or not l.strip()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
def soon(iso): return f'<div class="soon" data-until="{E(iso)}">{T("العرض الأوّل", "Premieres")} {date(iso)}</div>'
def lazy(first): return 'fetchpriority="high"' if first else 'loading="lazy"'
def en_of(i): return TERMS["videos"].get(i, {}).get("en", "")
def terms_of(i): return TERMS["videos"].get(i, {}).get("terms", [])
def vt(i, v): return f"\x01{AR(name(v))}\x02{E(en_of(i)) or AR(name(v))}\x03"
def enline(*parts):      # the English names, shown on the page in both languages
    parts = [E(x) for x in parts if x]
    return f'<p class="terms" lang="en" dir="ltr">{" · ".join(parts)}</p>' if parts else ""
def vcard(i, v, first=False):
    s = SHOWS[v["show"]]; w, h = (640, 360) if s["kind"] == "films" else (360, 640)
    n = f'<span class="badge len" dir="ltr">{clock(v["seconds"])}</span>' if v.get("seconds") else ""
    return f"""<a class="card" href="/v/{i}/"><div class="thumb"><img {lazy(first)} src="/t/{i}.webp" width="{w}" height="{h}" alt="">{n}</div>
<div class="body"><div class="no">{T(s['ar'], s['en'])}</div><div class="ct">{vt(i, v)}</div>{soon(v['premiere']) if upcoming(v) else ''}</div></a>"""
def head(ar, en, sub="", crumbs="", h1=""): return f'<section class="pagehead"><div class="wrap">{crumbs}<h1>{h1 or T(ar, en)}</h1>{sub}</div></section>'
def block(ar, en, inner, more="", id=""):
    m = f'<a class="more" href="{more}">{T("عرض الكلّ", "See all")}</a>' if more else ""
    return f'<section class="block"{f" id={id}" if id else ""}><div class="wrap"><div class="section-head"><h2>{T(ar, en)}</h2>{m}</div>{inner}</div></section>'
def crumbs(*items): return f'<nav class="crumbs" aria-label="{T("المسار", "Path")}">' + " / ".join(f'<a href="{h}">{T(a, e)}</a>' if h else T(a, e) for h, a, e in items) + "</nav>"
def crumb_ld(lang, items):
    pre = "/en" if lang == "en" else ""
    return {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": n + 1, "name": a if lang == "ar" else e, **({"item": URL + (pre if h in BOTH else "") + h} if h else {})} for n, (h, a, e) in enumerate(items)]}
HOME = ("/", "الرئيسية", "Home")
panel = lambda ar, en, inner: f'<div class="panel"><h2>{T(ar, en)}</h2>{inner}</div>'
def player(i, title, tall=False):
    return f'<iframe id="ytplayer" class="player{" tall" if tall else ""}" data-video="{i}" src="https://www.youtube-nocookie.com/embed/{i}?rel=0" title="{E(title)}" allowfullscreen allow="autoplay; encrypted-media; picture-in-picture; fullscreen"></iframe>'
def curtain(i, title, cover, iso):
    """In place of the player while the video is still private: the cover. app.js puts the player there once the time has come."""
    return f'<img id="ytplayer" class="player" data-video="{i}" data-from="{E(iso)}" data-title="{E(title)}" src="{cover}" width="1280" height="720" alt="">'
def subscribe(): return f'<a class="btn" href="{SUB}" rel="noopener">{T("اشترك في القناة", "Subscribe")}</a>'
def actions(title): return f'<p class="actions">{subscribe()}<button class="btn ghost" type="button" data-share="{E(title)}">{T("شارك الصفحة", "Share this page")}</button></p>'
def video_ld(i, name, text, thumb, day, seconds=None, clips=None, url=""):
    d = {"@type": "VideoObject", "name": name, "description": text, "thumbnailUrl": [thumb], **({"uploadDate": day} if day else {}), "embedUrl": f"https://www.youtube.com/embed/{i}", "inLanguage": "ar", "publisher": {"@type": "Organization", "name": SITE["name_ar"], "url": URL + "/"}}
    if seconds: d["duration"] = f"PT{int(round(seconds))}S"
    if clips and seconds:
        ends = [c["t"] for c in clips[1:]] + [seconds]
        d["hasPart"] = [{"@type": "Clip", "name": c["ar"], "startOffset": int(c["t"]), "endOffset": int(e), "url": f"{url}?t={int(c['t'])}"} for c, e in zip(clips, ends)]
    return d

# ---------- courses ----------
def solved(d): return d.get("kind") == "problems"      # a video of solved problems on a few lectures; everything else is a lecture
def place(c, d):
    """Number, folder in the content, address and name of a lecture or of a problem session."""
    n = int(d["session" if solved(d) else "lecture"])
    return (n, f"P{n:02d}", f"/{c['slug']}/problems/{n}/", (f"جلسة المسائل {n}", f"Problem session {n}")) if solved(d) else (n, f"{n:02d}", f"/{c['slug']}/{n}/", (f"المحاضرة {n}", f"Lecture {n}"))
def lcard(c, d, wide=False, first=False):
    v = d["video"]; u, no = place(c, d)[2:]; dur = f'<span class="badge len" dir="ltr">{clock(v["duration_s"])}</span>' if v.get("duration_s") else ""
    return f"""<a class="card{' wide' if wide else ''}" href="{u}"><div class="thumb"><img {lazy(first)} src="{u}cover-640.webp" srcset="{u}cover-640.webp 640w, {u}cover.jpg 1280w" sizes="{'(max-width:700px) 95vw, 600px' if wide else '(max-width:700px) 95vw, 350px'}" width="640" height="360" alt="">{dur}</div>
<div class="body"><div class="no">{T(*no)}</div><div class="ct">{T(d['title']['ar'], d['title']['en'])}</div><div class="cq">{T(d['question']['ar'], d['question']['en'])}</div>{soon(v['premiere']) if upcoming(v) else ''}</div></a>"""

def lterms(c, n): return TERMS.get(c["slug"], {}).get(str(n), [])      # n: 3 = Lecture 3, "P1" = problem session 1
def fit(title, rest):
    """Title for search engines: a long one keeps only the part before its colon. The page itself shows all of it."""
    return (title if len(title + rest) <= 100 else title.split(":")[0]) + rest
def reftext(r):
    """The text of a reference without the address at its end, when that same address follows as a link."""
    u = re.sub("^https?://(doi.org/)?", "", r.get("url") or ""); t = r["text"].rstrip(" .")
    return re.sub(r"[\s,]*(doi:)?$", "", t[:-len(u)]) if u and t.endswith(u) else r["text"]
def lecture(c, d, live, sessions):
    n, folder, path, no = place(c, d); ses = solved(d); key = f"P{n}" if ses else n
    v = d["video"]; i = v["youtube_id"]; wait = upcoming(v); src = f"{C}/{c['slug']}/{folder}"; ct = c["data"]["title"]
    have = [f for f in d["files"] if f["kind"] != "cover" and os.path.exists(f"{src}/{f['name']}")]
    names = {"notes": ("ملاحظات المحاضرة (PDF)", "Lecture notes (PDF)"), "code": ("برامج الحساب (ZIP)", "Code that checks the answers (ZIP)") if ses else ("برامج المحاكاة (ZIP)", "Simulation code (ZIP)"),
             "captions_ar": ("الترجمة العربية (SRT)", "Arabic captions (SRT)"), "captions_en": ("الترجمة الإنجليزية (SRT)", "English captions (SRT)")}
    if have:
        for f in have: shutil.copy(f"{src}/{f['name']}", OUT + path + f["name"])
        files = '<div class="downloads">' + "".join(f'<a class="dl{" primary" if f["kind"]=="notes" else ""}" href="{path}{E(f["name"])}" download><span><b>{T(*names[f["kind"]])}</b>{f"<small>{T(f["ar"], f["en"])}</small>" if f.get("ar") else ""}</span><span class="s" dir="ltr">{size(f["bytes"])}</span></a>' for f in have) + "</div>"
    else:
        note = [f for f in d["files"] if f["kind"] in ("notes", "code")]
        files = '<ul class="plain">' + "".join(f"<li><b>{T(*names[f['kind']])}</b><br>{T(f['ar'], f['en'])}</li>" for f in note) + f"</ul><p class=note>{T('تُنشر هذه الملفّات هنا، على هذه الصفحة نفسها، مع العرض الأوّل' + (' للجلسة.' if ses else ' للمحاضرة.'), f"These files appear here, on this same page, when the {'session' if ses else 'lecture'} premieres.")}</p>"
    para = "".join(f"<p>{T(a, e)}</p>" for a, e in zip(d["summary"]["ar"], d["summary"]["en"]))
    refs = "".join(f"<li>{E(reftext(r))}{f' <a href="{E(r["url"])}" rel="noopener">{E(re.sub("^https?://", "", r["url"]))}</a>' if r.get("url") else ''}</li>" for r in d["references"])
    tr = d.get("transcript"); trs = ""
    if tr:      # the full text in the page's own language
        row = lambda x: f'<span class="tm" dir="ltr">{clock(x["t"])}</span>'
        trs = panel("النصّ الكامل", "Full transcript", '<div class="transcript" tabindex="0">' + "\x05" + "".join(f'<p>{row(x)}{E(x["text"])}</p>' for x in tr["ar"]) + "\x06" + "".join(f'<p>{row(x)}{E(x["text"])}</p>' for x in tr["en"]) + "\x07</div>")
    pre = f'<p class="note" data-until="{v["premiere"]}">{T("العرض الأوّل يوم", "Premieres on")} {date(v["premiere"])} <time datetime="{v["premiere"]}">{when(v["premiere"]):%H:%M} UTC</time></p>' if wait else ""
    near = [live.get(k) for k in d["lectures"]] + [sessions.get(n - 1), sessions.get(n + 1)] if ses else [live.get(n - 1), live.get(n + 1)] + [x for x in sessions.values() if n in x["lectures"]]
    pn = "".join(f'<a href="{place(c, x)[2]}">{T(*place(c, x)[3])}</a>' for x in near if x)
    way = [HOME, (f"/{c['slug']}/", c["short_ar"], c["short_en"]), (None, *no) if ses else (None, f"المحاضرة {n} من {c['data']['lectures']}", f"Lecture {n} of {c['data']['lectures']}")]
    body = head(d["title"]["ar"], d["title"]["en"], f'<p class="lec-q">{T(d["question"]["ar"], d["question"]["en"])}</p>' + enline(*lterms(c, key)), crumbs(*way)) + f"""
<section class="block"><div class="wrap narrow">{curtain(i, v['title_ar'], path + 'cover.jpg', v['premiere']) if wait and v.get('private') else player(i, v['title_ar'])}
{pre}{actions(d['title']['ar'])}{panel("ملفّات الجلسة" if ses else "ملفّات المحاضرة", "Files of this session" if ses else "Lecture files", files)}
{panel("عن الجلسة" if ses else "عن المحاضرة", "About this session" if ses else "About this lecture", para + f'<p class="kv"><b>{T("ما تحتاج إليه:", "What you need:")}</b> {T(d["needs"]["ar"], d["needs"]["en"])}</p>')}
{panel("النتائج الأساسية", "Main results", '<ol class="results">' + "".join(f"<li>{T(r['ar'], r['en'])}</li>" for r in d["results"]) + "</ol>")}
{panel("المحطّات", "Chapters", '<ul class="chapters">' + "".join(f'<li><button type="button" data-seek="{int(x["t"])}"><span class="tm" dir="ltr">{clock(x["t"])}</span><span>{T(x["ar"], x["en"])}</span></button></li>' for x in d["chapters"]) + "</ul>")}
{panel("المراجع", "References", f'<ol class="refs" dir="ltr" lang="en">{refs}</ol>')}{trs}<div class="pn">{pn}</div></div></section>"""
    thumb = f"{URL}{path}cover.jpg"; vid = None if wait else video_ld(i, v["title_ar"], " ".join(d["summary"]["ar"]), thumb, v["premiere"], v.get("duration_s"), d["chapters"], URL + path)
    def ld(lang):
        res = {"@type": "LearningResource", "name": d["title"][lang], "description": d["summary"][lang][0], "inLanguage": "ar", "learningResourceType": "Solved problems" if ses else "Lecture", "keywords": ", ".join(lterms(c, key)), "isAccessibleForFree": True, "url": f"{URL}{'/en' if lang == 'en' else ''}{path}", "image": thumb, "isPartOf": {"@type": "Course", "name": ct[lang], "url": f"{URL}/{c['slug']}/"}}
        return [res, crumb_ld(lang, way)] + ([vid] if vid else [])
    add(path, (fit(d['title']['ar'], f" ({(lterms(c, key) or [no[1] if ses else d['title']['en']])[0]}) | {c['short_ar']}" + ("" if ses else f"، {no[0]}")), fit(d['title']['en'], f" | {c['short_en']}" + ("" if ses else f", {no[1]}"))),
        (", ".join(lterms(c, key)[:2]) + ". " + d["summary"]["ar"][0] + " " + d["summary"]["ar"][-1], d["summary"]["en"][0] + " " + d["summary"]["en"][-1]), body, "course", (path + "cover.jpg", path + "cover.jpg", 1280, 720), ld, vid)
    INDEX.append({"u": path, "x": 1, "ka": f"{c['short_ar']}، {no[0]}", "ke": f"{c['short_en']}, {no[1]}", "ar": d["title"]["ar"], "en": d["title"]["en"], "sa": d["question"]["ar"], "se": d["question"]["en"],
        "b": " ".join(lterms(c, key) + d["summary"]["ar"] + d["summary"]["en"] + [x[k] for x in d["results"] + d["chapters"] for k in ("ar", "en")] + [x["text"] for k in ("ar", "en") for x in (tr or {}).get(k, [])])})

term = lambda x: f'<small lang="en"><bdi>\x01{E(x["title_en"])}\x02\x03</bdi></small>'      # Arabic page only
def guided(c):      # "guided" in site.json: the course's guided version (questions, exams, certificate) on the course site; the videos stay free
    g = c.get("guided")
    if not g: return ""
    what = T("كلّ الفيديوهات مجّانيّة، وستبقى كذلك. المقرّر الموجّه يسير معك من أوّل درس إلى آخره: أسئلة بعد كلّ جزء من الفيديو تشرح لك خطأك، وإجابات مكتوبة وشفهيّة تقارنها بإجابات نموذجيّة، واختبار لكلّ درس، وامتحان لكلّ وحدة، وامتحان نهائيّ، ثمّ شهادة إتمام تحمل رابطًا للتحقّق منها.", "All videos are free and stay free. The guided course takes you from the first lesson to the last: questions after each part of a video, with an explanation of every mistake, written and spoken answers to compare with model answers, a test for each lesson, an exam for each unit and a final exam. At the end you get a certificate of completion with a link to verify it. The course is in Arabic.")
    soon = ("", "") if g.get("paying", True) else (" يُفتح الدفع قريبًا، ويمكنك الآن أن تحجز مقعدك بلا دفع.", " Payment opens soon; you can reserve a seat now, without paying.")
    pay = T(f'''الاشتراك {g["price"]} {"دولارات" if g["price"] <= 10 else "دولارًا"} مرّة واحدة. إن لم يعجبك المقرّر خلال 14 يومًا، استرددت المبلغ كاملًا. الشهادة من «{SITE["name_ar"]}»، وليست معتمدة من جهة رسميّة.{soon[0]}''', f'''One payment of ${g["price"]}, with a full refund within 14 days if you do not like it. The certificate comes from {SITE["name_en"]} and is not an accredited qualification.{soon[1]}''')
    return block("المقرّر الموجّه مع شهادة", "Guided course with a certificate", f'<div class="panel"><p>{what}</p><p>{pay}</p><div class="actions"><a class="btn" href="{E(g["url"])}#1">{T("جرّب الدرس الأوّل مجّانًا", "Try Lesson 1 for free")}</a><a class="btn ghost" href="{E(g["url"])}">{T("خريطة المقرّر", "See the whole course")}</a></div></div>', id="guided")
def practice(c, n):
    g = c.get("guided")
    return f'<p class="note"><a href="{E(g["url"])}#{n}">{T(f"تدرّب على هذا الدرس: أسئلته وشروحها واختباره في المقرّر الموجّه{" (الدرس الأوّل مجّانيّ)" if n == 1 else ""}", f"Practise this lesson: questions, explanations and a test in the guided course{" (Lesson 1 is free)" if n == 1 else ""}")}</a></p>' if g else ""
NOTES = load(f"{C}/quantum_notes.json")      # for each lesson: what you can do after it, and its chapters by second
def lesson(c, u, x, total):
    n, i, path = x["lecture"], x["id"], f"/{c['slug']}/{x['lecture']}/"; ct = c["data"]["title"]
    way = [HOME, (f"/{c['slug']}/", c["short_ar"], c["short_en"]), (None, f"الدرس {n} من {total}", f"Lesson {n} of {total}")]
    pn = "".join(f'<a href="/{c["slug"]}/{k}/">{T(a, e)}</a>' for k, a, e in ((n - 1, "الدرس السابق", "Previous lesson"), (n + 1, "الدرس التالي", "Next lesson")) if 1 <= k <= total)
    rest = "".join(f'<li>{"<div aria-current=true>" if y is x else f'<a href="/{c["slug"]}/{y["lecture"]}/">'}<span class="n">{y["lecture"]}</span><span><b>{T(y["title_ar"], y["title_en"])}</b>{term(y)}</span><em dir="ltr">{clock(y["seconds"])}</em>{"</div>" if y is x else "</a>"}</li>' for y in u["lectures"])
    k = NOTES.get(str(n)) if c["slug"] == "quantum" else None
    about = k and f'''<div class="panel"><h2>{T("ماذا ستتعلّم؟", "What will you learn?")}</h2><p>{T(k["ar"], k["en"])}</p></div>{panel("المحطّات", "Chapters", '<ul class="chapters">' + "".join(f'<li><button type="button" data-seek="{y["t"]}"><span class="tm" dir="ltr">{clock(y["t"])}</span><span>{T(y["ar"], y["en"])}</span></button></li>' for y in k["chapters"]) + "</ul>")}''' or ""
    body = head(x["title_ar"], x["title_en"], f'<p class="lec-q">{T(f"{x["title_en"]}، {u["ar"]}", u["en"])}</p>', crumbs(*way)) + f'<section class="block"><div class="wrap narrow">{player(i, x["title_ar"])}{actions(x["title_ar"])}{practice(c, n)}{about}<div class="pn">{pn}</div><div class="panel unit"><h2>{T(u["ar"], u["en"])}</h2><ul class="lectures">{rest}</ul></div></div></section>'
    desc = (f"{x['title_ar']} ({x['title_en']}). الدرس {n} من {total} في مقرّر {ct['ar']}، شرح مجّانيّ كامل بالعربية. {u['ar']}.", f"{x['title_en']}. Lesson {n} of {total} of {ct['en']}, taught in Arabic, free. {u['en']}.")
    if k: desc = (f"{k['ar']} الدرس {n} من {total}، شرح مجّانيّ بالعربية.", f"{k['en']} Lesson {n} of {total}, in Arabic, free.")
    vid = video_ld(i, f"{x['title_ar']} | {ct['ar']}", desc[0], f"https://i.ytimg.com/vi/{i}/hqdefault.jpg", x.get("date"), x["seconds"], k and k["chapters"], URL + path)
    add(path, (f"{x['title_ar']} ({x['title_en']}) | {c['short_ar']}" + (f"، الدرس {n}" if len(x["title_ar"] + x["title_en"]) < 75 else ""), f"{x['title_en']} | {c['short_en']} in Arabic, Lesson {n}"), desc, body, "course", (f"/assets/share-{c['slug']}-ar.jpg", f"/assets/share-{c['slug']}-en.jpg", 1200, 630), lambda lang: ([vid] if x.get("date") else []) + [crumb_ld(lang, way)], vid)
    INDEX.append({"u": path, "x": 1, "ka": f"{c['short_ar']}، الدرس {n}", "ke": f"{c['short_en']}, Lesson {n}", "ar": x["title_ar"], "en": x["title_en"], "sa": u["ar"], "se": u["en"], "b": ct["ar"] + " " + ct["en"]})

NEWEST = lambda ps: ("أحدث المحاضرات والمسائل", "Latest lectures and problems") if any(map(solved, ps)) else ("أحدث المحاضرات", "Latest lectures")
def course(c):
    d, slug = c["data"], c["slug"]; ct = d["title"]; total = d["lectures"]; units = ""; L, S = {}, {}      # L: lectures, S: problem sessions
    if c["kind"] == "lectures":
        for f in sorted(os.listdir(f"{C}/{slug}")) if os.path.isdir(f"{C}/{slug}") else []:      # no folder: no lecture has its page yet
            if os.path.exists(f"{C}/{slug}/{f}/page.json"): p = load(f"{C}/{slug}/{f}/page.json"); (S if solved(p) else L)[place(c, p)[0]] = p
        for p in [*L.values(), *S.values()]:
            _, folder, path, _ = place(c, p); BOTH.add(path); os.makedirs(OUT + path, exist_ok=True); cover = next(f["name"] for f in p["files"] if f["kind"] == "cover")
            im = Image.open(f"{C}/{slug}/{folder}/{cover}").convert("RGB"); im.thumbnail((1280, 720)); im.save(f"{OUT}{path}cover.jpg", quality=84, optimize=True, progressive=True)
            im.resize((640, 360), Image.LANCZOS).save(f"{OUT}{path}cover-640.webp", quality=80, method=6); lecture(c, p, L, S)
    for u in d["units"]:
        rows = ""
        for x in u["lectures"]:
            n = x["lecture"]
            if c["kind"] == "lessons": lesson(c, u, x, total); rows += f'<li><a href="/{slug}/{n}/"><span class="n">{n}</span><span><b>{T(x["title_ar"], x["title_en"])}</b>{term(x)}</span><em dir="ltr">{clock(x["seconds"])}</em></a></li>'; continue
            inner = f'<span class="n">{n}</span><span><b>{T(x["title_ar"], x["title_en"])}</b><small>{T(x["question_ar"], x["question_en"])}</small>{enline(*lterms(c, n))}</span>'
            rows += f'<li><a href="/{slug}/{n}/">{inner}</a></li>' if n in L else f'<li><div>{inner}<em>{T("قريبًا", "Coming")}</em></div></li>'
            for k, p in S.items():      # a session stands under the last lecture it belongs to
                if max(p["lectures"]) == n: rows += f'<li class="ses"><a href="{place(c, p)[2]}"><span class="n">{T("م", "P")}{k}</span><span><b>{T(p["title"]["ar"], p["title"]["en"])}</b><small>{T(p["question"]["ar"], p["question"]["en"])}</small></span></a></li>'
            if n not in L: INDEX.append({"u": f"/{slug}/", "x": 1, "ka": f"{c['short_ar']}، المحاضرة {n} (قريبًا)", "ke": f"{c['short_en']}, Lecture {n} (coming)", "ar": x["title_ar"], "en": x["title_en"], "sa": x["question_ar"], "se": x["question_en"], "b": " ".join([u["ar"], u["en"]] + lterms(c, n))})
        units += f'<div class="panel unit"><h3>{T(u["ar"], u["en"])}</h3><ul class="lectures">{rows}</ul></div>'
    c["latest"] = nearest([*L.values(), *S.values()])
    pl = c.get("playlist"); start = f"/{slug}/1/"
    act = f'<p class="actions">' + (f'<a class="btn" href="{start}">{T("ابدأ من المحاضرة الأولى" if c["kind"] == "lectures" else "ابدأ من الدرس الأوّل", "Start with Lecture 1" if c["kind"] == "lectures" else "Start with Lesson 1")}</a>' if c["kind"] == "lessons" or 1 in L else subscribe()) + (f'<a class="btn ghost" href="https://www.youtube.com/playlist?list={E(pl)}" rel="noopener">{T("قائمة التشغيل على يوتيوب", "YouTube playlist")}</a>' if pl else "") + f'<button class="btn ghost" type="button" data-share="{E(ct["ar"])}">{T("شارك المقرّر", "Share this course")}</button></p>'
    way = [HOME] + ([("/courses/", "المقرّرات", "Courses")] if len(COURSES) > 1 else []) + [(None, c["short_ar"], c["short_en"])]
    body = head(ct["ar"], ct["en"], f'<p class="lede">{T(d["every_lecture"]["ar"], d["every_lecture"]["en"])}</p><p class="kv">{T(c["rhythm_ar"], c["rhythm_en"])}</p>{act}', crumbs(*way))
    if L: body += block(*NEWEST(c["latest"]), '<div class="cards">' + "".join(lcard(c, p, len(c["latest"]) == 1, k == 0) for k, p in enumerate(c["latest"])) + "</div>")
    if d.get("needs"): body += block("ما تحتاج إليه", "What you need", f'<div class="panel"><p>{T(d["needs"]["ar"], d["needs"]["en"])}</p></div>')
    body += guided(c) + block("خطّة المقرّر", "The full plan", units)
    def ld(lang):
        return [{"@type": "Course", "name": ct[lang], "description": d["every_lecture"][lang], "url": f"{URL}{'/en' if lang == 'en' else ''}/{slug}/", "inLanguage": "ar", "isAccessibleForFree": True, "image": f"{URL}/assets/share-{slug}-{lang}.jpg", "provider": {"@type": "Organization", "name": SITE["name_" + lang], "url": URL + "/"},
                 "offers": {"@type": "Offer", "price": 0, "priceCurrency": "USD", "category": "Free"}, "hasCourseInstance": {"@type": "CourseInstance", "courseMode": "Online", "inLanguage": "ar", "courseWorkload": c["workload"]}, "syllabusSections": [{"@type": "Syllabus", "name": u[lang]} for u in d["units"]]}, crumb_ld(lang, way)]
    add(f"/{slug}/", (f"{ct['ar']} | {c['seo_ar']}", f"{ct['en']} | {c['seo_en']}"), (c["desc_ar"], c["desc_en"]), body, "course", (f"/assets/share-{slug}-ar.jpg", f"/assets/share-{slug}-en.jpg", 1200, 630), ld)
    INDEX.append({"u": f"/{slug}/", "x": 1, "ka": "مقرّر", "ke": "Course", "ar": ct["ar"], "en": ct["en"], "sa": c["rhythm_ar"], "se": c["rhythm_en"], "b": c["desc_ar"] + " " + c["desc_en"]})
def ccard(c, wide, first=False):
    d = c["data"]
    return f"""<a class="card course{' wide' if wide else ''}" href="/{c['slug']}/"><div class="thumb"><img {lazy(first)} src="/assets/art-{c['slug']}.webp" width="960" height="540" alt=""></div>
<div class="body"><div class="no">{T(c['count_ar'] + ("، وشهادة اختياريّة" if c.get("guided") else ""), c['count_en'] + (", optional certificate" if c.get("guided") else ""))}</div><div class="ct">{T(d['title']['ar'], d['title']['en'])}</div><div class="cq">{T(d['every_lecture']['ar'], d['every_lecture']['en'])}</div><div class="go2">{T('إلى المقرّر', 'Go to the course')}</div></div></a>"""

# The questions people type into a search engine or an AI tool, answered in full sentences: site.json, "questions"
def questions():
    return block("أسئلة شائعة", "Common questions", "".join(panel(q["q_ar"], q["q_en"], f'<p>{T(q["ar"], q["en"])}</p>') for q in SITE["questions"]))

# The scholarship: a plan for the future (moaz, Jan 1 2027). Apart from the courses; no amount, date, conditions or form until he decides them
def grant_status(): g = SITE["scholarship"]; return f'<span class="status">{T(g["status_ar"], g["status_en"])}</span>'
def grant_box(): g = SITE["scholarship"]; return f'<section class="block" id="scholarship"><div class="wrap"><div class="grant"><div><h2>{T(g["ar"], g["en"])}</h2>{grant_status()}<p>{T(g["line_ar"], g["line_en"])}</p></div><a class="btn ghost" href="/scholarship/">{T("عن المنحة", "About the scholarship")}</a></div></div></section>'
def grant_page():
    g = SITE["scholarship"]; way = [HOME, (None, "المنحة", "Scholarship")]
    body = head(g["ar"], g["en"], f'<p class="lede">{T(g["line_ar"], g["line_en"])}</p>{grant_status()}', crumbs(*way)) + '<section class="block"><div class="wrap narrow">' + panel("أين وصلنا؟", "Where things stand", f'<p>{T(g["now_ar"], g["now_en"])}</p>') + panel("كيف تعرف أنّها فُتحت؟", "How you will know it is open", f'<p>{T(g["news_ar"], g["news_en"])}</p><p class="actions"><a class="btn" href="{SUB}" rel="noopener">{T("تابع القناة", "Follow the channel")}</a></p>') + "</div></section>"
    add("/scholarship/", (f"{g['ar']}، {g['status_ar']}", f"{g['en']} ({g['status_en'].lower()})"), (f"{g['line_ar']} {g['status_ar']}.", f"{g['line_en']} {g['status_en']}."), body, ld=lambda lang: [crumb_ld(lang, way)])
    INDEX.append({"u": "/scholarship/", "x": 1, "ka": "المنحة", "ke": "Scholarship", "ar": g["ar"], "en": g["en"], "sa": g["status_ar"], "se": g["status_en"], "b": f"{g['line_ar']} {g['line_en']} منحة منح"})

# ---------- the site ----------
def main():
    global BOTH
    for g in ["assets", "films", "shorts", "v", "en", "courses", "scholarship"] + [c["slug"] for c in COURSES]: shutil.rmtree(f"{OUT}/{g}", ignore_errors=True)
    shutil.copytree(A, f"{OUT}/assets", ignore=shutil.ignore_patterns("*.css")); os.replace(f"{OUT}/assets/favicon.ico", f"{OUT}/favicon.ico"); write(".nojekyll", "")
    order = sorted(VIDEOS.items(), key=lambda kv: kv[1]["date"] or "", reverse=True)
    of = lambda kind: [(i, v) for i, v in order if SHOWS[v["show"]]["kind"] == kind]
    BOTH = {"/", "/films/", "/shorts/", "/courses/", "/scholarship/"} | {f"/{c['slug']}/" for c in COURSES} | {f"/{c['slug']}/{x['lecture']}/" for c in COURSES for u in c["data"]["units"] for x in u["lectures"]}
    for c in COURSES: course(c)
    grant_page()
    many = len(COURSES) > 1; cards = '<div class="cards courses">' + "".join(ccard(c, not many, k == 0) for k, c in enumerate(COURSES)) + "</div>"
    if many: add("/courses/", (f"مقرّرات جامعية مجّانية بالعربية | {SITE['name_ar']}", f"Free university courses in Arabic | {SITE['name_en']}"), ("مقرّرات جامعية كاملة مجّانية بالعربية: " + "، ".join(c["data"]["title"]["ar"] for c in COURSES) + ".", "Complete free university courses taught in Arabic: " + "; ".join(c["data"]["title"]["en"] for c in COURSES) + "."), head("المقرّرات", "Courses", "", crumbs(HOME, (None, "المقرّرات", "Courses"))) + f'<section class="block"><div class="wrap">{cards}</div></section>' + questions(), "course")
    for kind, ar, en, dar, den in (("films", "الأفلام", "Films", "أفلام علمية كرتونية بالعربية الفصحى: ", "Animated science films in standard Arabic: "), ("shorts", "مقاطع قصيرة", "Shorts", "مقاطع علمية قصيرة بالعربية: ", "Short science videos in Arabic: ")):
        shows = [s for s in SITE["shows"] if s["kind"] == kind]
        body = head(ar, en, '<p class="jump">' + "".join(f'<a href="#{s["slug"]}">{T(s["ar"], s["en"])}</a>' for s in shows) + "</p>", crumbs(HOME, (None, ar, en))); k = 0
        for s in shows:
            vs = [(i, v) for i, v in of(kind) if v["show"] == s["slug"]]
            if kind == "films": vs.sort(key=lambda kv: kv[1]["date"])
            if vs: body += block(s["ar"], s["en"], f'<div class="cards {kind}">' + "".join(vcard(i, v, k == 0 and j == 0) for j, (i, v) in enumerate(vs)) + "</div>", id=s["slug"]); k += 1
        add(f"/{kind}/", (f"{'أفلام علمية بالعربية' if kind == 'films' else 'مقاطع علمية قصيرة بالعربية'} | {SITE['name_ar']}", f"{'Science films in Arabic' if kind == 'films' else 'Short science videos in Arabic'} | {SITE['name_en']}"), (dar + "، ".join(s["ar"] for s in shows) + ".", den + ", ".join(s["en"] for s in shows) + "."), body, kind)
    for i, v in order:
        s = SHOWS[v["show"]]; text = body_text(v); first = next((l for l in text.split("\n") if l.strip()), v["title"]); title = name(v)
        same = [(j, w) for j, w in order if w["show"] == v["show"] and j != i][:4]
        way = [HOME, (f"/{s['kind']}/", "الأفلام" if s["kind"] == "films" else "مقاطع قصيرة", "Films" if s["kind"] == "films" else "Shorts"), (None, s["ar"], s["en"])]
        pre = f'<p class="note" data-until="{v["premiere"]}">{T("يُعرض لأوّل مرّة يوم", "Premieres on")} {date(v["premiere"])}</p>' if upcoming(v) else ""
        body = head("", "", enline(en_of(i), *terms_of(i)), crumbs(*way), AR(title)) + f'<section class="block"><div class="wrap narrow">{player(i, v["title"], s["kind"] == "shorts")}{pre}{actions(title)}' + (f'<div class="panel vtext" lang="ar" dir="rtl">{linkify(text)}</div>' if text else "") + "</div></section>"
        if same: body += block(f"المزيد من {s['ar']}", f"More from {s['en']}", f'<div class="cards {s["kind"]}">' + "".join(vcard(*x) for x in same) + "</div>")
        body += block("تعلّم من الصفر", "Learn from zero", cards)
        big = f"https://i.ytimg.com/vi/{i}/maxresdefault.jpg"; vid = None if upcoming(v) or not v["date"] else video_ld(i, title, text or title, big, v["date"], v.get("seconds"))
        if vid and terms_of(i): vid.update(alternateName=en_of(i), keywords=", ".join(terms_of(i)))
        add(f"/v/{i}/", (f"{title} ({terms_of(i)[0]}) | {s['ar']}" if terms_of(i) else f"{title} | {s['ar']}", ""), (f"{en_of(i)} {first if first != title else title + ' من سلسلة ' + s['ar'] + '.'}".strip(), ""), body, s["kind"], (big, big, 1280, 720), lambda lang, vid=vid, way=way: ([vid] if vid else []) + [crumb_ld(lang, way)], vid, en=False)
        INDEX.append({"u": f"/v/{i}/", "ka": s["ar"], "ke": s["en"], "ar": title, "en": en_of(i) or title, "sa": first if first != title else "", "se": ", ".join(terms_of(i)), "b": re.sub(r"https?://\S+", " ", v["text"])})
    films = sorted((x for x in of("films") if upcoming(x[1])), key=lambda kv: kv[1]["date"]); pick = ([x for x in of("films") if not upcoming(x[1])][:1] + films)[:3]
    seen, shorts = set(), []
    for x in of("shorts"):
        if x[1]["show"] not in seen: seen.add(x[1]["show"]); shorts.append(x)
    late = nearest([(c, p) for c in COURSES for p in c["latest"]], lambda x: x[1]); lead = COURSES[0]
    body = f"""<section class="hero"><div class="wrap"><h1>{T(SITE['tagline_ar'], SITE['tagline_en'])}</h1><p class="lede">{T(SITE['lede_ar'], SITE['lede_en'])}</p>
<form class="search" role="search"><div class="field"><input id="search-input" type="search" autocomplete="off" placeholder="{T("ابحث عن موضوع أو محاضرة", "Search topics")}" aria-label="{T("بحث", "Search")}"><button class="go" type="submit">{T("بحث", "Search")}</button></div><div id="results" aria-live="polite"></div></form></div></section>"""
    body += block("المقرّرات" if many else "المقرّر", "Courses" if many else "The course", cards, "/courses/" if many else "")
    if late: body += block(*NEWEST([p for _, p in late]), '<div class="cards">' + "".join(lcard(*x, len(late) == 1) for x in late) + "</div>", f"/{lead['slug']}/")
    body += block("الأفلام", "Films", '<div class="cards films">' + "".join(vcard(*x) for x in pick) + "</div>", "/films/") + block("مقاطع قصيرة", "Shorts", '<div class="cards shorts">' + "".join(vcard(*x) for x in shorts[:4]) + "</div>", "/shorts/") + grant_box()
    org = {"@type": "Organization", "name": SITE["name_ar"], "alternateName": SITE["name_en"], "url": URL + "/", "logo": f"{URL}/assets/logo-512.png", "sameAs": [SITE["youtube"]]}
    add("/", (f"{SITE['name_ar']} | {SITE['home_ar']}", f"{SITE['name_en']} | {SITE['home_en']}"), (SITE["desc_ar"], SITE["desc_en"]), body, "home",
        ld=lambda lang: [{"@type": "WebSite", "name": SITE["name_ar"], "alternateName": [SITE["name_en"], SITE["domain"]], "url": URL + "/", "inLanguage": ["ar", "en"]}, org])
    add("/404.html", (f"الصفحة غير موجودة | {SITE['name_ar']}", ""), ("الصفحة غير موجودة", ""), head("الصفحة غير موجودة", "Page not found", f'<p class="actions"><a class="btn" href="/">{T("إلى الصفحة الرئيسية", "Go to the home page")}</a></p>'), en=False, index=False)

    seen = load(f"{HERE}/lastmod.json") if os.path.exists(f"{HERE}/lastmod.json") else {}; mod, urls = {}, ""
    X = lambda s: html.escape(re.sub(r"[\x00-\x08\x0b-\x1f]", "", s), quote=False)
    for p in sorted(PAGES, key=lambda p: (p["path"].startswith("/v/"), p["path"].count("/"), len(p["path"]), p["path"])):
        for lang in ("ar", "en") if p["en"] else ("ar",):
            doc = render(p, lang); doc = re.sub("\x05(.*?)\x06(.*?)\x07", lambda m: m.group(1 if lang == "ar" else 2), doc, flags=re.S); u = ("/en" if lang == "en" else "") + p["path"]
            assert not re.search("[\x01-\x08]", doc), u
            write(u.lstrip("/") + ("" if u.endswith(".html") else "index.html"), doc)
            if not p["index"]: continue
            main_part = re.sub(r"<section class=\"block\">(?:(?!<section).)*(?:المزيد من|More from|تعلّم من الصفر).*", "", doc[doc.index("<main"):doc.index("</main>")], flags=re.S)
            h = hashlib.md5((doc[:doc.index("<meta property")] + main_part).encode()).hexdigest()[:12]; old = seen.get(u, {}); mod[u] = old if old.get("h") == h else {"h": h, "d": f"{NOW:%Y-%m-%d}"}
            v = p["video"] if lang == "ar" else None
            vx = f"<video:video><video:thumbnail_loc>{X(v['thumbnailUrl'][0])}</video:thumbnail_loc><video:title>{X(v['name'])}</video:title><video:description>{X(v['description'][:2000])}</video:description><video:player_loc>{X(v['embedUrl'])}</video:player_loc>" + (f"<video:duration>{v['duration'][2:-1]}</video:duration>" if v.get("duration") else "") + (f"<video:publication_date>{v['uploadDate']}</video:publication_date>" if v.get("uploadDate") else "") + "</video:video>" if v else ""
            urls += f"<url><loc>{URL}{u}</loc><lastmod>{mod[u]['d']}</lastmod>{vx}</url>\n"
    json.dump(mod, open(f"{HERE}/lastmod.json", "w"), indent=0, sort_keys=True)
    write("search-index.json", json.dumps(INDEX, ensure_ascii=False))
    write("robots.txt", f"User-agent: *\nAllow: /\nDisallow: /_source/\nSitemap: {URL}/sitemap.xml\n")
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">\n' + urls + "</urlset>\n")
    no = [f"{i} ({name(v)})" for i, v in VIDEOS.items() if i not in TERMS["videos"]]
    if no: print("No English name yet, add them to english_terms.json:", "; ".join(no))
    print(f"{len(COURSES)} course(s), {len(VIDEOS)} videos, {len(mod)} addresses in the sitemap -> {OUT}")
if __name__ == "__main__": main()
