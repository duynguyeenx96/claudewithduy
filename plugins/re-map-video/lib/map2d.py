#!/usr/bin/env python3
"""Video bản đồ 2D nhìn từ trên (9:16, ~60s/tập): Môi trường sống và Hạ tầng.

  python3 -I map2d.py plan <ho-so.json> song <thu-muc-goc>      # tra OSM, ra song-tien-ich/ và song-moi-truong/
  python3 -I map2d.py plan <ho-so.json> ha-tang <thu-muc-goc>   # cần ho-so.ha_tang (kèm osm id hoặc tên + nguồn)
  python3 -I map2d.py make <thu-muc-tap>                        # tải ảnh vệ tinh, ra index.html

ho-so.ha_tang: [{"ten": "Metro số 1", "loai": "metro|duong|cau|cao-toc", "trang_thai": "xong|thi-cong|phe-duyet|de-xuat",
                 "osm": ["relation/123", "way/456"] (hoặc "tim": "tên trên OSM", hoặc "loc": 'way["railway"="subway"]', "r": 15000), "nam": "2024", "du_kien": "2026",
                 "nguon": "https://…", "ghi": "…"}]
Khoảng cách tới tuyến là đường chim bay tới điểm gần nhất của tuyến.
"""
import datetime, json, math, os, shutil, subprocess, sys, time

LIB = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.dirname(LIB)
sys.path.insert(0, LIB)
sys.path.insert(0, os.path.join(PLUGIN, "skills", "re-map-video", "scripts"))
from hoso import val  # noqa: E402
from osm import song as osm_song, overpass, dist, CATS  # noqa: E402
from cards import probe, MUSIC, FONTS  # noqa: E402

TODAY = datetime.date.today().strftime("%m/%Y")
SHORT = {"truong": "TRƯỜNG HỌC", "y-te": "CƠ SỞ Y TẾ", "cho": "CHỢ, SIÊU THỊ", "ngan-hang": "NGÂN HÀNG, ATM",
         "cong-vien": "CÔNG VIÊN", "an-uong": "QUÁN ĂN"}
NEG_SHORT = {"kcn": "KCN, NHÀ MÁY", "rac": "BÃI RÁC", "xu-ly-nuoc": "TRẠM XỬ LÝ", "nghia-trang": "NGHĨA TRANG"}
MANY = 10
COLOR = {"truong": "#ffd166", "y-te": "#ff6b6b", "cho": "#4fd1c5", "ngan-hang": "#8fb3ff", "cong-vien": "#3ddc84", "an-uong": "#ff9f43"}
ST_ORDER = ["xong", "thi-cong", "phe-duyet", "de-xuat"]
ST_TXT = {"xong": "Đã hoàn thành", "thi-cong": "Đang thi công", "phe-duyet": "Đã phê duyệt", "de-xuat": "Mới đề xuất"}
OSM_SRC = f"Nguồn: © OpenStreetMap contributors (tra {TODAY}). Số đếm là tối thiểu, OSM có thể thiếu điểm. Khoảng cách đường chim bay."


def km(m):
    return f"{m / 1000:.1f}".replace(".", ",") + " km" if m >= 1000 else f"{round(m / 10) * 10} m"


def outro(d, title, sub):
    return {"type": "outro", "title": title, "sub": sub, "cta": "ĐỂ LẠI BÌNH LUẬN ĐỂ ĐƯỢC TƯ VẤN", "view": "all"}


# ---------------- plan: môi trường sống ----------------
def plan_song(d, root):
    lat, lon = val(d, "vi_tri.center")[0]
    data = osm_song(lat, lon, 3000)
    name = val(d, "ten")[0]
    sc = [{"type": "intro", "k": "MÔI TRƯỜNG SỐNG", "title": ["QUANH NHÀ", "CÓ GÌ?"], "sub": name, "view": "r3", "rings": False},
          {"type": "rings", "k": "BÁN KÍNH ĐI BỘ VÀ ĐI XE", "title": ["TRONG", "1 VÀ 3 KM"], "sub": "Đếm tiện ích theo dữ liệu bản đồ mở", "view": "r3"}]
    cells = []
    for k, c in data["cats"].items():
        if not c["n3"]:
            continue
        nn = c["nearest_named"]
        many = c["n3"] > MANY  # nhiều thì chỉ nêu số lượng, không chấm từng điểm
        # mở ở khung 1 km (đếm n1) rồi lùi ra 3 km (đếm tiếp lên n3); nhóm đông chỉ hiện vùng sáng mật độ, không chấm điểm
        sc.append({"type": "cat", "k": c["label"].upper(), "title": [f"{c['n3']} {SHORT[k]}", "TRONG 3 KM"],
                   "count": {"n1": c["n1"], "n3": c["n3"], "word": SHORT[k]}, "color": COLOR[k], "cat": k,
                   "heat": [{"ll": it["pos"], "m": it["m"]} for it in c["items"]] if many else [],
                   "sub": "Vùng sáng là nơi tập trung nhiều" if many else
                          (f"Gần nhất: {nn['name']} ~{km(nn['m'])}" if nn else ""),
                   "dots": [] if many else [{"ll": it["pos"], "hot": bool(nn) and it["name"] == nn["name"] and it["m"] == nn["m"]} for it in c["items"]],
                   "label": None if many or not nn else {"ll": nn["pos"], "t1": c["label"].upper(), "t2": f"{nn['name'][:22]} · {km(nn['m'])}"},
                   "view": "r1", "view2": "r3", "src": OSM_SRC})
        cells.append({"v": c["n3"], "l": SHORT[k].capitalize(), "e": f"{c['n1']} trong 1 km", "cat": k, "c": COLOR[k]})
    sc.append({"type": "summary", "k": "TỔNG HỢP", "title": ["TIỆN ÍCH", "TRONG 3 KM"], "cells": cells[:6], "dim": True, "view": "r3", "src": OSM_SRC})
    sc.append(outro(d, ["ĐI XEM", "TẬN NƠI"], "Thử đi một vòng quanh khu vào giờ cao điểm"))
    taps = {"tien-ich": sc}

    sc2 = [{"type": "intro", "k": "MÔI TRƯỜNG SỐNG", "title": ["XUNG QUANH", "CÓ GÌ CẦN NÉ?"], "sub": name, "view": "r5", "rings": False}]
    for k, n in data["neg"].items():
        hit = n["nearest"]
        if hit:
            sc2.append({"type": "neg", "k": n["label"].upper() + " GẦN NHẤT", "title": [f"CÁCH {NEG_SHORT[k]}", km(hit["m"]).upper()],
                        "sub": (hit["name"] or "Không có tên trên bản đồ") + f" · {n['n5']} điểm trong 5 km",
                        "dots": [{"ll": hit["pos"], "hot": True}], "link_ll": hit["pos"],
                        "label": {"ll": hit["pos"], "t1": n["label"].upper(), "t2": f"{(hit['name'] or 'Không tên')[:22]} · {km(hit['m'])}"},
                        "view": "fit", "fit_ll": [hit["pos"]], "src": OSM_SRC + " Nên tự đến xem thực tế."})
        else:
            sc2.append({"type": "neg", "k": n["label"].upper(), "title": [f"KHÔNG CÓ {NEG_SHORT[k]}", "TRONG 5 KM"],
                        "sub": "Theo dữ liệu bản đồ mở", "view": "r5", "src": OSM_SRC})
    parks = data["cats"]["cong-vien"]
    near_parks = [it for it in parks["items"] if it["m"] <= 1000]
    if near_parks:
        sc2.append({"type": "cat", "k": "KHÔNG GIAN XANH, THỂ THAO", "title": [f"{len(near_parks)} CÔNG VIÊN", "TRONG 1 KM"],
                    "sub": "Gồm công viên, sân thể thao, sân chơi",
                    "dots": [] if len(near_parks) > MANY else [{"ll": it["pos"], "hot": False} for it in near_parks],
                    "heat": [{"ll": it["pos"], "m": it["m"]} for it in near_parks] if len(near_parks) > MANY else [],
                    "color": COLOR["cong-vien"], "cat": "cong-vien", "view": "r3", "view2": "r1", "src": OSM_SRC})
    rows = []
    for p, lab in (("song.dan_cu", "Dân cư"), ("song.an_ninh", "An ninh"), ("song.tieng_on", "Tiếng ồn, khói bụi")):
        v = val(d, p)[0]
        if v:
            rows.append({"label": lab, "value": str(v), "st": "unk"})
    if rows:
        sc2.append({"type": "checklist", "k": "GHI NHẬN THỰC TẾ", "title": ["SỐNG Ở ĐÂY", "THẾ NÀO?"], "rows": rows, "dim": True, "view": "r3",
                    "src": "Nguồn: sale ghi nhận tại chỗ."})
    sc2.append(outro(d, ["XEM VÀO", "GIỜ CAO ĐIỂM"], "Tiếng ồn, mùi, kẹt xe chỉ thấy khi đến tận nơi"))
    taps["moi-truong"] = sc2
    return taps, {"center": [lat, lon], "radius_m": 5200}


# ---------------- plan: hạ tầng ----------------
def fetch_geom(item, lat, lon):
    if item.get("osm"):
        ids = {"way": [], "relation": []}
        for x in item["osm"]:
            t, i = x.split("/")
            ids[t].append(i)
        q = "[out:json][timeout:90];(" + "".join(f"{t}(id:{','.join(v)});" for t, v in ids.items() if v) + ");out geom;"
    elif item.get("loc"):  # bộ lọc Overpass thô, vd way["railway"="subway"]
        q = f'[out:json][timeout:90];{item["loc"]}(around:{item.get("r", 15000)},{lat},{lon});out geom;'
    else:
        q = f'[out:json][timeout:90];way["name"~"{item["tim"]}",i](around:{item.get("r", 15000)},{lat},{lon});out geom;'
    parts = []
    for e in overpass(q)["elements"]:
        if e["type"] == "way" and e.get("geometry"):
            parts.append([(g["lat"], g["lon"]) for g in e["geometry"]])
        for m in e.get("members", []):
            if m.get("type") == "way" and m.get("geometry"):
                parts.append([(g["lat"], g["lon"]) for g in m["geometry"]])
    return parts


def plan_ha_tang(d, root):
    lat, lon = val(d, "vi_tri.center")[0]
    items = sorted([h for h in (d.get("ha_tang") or [])], key=lambda h: ST_ORDER.index(h["trang_thai"]))
    if not items:
        sys.exit("ho-so.ha_tang trống: tra cứu dự án hạ tầng (kèm nguồn) rồi điền trước.")
    lines, allpts = [], []
    for h in items:
        parts = fetch_geom(h, lat, lon)
        time.sleep(1.5)
        if not parts:
            print(f"  bỏ {h['ten']}: không tìm thấy hình tuyến trên OSM (điền osm id)")
            continue
        m = min(dist((lat, lon), p) for pp in parts for p in pp)
        lines.append({"h": h, "parts": parts, "m": m})
        allpts += [p for pp in parts for p in pp]
    taps, ext = {}, {"center": [lat, lon], "pts": allpts}
    for n in range(0, len(lines), 5):
        chunk = lines[n:n + 5]
        tid = "tong-quan" if len(lines) <= 5 else f"phan-{n // 5 + 1}"
        sc = [{"type": "intro", "k": "HẠ TẦNG VÀ QUY HOẠCH", "title": ["ĐƯỜNG SÁ", "QUANH ĐÂY"], "sub": val(d, "ten")[0], "view": "all", "rings": False}]
        for i, L in enumerate(chunk):
            h = L["h"]
            when = (f"Hoàn thành {h['nam']}" if h["trang_thai"] == "xong" and h.get("nam") else
                    f"Dự kiến {h['du_kien']}" if h.get("du_kien") else ST_TXT[h["trang_thai"]])
            host = h.get("nguon", "").split("/")[2] if "://" in h.get("nguon", "") else h.get("nguon", "")
            sc.append({"type": "line", "line": i, "badge": h["trang_thai"], "title": [h["ten"].upper(), f"CÁCH {km(L['m']).upper()}"],
                       "sub": when + (f" · {h['ghi']}" if h.get("ghi") else ""), "view": "line",
                       "src": f"Nguồn: {host or 'cần bổ sung'}. Hình tuyến: © OpenStreetMap contributors. Khoảng cách đường chim bay tới điểm gần nhất."})
        cnt = {s: sum(1 for L in chunk if L["h"]["trang_thai"] == s) for s in ST_ORDER}
        sc.append({"type": "legend", "k": "PHÂN BIỆT RÕ TRẠNG THÁI", "items": [{"st": s, "n": cnt[s]} for s in ST_ORDER], "view": "all"})
        sc.append(outro(d, ["HẠ TẦNG", "THEO TIẾN ĐỘ THẬT"], "Tiến độ có thể đổi, theo dõi thông báo chính thức"))
        taps[tid] = (sc, [{"ten": L["h"]["ten"], "st": L["h"]["trang_thai"], "parts": L["parts"]} for L in chunk])
    return taps, ext


def plan(hoso_path, tuyen, root):
    d = json.load(open(hoso_path, encoding="utf8"))
    if not val(d, "vi_tri.center")[0]:
        sys.exit("Thiếu vi_tri.center")
    taps, ext = (plan_song if tuyen == "song" else plan_ha_tang)(d, root)
    for tid, v in taps.items():
        scenes, lines = (v if isinstance(v, tuple) else (v, []))
        for i, s in enumerate(scenes):
            s["id"] = f"s{i}"
        import avfx
        avfx.add_drafts(scenes, val(d, "ten")[0])
        pdir = os.path.join(root, f"{tuyen}-{tid}")
        os.makedirs(pdir, exist_ok=True)
        out = {"tuyen": tuyen, "tap": tid, "name": val(d, "ten")[0], "kicker": "Môi trường sống" if tuyen == "song" else "Hạ tầng và quy hoạch",
               "center": ext["center"], "lines": lines, "scenes": scenes, "music": {"source": "inspiration", "volume": 0.5},
               **({"quy_dinh": d["quy_dinh"]} if d.get("quy_dinh") else {})}
        p = os.path.join(pdir, "scenes.json")
        if os.path.exists(p):
            old = json.load(open(p, encoding="utf8"))
            olds = {o["id"]: o for o in old.get("scenes", [])}
            for sc_ in out["scenes"]:  # giữ lời thoại đã sửa tay khi lên tập lại
                o = olds.get(sc_["id"])
                if o and o.get("type") == sc_["type"] and o.get("vo") and not o.get("vo_nhap"):
                    sc_["vo"] = o["vo"]; sc_.pop("vo_nhap", None)
            for k in ("voice", "music", "voice_name"):
                if k in old:
                    out[k] = old[k]
        json.dump(out, open(p, "w", encoding="utf8"), ensure_ascii=False, indent=1)
        print(f"  {tuyen}-{tid}: {len(scenes)} cảnh → {p}")


# ---------------- make ----------------
def mpp(lat, z):
    return 156543.03392 * math.cos(math.radians(lat)) / 2 ** z


def simplify(pts, tol):
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1
    dm, idx = 0, 0
    for i in range(1, len(pts) - 1):
        dd = abs(dy * pts[i][0] - dx * pts[i][1] + b[0] * a[1] - b[1] * a[0]) / L
        if dd > dm:
            dm, idx = dd, i
    return simplify(pts[:idx + 1], tol)[:-1] + simplify(pts[idx:], tol) if dm > tol else [a, b]


BASE = {"pins": 5.0, "intro": 4.5, "rings": 5.0, "cat": 6.5, "summary": 7.0, "neg": 6.0, "checklist": 7.0, "line": 7.0, "legend": 6.0, "outro": 6.0}


def make(pdir):
    from build_data import px, get, TILE
    from PIL import Image
    pdir = os.path.abspath(pdir)
    cfg = json.load(open(os.path.join(pdir, "scenes.json"), encoding="utf8"))
    lat, lon = cfg["center"]
    scenes = cfg["scenes"]
    # extent in metres around home
    allll = [(lat, lon)]
    for L in cfg["lines"]:
        allll += [p for pp in L["parts"] for p in pp]
    for s in scenes:
        allll += [tuple(x["ll"]) for x in s.get("dots", [])] + [tuple(x["ll"]) for x in s.get("pins", [])]
    R = 5200
    def m_of(ll):
        return ((ll[1] - lon) * 111320 * math.cos(math.radians(lat)), (lat - ll[0]) * 110540)
    ms = [m_of(ll) for ll in allll]
    half_w = max(R, max(abs(x) for x, _ in ms) * 1.15)
    half_h = max(R, max(abs(y) for _, y in ms) * 1.15)
    z = 16
    while z > 10 and 2 * max(half_w, half_h) / mpp(lat, z) > 4096:
        z -= 1
    cx, cy = px(lat, lon, z)
    hx, hy = int(half_w / mpp(lat, z) / 256) + 1, int(half_h / mpp(lat, z) / 256) + 1
    tx0, ty0 = int(cx // 256) - hx, int(cy // 256) - hy
    nx, ny = 2 * hx, 2 * hy
    cache = os.path.join(os.path.dirname(pdir), ".tilecache")
    os.makedirs(cache, exist_ok=True)
    os.makedirs(os.path.join(pdir, "assets"), exist_ok=True)
    img = Image.new("RGB", (nx * 256, ny * 256), (40, 52, 40))
    from concurrent.futures import ThreadPoolExecutor
    def fetch(job):
        i, j = job
        p = os.path.join(cache, f"{z}_{ty0 + j}_{tx0 + i}.jpg")
        if not os.path.exists(p):
            open(p, "wb").write(get(TILE.format(z=z, y=ty0 + j, x=tx0 + i)))
        return i, j, p
    with ThreadPoolExecutor(8) as ex:
        for i, j, p in ex.map(fetch, [(i, j) for j in range(ny) for i in range(nx)]):
            try:
                img.paste(Image.open(p).convert("RGB"), (i * 256, j * 256))
            except Exception:
                pass
    img.save(os.path.join(pdir, "assets", "map.jpg"), quality=84)
    # nền rộng (zoom - 2, phủ gấp ~4 lần) để góc nhìn xa / phần dưới khung 9:16 không lộ mép ảnh
    z0 = z - 2
    c0x, c0y = px(lat, lon, z0)
    h0x, h0y = hx // 2 + 3, hy // 2 + 5
    b0x, b0y = int(c0x // 256) - h0x, int(c0y // 256) - h0y
    img0 = Image.new("RGB", (2 * h0x * 256, 2 * h0y * 256), (40, 52, 40))
    def fetch0(job):
        i, j = job
        p = os.path.join(cache, f"{z0}_{b0y + j}_{b0x + i}.jpg")
        if not os.path.exists(p):
            open(p, "wb").write(get(TILE.format(z=z0, y=b0y + j, x=b0x + i)))
        return i, j, p
    with ThreadPoolExecutor(8) as ex:
        for i, j, p in ex.map(fetch0, [(i, j) for j in range(2 * h0y) for i in range(2 * h0x)]):
            try:
                img0.paste(Image.open(p).convert("RGB"), (i * 256, j * 256))
            except Exception:
                pass
    img0.save(os.path.join(pdir, "assets", "map0.jpg"), quality=80)
    back = {"x": b0x * 256 * 4 - tx0 * 256, "y": b0y * 256 * 4 - ty0 * 256, "k": 4}
    print(f"  map z{z} {nx}x{ny} tiles")
    P = lambda ll: [round(px(ll[0], ll[1], z)[0] - tx0 * 256, 1), round(px(ll[0], ll[1], z)[1] - ty0 * 256, 1)]
    home = P((lat, lon))
    per_m = 1 / mpp(lat, z)

    def fit_pts(points, pad=1.25, smax=1.6, box=(1000, 900)):
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        w, h = max(xs) - min(xs) or 1, max(ys) - min(ys) or 1
        s = min(box[0] / (w * pad), box[1] / (h * pad), smax)
        return {"x": (max(xs) + min(xs)) / 2, "y": (max(ys) + min(ys)) / 2, "s": s}

    def circle(rm):
        r = rm * per_m
        return fit_pts([[home[0] - r, home[1] - r], [home[0] + r, home[1] + r]], 1.12)

    lines = [{"st": L["st"], "parts": [simplify([P(p) for p in pp], 1.2) for pp in L["parts"]]} for L in cfg["lines"]]
    all_pts = [home] + [p for L in lines for pp in L["parts"] for p in pp]
    views = {"r1": circle(1150), "r3": circle(3150), "r5": circle(5000), "all": fit_pts(all_pts, 1.15) if lines else circle(3150)}
    out_sc = []
    for s in scenes:
        s2 = dict(s)
        if s.get("dots"):
            s2["dots"] = [{"p": P(x["ll"]), "hot": x.get("hot", False)} for x in s["dots"]]
            s2["dot_step"] = round(min(0.08, 2.0 / max(1, len(s["dots"]))), 3)
        if s.get("label"):
            s2["label"] = {"p": P(s["label"]["ll"]), "t1": s["label"]["t1"], "t2": s["label"]["t2"]}
        if s.get("link_ll"):
            s2["link"] = P(s["link_ll"])
        if s.get("heat"):
            s2["heat"] = [{"p": P(x["ll"]), "m": x["m"]} for x in s["heat"]]
            s2["heat_r"] = round(170 * per_m, 2)
        if s.get("view2"):
            s2["cam2"] = views[s["view2"]]
        v = s.get("view", "r3")
        if s.get("pins"):
            s2["pins"] = [{**x, "p": P(x["ll"])} for x in s["pins"]]
            s2["cam"] = fit_pts([home] + [x["p"] for x in s2["pins"]], 1.35, 2.2, (860, 700))
        elif v == "fit":
            s2["cam"] = fit_pts([home] + [P(x) for x in s["fit_ll"]], 1.6)
        elif v == "line":
            s2["cam"] = fit_pts([home] + [p for pp in lines[s["line"]]["parts"] for p in pp], 1.2)
        else:
            s2["cam"] = views[v]
        out_sc.append(s2)
    import avfx
    avfx.kiem_quy_dinh(cfg)
    vlen = avfx.ensure_voice(pdir, cfg)
    tms, t = [], 0.0
    for s in scenes:
        dd = max(BASE[s["type"]], vlen.get(s["id"], 0) + (1.8 if s["type"] == "outro" else 1.2))
        tms.append({"start": round(t, 3), "dur": round(dd, 3)})
        t += dd
    total = round(t, 3)
    if total > 75:
        print(f"  CẢNH BÁO: tập dài {total}s (> 75s), nên tách.")
    # camera keys: intro starts wide and lands on home, then each scene eases to its view and drifts in
    first = out_sc[0]["cam"]
    cams = [{"t": 0, "x": first["x"], "y": first["y"], "s": first["s"] * 0.55},
            {"t": tms[0]["dur"] * 0.7, "x": home[0], "y": home[1], "s": min(1.5, first["s"] * 2.2)}]
    for s, sc0, tm in zip(out_sc, scenes, tms):  # lúc giọng đọc tới từng [tên]
        if s.get("pins"):
            mt = avfx.mark_times(sc0, tm, vlen, pdir)
            for i, pn in enumerate(s["pins"]):
                pn["t"] = round(mt[i] - 0.12 if i < len(mt) else tm["start"] + 0.8 + i * 0.9, 3)
    for s, tm in zip(out_sc[1:], tms[1:]):
        c = s["cam"]
        if s.get("pins"):  # khung chứa mọi điểm, mỗi lần nhắc tên thì đẩy nhẹ về phía điểm đó
            cams.append({"t": round(tm["start"] + 0.7, 3), **c})
            last = tm["start"] + 0.7
            for pn in s["pins"]:
                tt = max(last + 0.35, pn["t"] + 0.45)
                if tt >= tm["start"] + tm["dur"] - 0.2:
                    break
                cams.append({"t": round(tt, 3), "x": c["x"] + (pn["p"][0] - c["x"]) * 0.3, "y": c["y"] + (pn["p"][1] - c["y"]) * 0.3, "s": c["s"] * 1.12})
                last = tt
            cams.append({"t": round(tm["start"] + tm["dur"], 3), "x": c["x"], "y": c["y"], "s": c["s"] * 1.02})
            continue
        cams.append({"t": round(tm["start"] + 1.2, 3), **c})
        if s.get("cam2"):  # giữ khung đầu một nhịp rồi lùi / tiến sang khung sau
            c2 = s["cam2"]
            cams.append({"t": round(tm["start"] + tm["dur"] * 0.45, 3), "x": c["x"], "y": c["y"], "s": c["s"] * 1.03})
            cams.append({"t": round(tm["start"] + tm["dur"] * 0.8, 3), **c2})
            cams.append({"t": round(tm["start"] + tm["dur"], 3), "x": c2["x"], "y": c2["y"], "s": c2["s"] * 1.02})
        else:
            cams.append({"t": round(tm["start"] + tm["dur"], 3), "x": c["x"], "y": c["y"], "s": c["s"] * 1.04})
    data = {"name": cfg["name"], "kicker": cfg["kicker"], "home": home, "back": back, "scenes": out_sc, "cams": cams, "lines": lines,
            "rings": [{"px": 1000 * per_m, "label": "1 KM"}, {"px": 3000 * per_m, "label": "3 KM"}] if cfg["tuyen"] == "song" else []}
    shutil.copytree(FONTS, os.path.join(pdir, "assets", "fonts"), dirs_exist_ok=True)
    open(os.path.join(pdir, "assets", "data.js"), "w", encoding="utf8").write("window.MAP_DATA = " + json.dumps(data, ensure_ascii=False) + ";\n")
    open(os.path.join(pdir, "assets", "timing.js"), "w").write("window.RE_TIMING = " + json.dumps({"scenes": tms, "total": total}) + ";\n")
    html = open(os.path.join(LIB, "map2d.html"), encoding="utf8").read().replace('data-duration="__DUR__"', f'data-duration="{total}"')
    html, ncap = avfx.assemble(pdir, cfg, scenes, tms, total, vlen, html, 1650 if cfg.get("tuyen") == "ha-tang" else 1000)  # ha-tang: dưới chữ nguồn, không đè nhãn trạng thái
    open(os.path.join(pdir, "index.html"), "w", encoding="utf8").write(html)
    hf = os.path.join(pdir, "hyperframes.json")
    if not os.path.exists(hf):
        json.dump({"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json", "paths": {"assets": "assets"}, "media": {"autoProxy": True}}, open(hf, "w"), indent=2)
    print(f"  {os.path.basename(pdir)}: {total}s · {len(scenes)} cảnh" + (f" · giọng {len(vlen)} câu · {ncap} phụ đề" if vlen else " · CHƯA CÓ GIỌNG (thêm \"vo\" cho từng cảnh)"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "plan":
        plan(a[1], a[2], a[3])
    elif a and a[0] == "make":
        make(a[1])
    else:
        print(__doc__)
