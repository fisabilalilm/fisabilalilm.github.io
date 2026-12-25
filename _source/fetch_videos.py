#!/usr/bin/env python3
"""Refresh content/videos.json from the channel's PUBLIC YouTube playlists (no keys).

Two requests per show: the playlist page (ids, titles, lengths, premiere times) and the public
feed (text and dates of the newest 15). Videos already known keep what they have.
Then the covers: one small picture per video in /t/, fetched again only when YouTube's changed."""
import datetime as dt, io, json, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = json.load(open(f"{HERE}/content/site.json", encoding="utf-8"))
PATH = f"{HERE}/content/videos.json"
CACHE = os.environ.get("PLAYLIST_CACHE")          # folder with <playlist>.html/.xml, for offline runs
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015", "m": "http://search.yahoo.com/mrss/"}

def get(pl, kind):
    if CACHE: return open(f"{CACHE}/{pl}.{kind}", encoding="utf-8").read()
    url = {"html": f"https://www.youtube.com/playlist?list={pl}", "xml": f"https://www.youtube.com/feeds/videos.xml?playlist_id={pl}"}[kind]
    r = urllib.request.Request(url, headers={"Accept-Language": "ar", "User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(r, timeout=30).read().decode("utf-8", "replace")

def premiere_of(texts):
    for t in texts:                                # "العرض الأول في 29/12/2026، 10:00" (Pacific time, 24 h)
        t = re.sub("[\u200e\u200f]", "", t)
        m = re.search(r"العرض الأول في (\d+)/(\d+)/(\d{4})\D+(\d+):(\d+)\s*(ص|م)?", t)
        if m:
            d, mo, y, h, mi = map(int, m.groups()[:5])
            if m.group(6): h = h % 12 + (12 if m.group(6) == "م" else 0)
            local = dt.datetime(y, mo, d, h, mi, tzinfo=ZoneInfo("America/Los_Angeles"))
            return local.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def page(pl):
    m = re.search(r"var ytInitialData = (\{.*?\});</script>", get(pl, "html"), re.S)
    out = {}
    def walk(o):
        if isinstance(o, dict):
            for k in ("playlistVideoRenderer", "lockupViewModel", "shortsLockupViewModel"):
                if isinstance(o.get(k), dict):
                    s = json.dumps(o[k], ensure_ascii=False)
                    f = re.search(r'"(?:videoId|contentId)": "([\w-]{11})"', s)
                    if not f or f.group(1) in out: continue
                    texts = [json.loads(f'"{x}"') for x in re.findall(r'"(?:content|text|simpleText)": "((?:[^"\\]|\\.)*)"', s)]
                    t = (o[k].get("overlayMetadata") or {}).get("primaryText", {}).get("content")
                    if not t:
                        x = ((o[k].get("metadata") or {}).get("lockupMetadataViewModel") or {}).get("title", {}).get("content")
                        t = x or "".join(r.get("text", "") for r in (o[k].get("title") or {}).get("runs", []))
                    n = next((x for x in texts if re.fullmatch(r"\d+(:\d\d){1,2}", x)), None)
                    out[f.group(1)] = {"title": t, "premiere": premiere_of(texts), "seconds": n and sum(int(k) * 60 ** e for e, k in enumerate(reversed(n.split(":"))))}
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    if m: walk(json.loads(m.group(1)))
    return out

def feed(pl):
    return {e.find("yt:videoId", NS).text: {"title": e.find("a:title", NS).text, "text": e.find(".//m:description", NS).text or "",
            "date": e.find("a:published", NS).text} for e in ET.fromstring(get(pl, "xml")).findall("a:entry", NS)}

def cover(i, v, kind):
    """Save /t/<id>.webp (films 640x360, Shorts 360x640) and remember YouTube's fingerprint of the picture."""
    out = f"{os.path.dirname(HERE)}/t/{i}.webp"
    for q in ("maxresdefault", "hqdefault"):
        try:
            u = f"https://i.ytimg.com/vi/{i}/{q}.jpg"
            with urllib.request.urlopen(urllib.request.Request(u, method="HEAD"), timeout=20) as h: tag = q[0] + (h.headers.get("ETag") or h.headers.get("Content-Length") or "").strip('"')
            if tag == v.get("cover") and os.path.exists(out): return
            from PIL import Image
            im = Image.open(io.BytesIO(urllib.request.urlopen(u, timeout=20).read())).convert("RGB"); w, h = im.size
            if w * 9 != h * 16: im = im.crop((0, (h - w * 9 // 16) // 2, w, (h + w * 9 // 16) // 2)); w, h = im.size    # black bars of the small size
            if kind == "shorts": k = h * 9 / 16; im = im.crop((round((w - k) / 2), 0, round((w + k) / 2), h))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            im.resize((360, 640) if kind == "shorts" else (640, 360), Image.LANCZOS).save(out, quality=78, method=6); v["cover"] = tag; return
        except Exception as e: err = e
    return f"cover of {i} not read: {err}"

def main():
    db = json.load(open(PATH, encoding="utf-8")) if os.path.exists(PATH) else {}
    new, notes = {}, []
    for s in SITE["shows"]:
        got = {}
        for name, fn in (("page", page), ("feed", feed)):
            try: got[name] = fn(s["playlist"])
            except Exception as e: notes.append(f"{name} of {s['slug']} not read: {e}")
        pg, fd = got.get("page") or {}, got.get("feed") or {}
        ids = list(pg) + [i for i in fd if i not in pg]
        if not pg: ids += [i for i, v in db.items() if v["show"] == s["slug"] and i not in ids]
        for i in ids:
            old, p, f = db.get(i, {}), pg.get(i, {}), fd.get(i, {})
            v = {"show": s["slug"], "title": f.get("title") or p.get("title") or old.get("title"),
                 "text": f.get("text") or old.get("text", ""), "premiere": p.get("premiere") or old.get("premiere"),
                 "date": p.get("premiere") or old.get("premiere") or f.get("date") or old.get("date"),
                 "seconds": p.get("seconds") or old.get("seconds"), "cover": old.get("cover")}
            if v["title"]: new[i] = v
            else: notes.append(f"no title for {i} in {s['slug']}")
    if len(new) < 0.8 * len(db): sys.exit(f"refusing to shrink the list from {len(db)} to {len(new)}: {notes[:5]}")
    kind = {s["slug"]: s["kind"] for s in SITE["shows"]}
    with ThreadPoolExecutor(8) as ex: notes += [n for n in ex.map(lambda x: cover(x[0], x[1], kind[x[1]["show"]]), new.items()) if n]
    json.dump(new, open(PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    print(f"{len(new)} videos, {len(notes)} notes", *notes, sep="\n  ")
if __name__ == "__main__": main()
