#!/usr/bin/env python3
"""Tìm ảnh thật của một địa điểm trên Wikimedia Commons (giấy phép mở, có tác giả).

  python3 -I anh.py tim "<tên>" <lat> <lon> [--wikidata Q123] [--n 4]     # in các ứng viên (JSON)
  python3 -I anh.py tai <File:...> <out.jpg>                              # tải bản 1080px + in credit

Thứ tự: ảnh chính Wikidata (P18) → tìm theo tên trên Commons (lọc ảnh có toạ độ gần) → ảnh chụp trong 150 m có tên khớp.
Luôn XEM ảnh trước khi dùng: Commons có ảnh trùng tên mà không đúng chỗ.
"""
import json, math, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request

UA = {"User-Agent": "re-map-video/1.2 (local video tool)"}
API = "https://commons.wikimedia.org/w/api.php"


def get(url, params):
    """Commons giới hạn lượt gọi: giãn 1 s mỗi lần, gặp 429 thì chờ lâu dần rồi thử lại."""
    q = urllib.parse.urlencode({**params, "format": "json", "maxlag": 5})
    for i in range(6):
        time.sleep(1.0)
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(f"{url}?{q}", headers=UA), timeout=30).read())
        except urllib.error.HTTPError as e:
            if e.code != 429 or i == 5:
                raise
            time.sleep(15 * (i + 1))


def dist(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371000 * 2 * math.asin(math.sqrt(h))


def norm(s):
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d"))
    return re.sub(r"[^a-z0-9 ]", " ", "".join(c for c in s if unicodedata.category(c) != "Mn"))


STOP = set("truong hoc tieu trung pho thong quoc te benh vien phong kham cong vien sieu thi cho ngan hang chi nhanh cn the the "
           "school international hospital clinic park the of and va tp ho chi minh thanh district quan phuong".split())


def tokens(name):
    return [w for w in norm(name).split() if len(w) > 2 and w not in STOP]


def info(titles):
    if not titles:
        return {}
    d = get(API, {"action": "query", "titles": "|".join(titles[:40]), "prop": "imageinfo|coordinates",
                  "iiprop": "url|extmetadata|size|mime", "iiurlwidth": 1080})
    out = {}
    for p in d.get("query", {}).get("pages", {}).values():
        ii = (p.get("imageinfo") or [{}])[0]
        if not ii.get("mime", "").startswith("image/jpeg") and not ii.get("mime", "").startswith("image/png"):
            continue
        md = ii.get("extmetadata", {})
        strip = lambda x: re.sub(r"<[^>]+>", "", (md.get(x) or {}).get("value", "")).strip()
        c = (p.get("coordinates") or [{}])[0]
        out[p["title"]] = {"file": p["title"], "thumb": ii.get("thumburl"), "w": ii.get("width"), "h": ii.get("height"),
                           "author": strip("Artist")[:80], "license": strip("LicenseShortName"),
                           "ll": [c["lat"], c["lon"]] if "lat" in c else None}
    return out


def tim(name, lat, lon, wikidata="", n=4):
    found, order = {}, []
    if wikidata:
        try:
            e = get("https://www.wikidata.org/w/api.php", {"action": "wbgetclaims", "entity": wikidata, "property": "P18"})
            for c in e.get("claims", {}).get("P18", []):
                order.append(("wikidata", "File:" + c["mainsnak"]["datavalue"]["value"]))
        except Exception:  # noqa
            pass
    tk = tokens(name)
    try:
        r = get(API, {"action": "query", "list": "search", "srsearch": name, "srnamespace": 6, "srlimit": 20})
        order += [("ten", x["title"]) for x in r["query"]["search"]]
    except Exception:  # noqa
        pass
    try:
        r = get(API, {"action": "query", "list": "geosearch", "gscoord": f"{lat}|{lon}", "gsradius": 150, "gslimit": 50, "gsnamespace": 6})
        order += [("gan", x["title"]) for x in r["query"]["geosearch"]]
    except Exception:  # noqa
        pass
    meta = info(list(dict.fromkeys(t for _, t in order)))
    for how, t in order:
        m = meta.get(t)
        if not m or t in found:
            continue
        m = dict(m)
        m["d"] = round(dist((lat, lon), m["ll"])) if m["ll"] else None
        hit = sum(1 for w in tk if w in norm(t))
        if how == "wikidata":
            m["why"] = "wikidata"
        elif how == "ten" and ((m["d"] is not None and m["d"] < 800 and hit) or (m["d"] is None and hit >= max(2, len(tk)))):
            m["why"] = f"ten ({hit} chữ khớp)"
        elif how == "gan" and hit:
            m["why"] = f"gan {m['d']} m + tên khớp"
        else:
            continue
        found[t] = m
        if len(found) >= n:
            break
    return list(found.values())


def tai(file, out):
    m = info([file]).get(file)
    if not m:
        raise SystemExit(f"không lấy được {file}")
    data = urllib.request.urlopen(urllib.request.Request(m["thumb"], headers=UA), timeout=60).read()
    open(out, "wb").write(data)
    return f"{m['author'] or 'Wikimedia Commons'} / {m['license']} (Wikimedia Commons)"


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "tim":
        wd = a[a.index("--wikidata") + 1] if "--wikidata" in a else ""
        n = int(a[a.index("--n") + 1]) if "--n" in a else 4
        print(json.dumps(tim(a[1], float(a[2]), float(a[3]), wd, n), ensure_ascii=False, indent=1))
    elif a and a[0] == "tai":
        print(tai(a[1], a[2]))
    else:
        print(__doc__)
