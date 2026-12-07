#!/usr/bin/env python3
"""Tra OpenStreetMap (Overpass) cho tuyến Môi trường sống và Hạ tầng.

  python3 -I osm.py song <lat> <lon> [--r 3000]          # đếm tiện ích + điểm trừ quanh BĐS (in JSON)
  python3 -I osm.py diem <lat> <lon> [--r 3000]           # điểm có tên theo nhóm, ưu tiên nơi nổi tiếng (cho pin theo lời)
  python3 -I osm.py duong <lat> <lon> "<tên>" [--r 30000] # tìm đường / tuyến theo tên, in id + trạng thái OSM

Khoảng cách in ra là đường chim bay (mét). Dữ liệu OSM có thể thiếu: số đếm là "ít nhất", không phải tổng tuyệt đối.
"""
import json, math, sys, time, urllib.parse, urllib.request

UA = {"User-Agent": "re-map-video/1.2 (local video tool)"}
MIRRORS = ["https://overpass-api.de/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
           "https://overpass.kumi.systems/api/interpreter"]

# nhóm tiện ích: (nhãn, icon, bộ lọc Overpass)
CATS = {
    "truong": ("Trường học", "school", ['nwr["amenity"~"^(school|kindergarten|university|college)$"]']),
    "y-te": ("Bệnh viện, phòng khám", "hospital", ['nwr["amenity"~"^(hospital|clinic)$"]']),
    "cho": ("Chợ, siêu thị", "shop", ['nwr["amenity"="marketplace"]', 'nwr["shop"~"^(supermarket|mall|department_store)$"]']),
    "ngan-hang": ("Ngân hàng, ATM", "bank", ['nwr["amenity"~"^(bank|atm)$"]']),
    "cong-vien": ("Công viên, thể thao", "park", ['nwr["leisure"~"^(park|sports_centre|pitch|playground)$"]']),
    "an-uong": ("Nhà hàng, quán ăn", "food", ['nwr["amenity"~"^(restaurant|cafe|fast_food)$"]']),
}
NEG = {
    "kcn": ("Khu công nghiệp, nhà máy", 'nwr["landuse"="industrial"]'),
    "rac": ("Bãi rác", 'nwr["landuse"="landfill"]'),
    "xu-ly-nuoc": ("Trạm xử lý nước thải", 'nwr["man_made"="wastewater_plant"]'),
    "nghia-trang": ("Nghĩa trang", 'nwr["landuse"="cemetery"]'),
}


def overpass(q, timeout=90):
    data = urllib.parse.urlencode({"data": q}).encode()
    last = None
    for m in MIRRORS:
        for i in range(4 if m == MIRRORS[0] else 1):
            try:
                req = urllib.request.Request(m, headers=UA, data=data)
                return json.loads(urllib.request.urlopen(req, timeout=timeout).read())
            except Exception as e:  # noqa
                last = e
                time.sleep(8 * (i + 1))  # Overpass hay trả lỗi tạm khi bận / giới hạn lượt
    raise RuntimeError(f"Overpass không trả lời: {last}")


def dist(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371000 * 2 * math.asin(math.sqrt(h))


def _pt(e):
    if "lat" in e:
        return e["lat"], e["lon"]
    c = e.get("center")
    return (c["lat"], c["lon"]) if c else None


def song(lat, lon, r=3000):
    parts = []
    for k, (_, _, fs) in CATS.items():
        for f in fs:
            parts.append(f"{f}(around:{r},{lat},{lon});")
    q = f"[out:json][timeout:80];({''.join(parts)});out center tags;"
    els = overpass(q)["elements"]
    out = {"center": [lat, lon], "r": r, "cats": {}, "neg": {}}
    for k, (lab, icon, fs) in CATS.items():
        items = []
        for e in els:
            t = e.get("tags", {})
            ok = False
            for f in fs:
                key, rx = f.split('["', 1)[1].split('"', 1)[0], f.split('"')[3] if '~' in f else None
                vals = rx.strip("^$()").split("|") if rx else [f.split('"')[3]]
                if t.get(key) in vals:
                    ok = True
            p = _pt(e)
            if ok and p:
                items.append({"name": t.get("name:vi") or t.get("name") or "", "pos": p, "m": round(dist((lat, lon), p))})
        seen, uniq = set(), []
        for it in sorted(items, key=lambda x: x["m"]):
            key = (it["name"], round(it["pos"][0], 4), round(it["pos"][1], 4))
            if key not in seen:
                seen.add(key)
                uniq.append(it)
        out["cats"][k] = {"label": lab, "icon": icon, "n1": sum(1 for x in uniq if x["m"] <= 1000), "n3": len(uniq),
                          "nearest_named": next((x for x in uniq if x["name"]), None), "items": uniq}
    time.sleep(2)
    q = f"[out:json][timeout:80];({''.join(f'{f}(around:5000,{lat},{lon});' for _, f in NEG.values())});out center tags;"
    els = overpass(q)["elements"]
    for k, (lab, f) in NEG.items():
        key, v = f.split('["')[1].split('"')[0], f.split('"')[3]
        hits = sorted(({"name": e.get("tags", {}).get("name", ""), "pos": _pt(e), "m": round(dist((lat, lon), _pt(e)))}
                       for e in els if e.get("tags", {}).get(key) == v and _pt(e)), key=lambda x: x["m"])
        out["neg"][k] = {"label": lab, "nearest": hits[0] if hits else None, "n5": len(hits)}
    return out


def duong(lat, lon, name, r=30000):
    q = (f'[out:json][timeout:80];(way["name"~"{name}",i](around:{r},{lat},{lon});'
         f'relation["name"~"{name}",i](around:{r},{lat},{lon}););out tags center;')
    for e in overpass(q)["elements"]:
        t = e.get("tags", {})
        st = "thi-cong" if t.get("highway") == "construction" or t.get("railway") == "construction" or "construction" in t else \
             "de-xuat" if t.get("highway") == "proposed" or t.get("railway") == "proposed" or "proposed" in t else "xong?"
        p = _pt(e)
        print(f'{e["type"]}/{e["id"]}\t{t.get("name")}\t{t.get("highway") or t.get("railway") or t.get("route") or ""}\t{st}\t'
              f'{round(dist((lat, lon), p)) if p else "?"} m')


if __name__ == "__main__":
    a = sys.argv[1:]
    r = int(a[a.index("--r") + 1]) if "--r" in a else None
    if a and a[0] == "song":
        print(json.dumps(song(float(a[1]), float(a[2]), r or 3000), ensure_ascii=False))
    elif a and a[0] == "duong":
        duong(float(a[1]), float(a[2]), a[3], r or 30000)
    elif not (a and a[0] == "diem"):
        print(__doc__)


# ---------------- địa điểm có tên + ảnh (cho cảnh "cắm pin theo lời") ----------------
def diem(lat, lon, r=3000, per=8):
    """Mỗi nhóm: các điểm CÓ TÊN, ưu tiên nơi nổi tiếng (có wikidata / ảnh / thương hiệu), rồi gần."""
    parts = "".join(f"{f}(around:{r},{lat},{lon});" for _, _, fs in CATS.values() for f in fs)
    els = overpass(f"[out:json][timeout:80];({parts});out center tags;")["elements"]
    out = {}
    for k, (lab, _, fs) in CATS.items():
        rows, seen = [], set()
        for e in els:
            t, p = e.get("tags", {}), _pt(e)
            name = t.get("name:vi") or t.get("name")
            if not p or not name or name in seen:
                continue
            ok = False
            for f in fs:
                key = f.split('["', 1)[1].split('"', 1)[0]
                rx = f.split('"')[3]
                vals = rx.strip("^$()").split("|") if "~" in f else [rx]
                ok = ok or t.get(key) in vals
            if not ok:
                continue
            seen.add(name)
            score = (3 if t.get("wikidata") or t.get("wikipedia") else 0) + (2 if t.get("wikimedia_commons") or t.get("image") else 0) + (1 if t.get("brand") else 0)
            rows.append({"name": name, "en": t.get("name:en", ""), "ll": list(p), "m": round(dist((lat, lon), p)), "score": score,
                         "wikidata": t.get("wikidata", ""), "commons": t.get("wikimedia_commons", ""), "image": t.get("image", ""), "brand": t.get("brand", "")})
        rows.sort(key=lambda x: (-x["score"], x["m"]))
        out[k] = {"label": lab, "items": rows[:per]}
    return out


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "diem":
    a = sys.argv[1:]
    print(json.dumps(diem(float(a[1]), float(a[2]), int(a[a.index("--r") + 1]) if "--r" in a else 3000), ensure_ascii=False))
