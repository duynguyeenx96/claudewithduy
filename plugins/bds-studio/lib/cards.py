#!/usr/bin/env python3
"""Video dạng thẻ (9:16, ~60s/tập) từ hồ sơ BĐS: hiện trạng, pháp lý, tài chính, so sánh giá.

  python3 -I cards.py plan <ho-so.json> <tuyen> <thu-muc-goc> [--tap <id>|all] [--target 60]
      → <thu-muc-goc>/<tuyen>-<tap>/scenes.json (mỗi tập 1 thư mục). Sửa tiêu đề / câu chữ trong scenes.json nếu cần.
  python3 -I cards.py make <thu-muc-tap> [--target 60]
      → index.html + assets (nền vệ tinh mờ, fonts, nhạc/giọng) cho HyperFrames
  python3 -I cards.py taps <tuyen>      # liệt kê các tập của một tuyến

Âm thanh trong scenes.json: "voice": {"dir": "assets/audio"} dùng vo_<id cảnh>.wav (cảnh dài ra theo câu đọc),
"music": {"source": "city-sunshine", "volume": 0.1}  (bài kèm gói hoặc đường dẫn file).
Không bịa số: cảnh nào thiếu dữ liệu thì bỏ, nguồn từng dòng hiện bằng chip (TRÊN SỔ / CĐT / SALE / MINH HOẠ…).
"""
import json, math, os, re, shutil, subprocess, sys

LIB = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.dirname(LIB)
SCRIPTS = os.path.join(PLUGIN, "skills", "vi-tri", "scripts")
sys.path.insert(0, LIB)
sys.path.insert(0, SCRIPTS)
from hoso import val, has, check, TUYEN  # noqa: E402

FONTS = os.path.join(PLUGIN, "skills", "vi-tri", "template", "assets", "fonts")
MUSIC = os.path.join(PLUGIN, "skills", "vi-tri", "assets", "music")

# ---------------- định dạng ----------------
def _num(x, dec):
    if not dec:
        return f"{round(x):,}".replace(",", ".")
    s = f"{x:,.{dec}f}".rstrip("0").rstrip(".")  # 7,877.8 -> 7.877,8
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def vnd(v):
    v = float(v)
    if abs(v) >= 1e9:
        return f"{_num(v / 1e9, 2)} tỷ"
    if abs(v) >= 1e6:
        return f"{_num(v / 1e6, 1)} triệu"
    return f"{_num(v, 0)} đ"


def m2(v):
    return f"{_num(float(v), 1)} m²"


def pct(v, dec=1):
    return f"{_num(float(v), dec)}%"


HUONG = {"bắc": 0, "đông bắc": 45, "đông": 90, "đông nam": 135, "nam": 180, "tây nam": 225, "tây": 270, "tây bắc": 315}


def src_line(d, paths, extra=None):
    names = {"so": "sổ", "cdt": "chủ đầu tư công bố", "sale": "sale cung cấp", "bao": "báo / nguồn công khai",
             "ban-do": "đo trên bản đồ", "minh-hoa": "số minh hoạ (không phải số thật)", "tinh": "tự tính"}
    seen = []
    for p in paths:
        s = val(d, p)[1]
        if s and names.get(s, s) not in seen:
            seen.append(names.get(s, s))
    if extra:
        seen.append(extra)
    return ("Nguồn: " + " · ".join(seen) + ".") if seen else ""


def row(d, path, label, st=None, fmt=None):
    v, s, note = val(d, path)
    if v is None:
        return None
    text = fmt(v) if fmt else ("Có" if v is True else "Không" if v is False else str(v))
    if note and len(note) <= 40:  # "ghi" dài là trích nguồn (tra-cuu), không đưa lên thẻ
        text += f" ({note})"
    return {"label": label, "value": text, "st": st(v) if st else "unk", "src": s}


def neg_ok(v):  # "không …" là tốt (quy hoạch, tranh chấp, thế chấp, ngập)
    s = str(v).strip().lower()
    return "ok" if s in ("false", "không") or s.startswith("không") else "warn"


def yes_ok(v):
    return "ok" if v is True or str(v).lower().startswith(("có", "true", "được")) else "warn"


def so_st(v):
    return {"so-hong": "ok", "so-do": "ok", "hdmb": "warn"}.get(v, "bad")


SO_TXT = {"so-hong": "Sổ hồng", "so-do": "Sổ đỏ", "hdmb": "Hợp đồng mua bán (chưa có sổ)", "vi-bang": "Vi bằng", "chua-co": "Chưa có giấy tờ"}

# ---------------- cảnh ----------------
def intro(d, kicker, title, sub=""):
    return {"type": "intro", "k": kicker, "title": title, "sub": sub or val(d, "ten")[0],
            "ad": val(d, "vi_tri.dia_chi")[0] or ""}


def outro(d, title, sub, src=""):
    return {"type": "outro", "title": title, "sub": sub, "cta": d.get("_cta", "ĐỂ LẠI BÌNH LUẬN ĐỂ ĐƯỢC TƯ VẤN"), "src": src}


def checklist(d, kicker, title, rows, paths, extra=None):
    rows = [r for r in rows if r]
    if not rows:
        return None
    return {"type": "checklist", "k": kicker, "title": title, "rows": rows, "src": src_line(d, paths, extra)}


def lot_scene(d):
    ng, dai = val(d, "hien_trang.ngang_m")[0], val(d, "hien_trang.dai_m")[0]
    if not (ng and dai):
        return None
    hinh = str(val(d, "hien_trang.hinh_dang")[0] or "").lower()
    hau = 1.18 if "nở" in hinh else 0.84 if "tóp" in hinh else 1
    huong = str(val(d, "hien_trang.huong")[0] or "").strip()
    duong = val(d, "hien_trang.duong_truoc_m")[0]
    mat = val(d, "hien_trang.mat_duong")[0]
    area = val(d, "hien_trang.dien_tich_m2")[0]
    lot = {"ngang": float(ng), "dai": float(dai), "hau": hau, "ngang_txt": f"{_num(float(ng), 1)} m", "dai_txt": f"{_num(float(dai), 1)} m",
           "area_txt": m2(area) if area else "", "duong": float(duong) if duong else 0,
           "road_txt": ("ĐƯỜNG " + f"{_num(float(duong), 1)} M" + (f" · {str(mat).upper()}" if mat else "")) if duong else "",
           "huong_deg": HUONG.get(huong.lower()), "huong_txt": f"MẶT TIỀN HƯỚNG {huong.upper()}" if huong else ""}
    if lot["huong_deg"] is None:
        lot["huong_deg"] = 180
    return {"type": "lot", "k": "MẶT BẰNG LÔ ĐẤT", "title": ["KÍCH THƯỚC", "THỰC TẾ"], "lot": lot,
            "src": src_line(d, ["hien_trang.ngang_m", "hien_trang.dai_m", "hien_trang.huong", "hien_trang.duong_truoc_m"],
                            "hình vẽ minh hoạ theo kích thước, không phải bản vẽ đo đạc")}


def loan(d):
    g = val(d, "gia.tong_vnd")[0]
    tl, ls, nam = val(d, "gia.vay.ty_le_pct")[0], val(d, "gia.vay.lai_suat_pct")[0], val(d, "gia.vay.nam")[0]
    if not (g and tl and ls and nam):
        return None
    L = g * tl / 100
    n = int(nam * 12)
    goc = L / n
    m1 = goc + L * ls / 100 / 12
    uu = val(d, "gia.vay.uu_dai_thang")[0]
    tn = val(d, "gia.vay.tha_noi_pct")[0]
    out = {"L": L, "m1": m1, "goc": goc, "n": n}
    if uu and tn:
        rem = L - goc * uu
        out.update(uu=uu, tn=tn, m2=goc + rem * tn / 100 / 12)
    return out


def fees(d):
    f = val(d, "gia.phi")[0] or []
    return [x for x in f if x.get("vnd")]


def price_m2(d):
    g, a = val(d, "gia.tong_vnd")[0], val(d, "hien_trang.dien_tich_m2")[0]
    return g / a if g and a else None


# ---------------- tập của từng tuyến ----------------
def _du_an_mode(d):
    return val(d, "loai")[0] in ("can-ho", "du-an") and not val(d, "gia.tong_vnd")[0]


def _list_src(xs):  # danh sách trần, mỗi mục tự ghi nguồn
    names = {"cdt": "chủ đầu tư công bố", "sale": "sale cung cấp", "bao": "báo / nguồn công khai"}
    seen = []
    for x in xs:
        n = names.get(x.get("nguon"), x.get("nguon"))
        if n and n not in seen:
            seen.append(n)
    return " · ".join(seen) + " · " if seen else ""


def tap_quy_mo_du_an(d):
    """Căn hộ dự án đang bán: số liệu quy mô theo văn bản (1/500, tài liệu CĐT). Không vẽ ranh giới, không dùng mặt bằng tầng/căn."""
    qm = str(val(d, "du_an.quy_mo")[0])
    can = re.search(r"([\d.]+)\s*căn", qm)
    tang = re.search(r"(\d+)\s*tầng", qm)
    dt, md = val(d, "du_an.dien_tich_dat_m2")[0], val(d, "du_an.mat_do_pct")[0]
    t1 = (f"{can.group(1)} CĂN" if can else "QUY MÔ")
    t2 = (f"{tang.group(1)} TẦNG" if tang else "DỰ ÁN")
    sc = [intro(d, "QUY MÔ DỰ ÁN", [t1, t2])]
    pills = [p for p in [{"v": m2(dt), "l": "Diện tích đất"} if dt else None, {"v": pct(md, 2), "l": "Mật độ xây dựng"} if md else None] if p]
    if can:
        rest = " · ".join(x.strip() for x in qm.split("·") if "căn" not in x)
        sc.append({"type": "big", "k": "QUY MÔ", "title": ["SỐ CĂN", "TOÀN DỰ ÁN"], "value": int(can.group(1).replace(".", "")), "dec": 0, "unit": "căn",
                   "label": rest, "pills": pills, "src": src_line(d, ["du_an.quy_mo", "du_an.dien_tich_dat_m2", "du_an.mat_do_pct"])})
    lc = val(d, "du_an.loai_can")[0] or []
    if lc:
        def dt_txt(v):  # "52–53 (thông thuỷ 46–47)" -> "52–53 m² · thông thuỷ 46–47 m²"
            v = str(v)
            m = re.match(r"\s*([^()]+?)\s*\(thông thu[ỷỹ]\s*([^)]+)\)", v)
            if m:
                return f"{m.group(1)} m² · thông thuỷ {m.group(2)} m²", m.group(2)
            return ", ".join(x + " m²" if x and x[-1] in "0123456789" else x for x in v.split(", ")), None
        all2 = all("2PN" in x.get("loai", "") or "sân vườn" in x.get("loai", "") for x in lc)
        groups = []  # gộp các mẫu liền nhau cùng diện tích thông thuỷ: ít dòng, không tràn khung
        for x in lc:
            txt, tt = dt_txt(x.get("dien_tich_m2", ""))
            name = re.sub(r"\s*\d+PN\s*\d+WC", "", x.get("loai", "")).strip() if all2 else x.get("loai", "")
            a = re.match(r"\s*([\d,]+)", str(x.get("dien_tich_m2", "")))
            if groups and tt and groups[-1]["tt"] == tt and name.startswith("Mẫu") and groups[-1]["names"][0].startswith("Mẫu"):
                groups[-1]["names"].append(name); groups[-1]["a"].append(a.group(1) if a else "")
            else:
                groups.append({"names": [name], "a": [a.group(1) if a else ""], "txt": txt, "tt": tt})
        rows = []
        for g in groups[:5]:
            if len(g["names"]) > 1:
                lab = "Mẫu " + ", ".join(n.replace("Mẫu ", "") for n in g["names"])
                val_ = f"{g['a'][0]}–{g['a'][-1]} m² · thông thuỷ {g['tt']} m²"
            else:
                lab, val_ = g["names"][0], g["txt"].replace(", sân vườn", " · sân vườn")
                if len(lab) > 24:  # "Căn sân vườn tầng 4 (A1–A3, D1, E1)" -> bỏ phần mã căn
                    lab = re.sub(r"\s*\([^)]*\)", "", lab)
            rows.append({"label": lab, "value": val_, "st": "ok", "src": "cdt"})
        sc.append(checklist(d, f"{len(lc)} LOẠI CĂN", ["CĂN 2 PHÒNG NGỦ", "NHIỀU DIỆN TÍCH"] if all2 else ["CÁC LOẠI", "CĂN HỘ"],
                            rows, [], _list_src(lc) + "diện tích tim tường và thông thuỷ"))
    ti = val(d, "du_an.tien_ich")[0] or []
    if ti:
        k = "TIỆN ÍCH NỘI KHU"
        rows = []
        for x in ti:
            t = x.get("ten", "")
            if re.match(r"^\d+ hạng mục", t):
                k = t.upper()
                continue
            m = re.match(r"^(.*?)[,\s]+([\d.,]+\s*m²)", t)
            rows.append({"label": m.group(1).strip(" ,") if m else "Nội khu", "value": m.group(2) if m else t, "st": "ok", "src": x.get("nguon", "cdt")})
        rows.sort(key=lambda r: r["label"] == "Nội khu")  # dòng có diện tích lên trước
        sc.append(checklist(d, k, ["SỐNG TRONG", "DỰ ÁN"], rows[:5], [], _list_src(ti).rstrip(" ·")))
    sc.append(outro(d, ["HẸN XEM", "DỰ ÁN"], "Thông số theo quy hoạch 1/500 và tài liệu chủ đầu tư"))
    return {"quy-mo": sc}


def tap_dau_tu_du_an(d):
    """Căn hộ dự án chưa có giá từng căn: đầu tư kể theo chính sách thuê lại của chủ đầu tư, không tính tỷ suất."""
    thue = val(d, "khai_thac.cho_thue")[0]
    note = val(d, "khai_thac.cho_thue")[2]
    m = re.search(r"(\d+)\s*tháng", " ".join(x.get("loai", "") for x in thue))
    thang = int(m.group(1)) if m else None
    hi = max(thue, key=lambda x: x["vnd_thang"])
    def ngan(x):  # "Chủ đầu tư cam kết thuê lại 24 tháng: căn dưới 54 m² tim tường" -> "Căn dưới 54 m² tim tường"
        t = x.get("loai", "").split(":")[-1].strip()
        return t[:1].upper() + t[1:]
    sc = [intro(d, "CHÍNH SÁCH THUÊ LẠI", ["THUÊ LẠI", f"{_num(hi['vnd_thang'] / 1e6, 1)} TRIỆU/THÁNG"])]
    sc.append({"type": "big", "k": "CHỦ ĐẦU TƯ THUÊ LẠI", "title": ["MỖI THÁNG", "NHẬN VỀ"], "value": round(hi["vnd_thang"] / 1e6, 1), "dec": 0, "unit": "triệu",
               "label": ngan(hi) + (f", trong {thang} tháng" if thang else ""), "src": src_line(d, ["khai_thac.cho_thue"]),
               "pills": [{"v": vnd(x["vnd_thang"]), "l": ngan(x)} for x in thue if x is not hi] + ([{"v": f"{thang} tháng", "l": "Thời gian cam kết"}] if thang else [])})
    if thang:
        sc.append({"type": "breakdown", "k": f"TỔNG {thang} THÁNG", "title": ["CỘNG DỒN", "TIỀN THUÊ"],
                   "items": [{"ten": ngan(x), "vnd": x["vnd_thang"] * thang, "txt": vnd(x["vnd_thang"] * thang)} for x in sorted(thue, key=lambda x: x["vnd_thang"])],
                   "total_label": "Thời gian cam kết", "total_txt": f"{thang} tháng", "src": src_line(d, ["khai_thac.cho_thue"], "tổng tự cộng")})
    ck = re.search(r"chiết khấu thêm ([\d,]+)%", note or "")
    rows = [{"label": ngan(x), "value": f"{vnd(x['vnd_thang'])}/tháng" + (f" × {thang} tháng" if thang else ""), "st": "ok", "src": "cdt"} for x in thue]
    if ck:
        rows.append({"label": "Không nhận thuê lại", "value": f"Chiết khấu thêm {ck.group(1)}%", "st": "ok", "src": "cdt"})
    sc.append(checklist(d, "HAI LỰA CHỌN", ["NHẬN THUÊ LẠI", "HAY CHIẾT KHẤU"], rows, ["khai_thac.cho_thue"]))
    sc.append(outro(d, ["CHỌN CÁCH", "HỢP MỤC TIÊU"], "Điều kiện chi tiết theo thông báo của chủ đầu tư"))
    return {"dau-tu": sc}


def tap_tong_quan(d):
    """Tập mở màn "dự án trong 1 phút": gom thông tin chính, kết nối, pháp lý và chính sách từ hồ sơ. Chỉ dùng số đã có nguồn."""
    sc = []
    qm = str(val(d, "du_an.quy_mo")[0] or "")
    can = re.search(r"([\d.]+)\s*căn", qm)
    bg = val(d, "du_an.ban_giao")[0]
    nam = re.search(r"20\d\d", _bg_phan(bg))
    sc.append(intro(d, "GIỚI THIỆU DỰ ÁN", [f"{can.group(1)} CĂN HỘ" if can else val(d, "ten")[0].upper(), f"BÀN GIAO {nam.group(0)}" if nam else "TỔNG QUAN"]))
    cdt = str(val(d, "du_an.chu_dau_tu")[0] or "")
    m1, m2_ = re.search(r"\(thuộc ([^)]+)\)", cdt), re.search(r"hợp tác ([^;,(]+(?:Co\.)?)", cdt)
    cdt_txt = (m1.group(1) if m1 else cdt.split(";")[0]) + (f", hợp tác {re.sub(r'\s*(Co\.?|Ltd\.?|,)+\s*$', '', m2_.group(1)).strip()}" if m2_ else "")
    lc = val(d, "du_an.loai_can")[0] or []
    nums = [float(x.replace(",", ".")) for c in lc for x in re.findall(r"\d+(?:,\d+)?", str(c.get("dien_tich_m2", "")).split("(")[0].split("sân vườn")[0])]
    pn = sorted({m for c in lc for m in re.findall(r"(\d)PN", c.get("loai", ""))})
    rows = [r for r in [
        {"label": "Chủ đầu tư", "value": cdt_txt, "st": "ok", "src": "cdt"} if cdt else None,
        {"label": "Vị trí", "value": val(d, "vi_tri.dia_chi")[0], "st": "ok", "src": "cdt"} if val(d, "vi_tri.dia_chi")[0] else None,
        {"label": "Quy mô", "value": " · ".join(x.strip() for x in qm.split("·") if "tầng" in x or "căn" in x), "st": "ok", "src": "cdt"} if qm else None,
        {"label": "Loại căn", "value": (f"{', '.join(pn)} phòng ngủ · " if pn else "") + (f"{_num(min(nums), 0)}–{_num(max(nums), 0)} m²" if nums else ""), "st": "ok", "src": "cdt"} if lc else None,
    ] if r]
    if rows:
        sc.append(checklist(d, "THÔNG TIN DỰ ÁN", ["DỰ ÁN", "TRONG 1 PHÚT"], rows, ["du_an.chu_dau_tu", "vi_tri.dia_chi", "du_an.quy_mo"]))
    kn = val(d, "vi_tri.ket_noi")[0] or []
    if kn:
        sc.append(checklist(d, "KẾT NỐI", ["ĐI ĐÂU", "CŨNG GẦN"],
                            [{"label": x["ten"], "value": f"{_num(x['km'], 1)} km", "st": "ok", "src": x.get("nguon", "ban-do")} for x in kn[:4]],
                            ["vi_tri.ket_noi"], "khoảng cách đường chim bay"))
    pt, thue = val(d, "gia.pttt")[0] or [], val(d, "khai_thac.cho_thue")[0] or []
    pl = [x for x in [("quy hoạch 1/500" if val(d, "du_an.qh_1500")[0] and not str(val(d, "du_an.qh_1500")[0]).lower().startswith("chưa") else ""),
                      ("miễn giấy phép xây dựng" if "miễn" in str(val(d, "du_an.gpxd")[0] or "").lower() else "đã có giấy phép xây dựng" if val(d, "du_an.gpxd")[0] and not str(val(d, "du_an.gpxd")[0]).lower().startswith("chưa") else "")] if x]
    ck = max((x.get("chiet_khau_pct") or 0 for x in pt), default=0)
    vay = max((x.get("vay_pct") or 0 for x in pt), default=0)
    m = re.search(r"(\d+)\s*tháng", " ".join(x.get("loai", "") for x in thue))
    rows2 = [r for r in [
        {"label": "Pháp lý", "value": "Đã có " + ", ".join(pl), "st": "ok", "src": "cdt"} if pl else None,
        {"label": "Bàn giao", "value": f"Dự kiến {_moc(bg)}", "st": "plan", "src": "cdt"} if bg else None,
        {"label": "Thanh toán", "value": f"{len(pt)} phương thức" + (f", chiết khấu tới {pct(ck, 1)}" if ck else ""), "st": "ok", "src": "cdt"} if pt else None,
        {"label": "Vay ngân hàng", "value": f"Tới {pct(vay, 0)}, chủ đầu tư hỗ trợ lãi", "st": "ok", "src": "cdt"} if vay else None,
        {"label": "Thuê lại", "value": f"Tới {vnd(max(x['vnd_thang'] for x in thue))}/tháng" + (f" trong {m.group(1)} tháng" if m else ""), "st": "ok", "src": "cdt"} if thue else None,
    ] if r]
    if rows2:
        sc.append(checklist(d, "PHÁP LÝ VÀ CHÍNH SÁCH", ["PHÁP LÝ VÀ", "CHÍNH SÁCH"], rows2,
                            ["du_an.qh_1500", "du_an.gpxd", "du_an.ban_giao", "gia.pttt", "khai_thac.cho_thue"]))
    sc.append(outro(d, ["XEM TỪNG PHẦN", "CHI TIẾT"], "Mỗi phần có video riêng: vị trí, tiện ích, pháp lý, tài chính"))
    taps = {"du-an": sc}
    td = val(d, "du_an.tap_doan")[0]
    if td:  # tập chủ đầu tư: tập đoàn là ai, đã làm gì, pháp nhân dự án
        src = src_line(d, ["du_an.tap_doan"])
        s2 = [intro(d, "CHỦ ĐẦU TƯ", [f"{td['so_du_an']} DỰ ÁN" if td.get("so_du_an") else td.get("ten", "").upper(),
                                     f"{td['co_so_n']} DỰ ÁN CÓ SỔ" if td.get("co_so_n") else "CHỦ ĐẦU TƯ"])]
        if td.get("san_pham"):
            s2.append({"type": "big", "k": td.get("ten", "TẬP ĐOÀN").upper(), "title": ["ĐÃ GIAO", "TỚI KHÁCH HÀNG"], "value": td["san_pham"], "dec": 0,
                       "unit": "sản phẩm", "label": f"Hơn {_num(td['san_pham'], 0)} sản phẩm bất động sản" + (f", qua {td['so_du_an']} dự án" if td.get("so_du_an") else ""),
                       "pills": [p for p in [{"v": str(td["so_du_an"]), "l": "Dự án"} if td.get("so_du_an") else None,
                                             {"v": str(td["co_so_n"]), "l": "Dự án đã có sổ"} if td.get("co_so_n") else None] if p], "src": src})
        cs = td.get("co_so") or []
        if cs:
            brand = td.get("ten", "").split()[-1] if td.get("ten") else ""
            short = [c[len(brand) + 1:] if brand and c.startswith(brand + " ") else c for c in cs]  # bỏ tên thương hiệu lặp: dòng ngắn, không tràn
            pairs = [short[i:i + 2] for i in range(0, min(len(short), 10), 2)]
            s2.append(checklist(d, f"{len(cs)} DỰ ÁN ĐÃ CÓ SỔ", ["ĐÃ BÀN GIAO,", "ĐÃ CÓ SỔ"],
                                [{"label": "Đã có sổ hồng", "value": " · ".join(p), "st": "ok", "src": "cdt"} for p in pairs], ["du_an.tap_doan"]))
        rows = [r for r in [
            {"label": "Chủ đầu tư", "value": td["phap_nhan"] + (f" (thuộc {td['ten']})" if td.get("ten") else ""), "st": "ok", "src": "cdt"} if td.get("phap_nhan") else None,
            {"label": "Đơn vị hợp tác", "value": td["hop_tac"], "st": "ok", "src": "cdt"} if td.get("hop_tac") else None,
            {"label": "Vốn đầu tư dự án", "value": f"Hơn {_num(td['von_vnd'] // 1e9, 0)} tỷ đồng", "st": "ok", "src": "cdt"} if td.get("von_vnd") else None,
            {"label": "Tên pháp lý", "value": td["ten_phap_ly"], "st": "ok", "src": "cdt"} if td.get("ten_phap_ly") else None,
        ] if r]
        if rows:
            s2.append(checklist(d, "PHÁP NHÂN DỰ ÁN", ["AI LÀM", val(d, "ten")[0].upper()], rows, ["du_an.tap_doan"]))
        slg = (td.get("slogan") or "").split()
        s2.append(outro(d, [" ".join(slg[:-2]).upper(), " ".join(slg[-2:]).upper()] if len(slg) > 3 else ["TÌM HIỂU", "CHỦ ĐẦU TƯ"],
                        "Thông tin theo bộ giới thiệu của chủ đầu tư"))
        taps["chu-dau-tu"] = s2
    return taps


def tap_hien_trang(d):
    if _du_an_mode(d) and val(d, "du_an.quy_mo")[0]:
        return tap_quy_mo_du_an(d)
    loai = val(d, "loai")[0]
    ph = [{"src": p if isinstance(p, str) else p["src"], "cap": "" if isinstance(p, str) else p.get("cap", "")}
          for p in (val(d, "hien_trang.anh")[0] or [])]
    area = val(d, "hien_trang.dien_tich_m2")[0]
    pills = [p for p in [
        {"v": f"{_num(float(val(d, 'hien_trang.ngang_m')[0]), 1)} × {_num(float(val(d, 'hien_trang.dai_m')[0]), 1)} m", "l": "Ngang × dài"} if has(d, "hien_trang.ngang_m") and has(d, "hien_trang.dai_m") else None,
        {"v": val(d, "hien_trang.huong")[0], "l": "Hướng"} if has(d, "hien_trang.huong") else None,
        {"v": val(d, "hien_trang.phong")[0], "l": "Phòng"} if has(d, "hien_trang.phong") else None,
        {"v": val(d, "hien_trang.tang")[0], "l": "Vị trí"} if has(d, "hien_trang.tang") else None] if p]
    big = {"type": "big", "k": "DIỆN TÍCH", "title": ["RỘNG", "BAO NHIÊU?"], "value": float(area), "unit": "m²",
           "label": val(d, "hien_trang.hinh_dang")[0] and f"Lô {val(d, 'hien_trang.hinh_dang')[0]}" or "", "pills": pills,
           "src": src_line(d, ["hien_trang.dien_tich_m2", "hien_trang.ngang_m", "hien_trang.huong"])}
    taps = {"tong-quan": [intro(d, "HIỆN TRẠNG THỰC TẾ", ["THỰC TẾ", "TRÔNG RA SAO?"]),
                          ({"type": "photos", "k": "ẢNH CHỤP THỰC TẾ", "items": ph[:4]} if ph else None),
                          lot_scene(d) if loai != "can-ho" else None, big,
                          outro(d, ["XEM TẬN NƠI", "TRƯỚC KHI CỌC"], "Hẹn sale dẫn đi xem thực tế")]}
    r1 = [row(d, "hien_trang.hien_trang", "Hiện trạng"), row(d, "hien_trang.dia_hinh", "Địa hình", lambda v: "ok" if "bằng" in str(v) else "warn"),
          row(d, "hien_trang.tang", "Tầng / block"), row(d, "hien_trang.phong", "Số phòng")]
    r2 = [row(d, "hien_trang.duong_truoc_m", "Đường trước nhà", lambda v: "ok" if float(v) >= 6 else "warn" if float(v) >= 4 else "bad", lambda v: f"{_num(float(v), 1)} m"),
          row(d, "hien_trang.mat_duong", "Mặt đường", lambda v: "ok" if str(v).lower() in ("nhựa", "bê tông") else "warn"),
          row(d, "hien_trang.dien_nuoc", "Điện, nước, thoát nước", lambda v: "ok"),
          row(d, "hien_trang.ngap", "Ngập mùa mưa", neg_ok)]
    taps["chi-tiet"] = [intro(d, "HIỆN TRẠNG CHI TIẾT", ["ĐIỆN, NƯỚC", "ĐƯỜNG, NGẬP?"]),
                        checklist(d, "HIỆN TRẠNG", ["ĐANG", "THẾ NÀO?"], r1, ["hien_trang.hien_trang", "hien_trang.dia_hinh", "hien_trang.tang"]),
                        checklist(d, "HẠ TẦNG TẠI CHỖ", ["ĐƯỜNG VÀ", "TIỆN ÍCH CƠ BẢN"], r2, ["hien_trang.duong_truoc_m", "hien_trang.mat_duong", "hien_trang.ngap"]),
                        outro(d, ["ĐO LẠI", "TẬN NƠI"], "Số đo và hiện trạng nên kiểm tận nơi khi đi xem")]
    return taps


TT_TXT = {"chua-xay": "Chưa khởi công", "dang-xay": "Đang thi công", "da-ban-giao": "Đã bàn giao"}


def _bg_phan(v):
    """Câu bàn giao hay kèm mốc khác ("Động thổ 24/01/2026, bàn giao dự kiến quý 4/2028"): chỉ lấy phần từ chữ "bàn giao"."""
    s = str(v or "")
    i = s.lower().rfind("bàn giao")
    return s[i:] if i > 0 else s


def _moc(v):
    """Tách mốc thời gian ngắn (quý IV/2028, tháng 3/2027, 2028) khỏi câu dài để đặt lên timeline."""
    m = re.search(r"(quý\s*[IVX1-4]+\s*/\s*\d{4}|tháng\s*\d{1,2}\s*/\s*\d{4}|\b20\d\d\b)", str(v), re.I)
    return (m.group(1)[0].upper() + m.group(1)[1:]) if m else str(v)


def _da_xay_xong(v):
    s = str(v).lower()
    return s.startswith("da-ban-giao") or "đã bàn giao" in s or "đã vào ở" in s


def tap_phap_ly_du_an(d):
    """Căn hộ dự án: chưa bàn giao thì kể lộ trình (1/500, giấy phép, HĐMB hay booking, bàn giao, ra sổ); đã ở thì nói sổ hồng."""
    tt = val(d, "du_an.tinh_trang")[0]
    st_txt = lambda v: TT_TXT.get(str(v).split()[0], v) if str(v).split() else v
    note = "Giấy tờ dự án theo văn bản nhà nước và tài liệu chủ đầu tư"
    if _da_xay_xong(tt):
        rows = [row(d, "du_an.tinh_trang", "Tình trạng", lambda v: "ok", st_txt),
                row(d, "du_an.ra_so", "Sổ hồng dự án", lambda v: "ok" if "đã" in str(v).lower() else "plan"),
                row(d, "phap_ly.so", "Sổ của căn này", so_st, lambda v: SO_TXT.get(v, v)),
                row(d, "phap_ly.thoi_han", "Thời hạn sở hữu", lambda v: "ok"),
                row(d, "phap_ly.the_chap", "Thế chấp ngân hàng", neg_ok),
                row(d, "phap_ly.chuyen_nhuong", "Sang tên", yes_ok),
                row(d, "phap_ly.thu_tuc", "Thủ tục và thời gian", lambda v: "unk")]
        ps = ["du_an.tinh_trang", "du_an.ra_so", "phap_ly.so", "phap_ly.thoi_han", "phap_ly.the_chap", "phap_ly.chuyen_nhuong", "phap_ly.thu_tuc"]
        return {"so-hong": [intro(d, "PHÁP LÝ CĂN HỘ", ["ĐÃ CÓ", "SỔ HỒNG CHƯA?"]),
                            checklist(d, "SỔ HỒNG", ["NHẬN NHÀ", "CÓ SỔ CHƯA?"], rows, ps),
                            outro(d, ["SỔ HỒNG", "SẴN SÀNG"], "Anh chị xem sổ gốc khi công chứng")]}
    ban = val(d, "du_an.giai_doan_ban")[0]
    rows = [row(d, "du_an.tinh_trang", "Tình trạng", lambda v: "plan" if not str(v).startswith("dang-xay") else "ok", st_txt),
            row(d, "du_an.qh_1500", "Quy hoạch 1/500", lambda v: "warn" if str(v).lower().startswith("chưa") else "ok"),
            row(d, "du_an.gpxd", "Giấy phép xây dựng", lambda v: "warn" if str(v).lower().startswith("chưa") else "ok"),
            row(d, "du_an.giai_doan_ban", "Hình thức mua", lambda v: "ok" if v == "hdmb" else "plan",
                lambda v: {"hdmb": "Ký hợp đồng mua bán", "booking": "Booking (thoả thuận đăng ký)"}.get(v, v)),
            row(d, "du_an.ngan_hang", "Ngân hàng bảo lãnh", lambda v: "ok")]
    items = [{"p": "Hiện tại", "t": "Booking giữ chỗ", "m": "thoả thuận đăng ký"}] if ban == "booking" else []
    if ban != "hdmb" and val(d, "du_an.ky_hdmb")[0]:
        items.append({"p": _moc(val(d, "du_an.ky_hdmb")[0]), "t": "Ký hợp đồng mua bán", "m": "dự kiến"})
    for path, lab in (("du_an.ban_giao", "Bàn giao nhà"), ("du_an.ra_so", "Ra sổ hồng")):
        v = val(d, path)[0]
        # ra sổ không có mốc cụ thể ("sau bàn giao") thì bỏ: dễ hiểu thành nhận nhà là có sổ ngay, thực tế có khi vài năm
        if path == "du_an.ra_so" and v and _moc(v) == str(v):
            continue
        if v:
            mo = _moc(_bg_phan(v) if path == "du_an.ban_giao" else v)
            items.append({"p": mo if mo != str(v) else ("Sau bàn giao" if "sau bàn giao" in str(v).lower() else "Dự kiến"), "t": lab,
                          "m": str(v) if mo == str(v) and "sau bàn giao" not in str(v).lower() else ("dự kiến" if "dự kiến" in str(v).lower() else "")})
    tl = {"type": "timeline", "k": "LỘ TRÌNH", "title": ["KÝ HỢP ĐỒNG,", "NHẬN NHÀ, RA SỔ" if any(i["t"] == "Ra sổ hồng" for i in items) else "NHẬN NHÀ"], "items": items,
          "src": src_line(d, ["du_an.ky_hdmb", "du_an.ban_giao", "du_an.ra_so"])} if items else None
    return {"lo-trinh": [intro(d, "PHÁP LÝ DỰ ÁN", ["PHÁP LÝ", "TỚI ĐÂU RỒI?"]),
                         checklist(d, "GIẤY TỜ DỰ ÁN", ["GIẤY TỜ", "ĐÃ CÓ"], rows,
                                   ["du_an.tinh_trang", "du_an.qh_1500", "du_an.gpxd", "du_an.giai_doan_ban", "du_an.ngan_hang"]),
                         tl, outro(d, ["MUA TỪ ĐẦU", "GIÁ ĐẦU"], note)]}


def tap_phap_ly(d):
    if val(d, "loai")[0] in ("can-ho", "du-an"):
        return tap_phap_ly_du_an(d)
    # nhà đất: sổ hồng như thế nào
    r1 = [row(d, "phap_ly.so", "Loại giấy tờ", so_st, lambda v: SO_TXT.get(v, v)),
          row(d, "phap_ly.so_rieng", "Sổ riêng / sổ chung", lambda v: "ok" if v is True else "warn", lambda v: "Sổ riêng" if v is True else "Sổ chung"),
          row(d, "phap_ly.loai_dat", "Loại đất", lambda v: "ok" if any(k in str(v).upper() for k in ("ODT", "ONT", "ĐẤT Ở", "Ở ")) else "warn"),
          row(d, "phap_ly.thoi_han", "Thời hạn sử dụng", lambda v: "ok" if "lâu dài" in str(v).lower() else "warn")]
    a_so, a_tt = val(d, "phap_ly.dien_tich_so_m2")[0], val(d, "hien_trang.dien_tich_m2")[0]
    big = None
    if a_so:
        pills = [{"v": m2(a_tt), "l": "Diện tích thực tế"}] if a_tt and abs(a_tt - a_so) > 0.05 else []
        big = {"type": "big", "k": "DIỆN TÍCH TRÊN SỔ", "title": ["CÔNG NHẬN", "BAO NHIÊU?"], "value": float(a_so), "unit": "m²",
               "label": "Diện tích được công nhận trên giấy chứng nhận", "pills": pills,
               "src": src_line(d, ["phap_ly.dien_tich_so_m2", "hien_trang.dien_tich_m2"])}
    r2 = [row(d, "phap_ly.duoc_xay", "Được phép xây dựng", yes_ok), row(d, "phap_ly.quy_hoach", "Quy hoạch", neg_ok),
          row(d, "phap_ly.the_chap", "Thế chấp ngân hàng", neg_ok), row(d, "phap_ly.chuyen_nhuong", "Chuyển nhượng, sang tên", yes_ok),
          row(d, "phap_ly.tach_thua", "Tách thửa", yes_ok), row(d, "phap_ly.thu_tuc", "Thủ tục và thời gian", lambda v: "unk")]
    note = "Anh chị xem sổ gốc khi công chứng"
    return {
        "giay-to": [intro(d, "PHÁP LÝ · SỔ HỒNG", ["SỔ HỒNG", "THẾ NÀO?"]),
                    checklist(d, "GIẤY CHỨNG NHẬN", ["GIẤY TỜ", "ĐANG CÓ"], r1, ["phap_ly.so", "phap_ly.so_rieng", "phap_ly.loai_dat", "phap_ly.thoi_han"]),
                    big, outro(d, ["SỔ RÕ RÀNG", "MUA YÊN TÂM"], note)],
        "sang-ten": [intro(d, "PHÁP LÝ · SANG TÊN", ["MUA XONG", "SANG TÊN NGAY?"]),
                     checklist(d, "XÂY DỰNG VÀ SANG TÊN", ["XÂY ĐƯỢC,", "SANG TÊN ĐƯỢC"], r2,
                               ["phap_ly.duoc_xay", "phap_ly.quy_hoach", "phap_ly.the_chap", "phap_ly.chuyen_nhuong", "phap_ly.thu_tuc"]),
                     outro(d, ["THỦ TỤC", "NHANH GỌN"], note)],
    }


def _ma(x):  # "PTTT 01" -> "Phương thức 1": khách không quen chữ viết tắt
    m = re.match(r"PTTT\s*0*(\d+)", str(x.get("ma", "")))
    return f"Phương thức {m.group(1)}" if m else x.get("ma", "")


def _mas(xs):
    ms = [_ma(x) for x in xs]
    return "Phương thức " + ", ".join(m.split()[-1] for m in ms) if all(m.startswith("Phương thức") for m in ms) else ", ".join(ms)


def _ck(v):
    return pct(v, 2) if v else ""


def tap_tai_chinh_du_an(d):
    """Căn hộ dự án: chưa có giá từng căn, kể theo phương thức thanh toán (PTTT) chủ đầu tư ban hành.
    Lãi suất sau thời gian hỗ trợ và số năm vay để sale tư vấn riêng, video không tính trả góp."""
    pt = val(d, "gia.pttt")[0]
    src = src_line(d, ["gia.pttt"])
    std = next((x for x in pt if not x.get("chiet_khau_pct")), pt[0])
    vays = [x for x in pt if x.get("vay_pct")]
    ck = max(pt, key=lambda x: x.get("chiet_khau_pct") or 0)
    ck_khac = sorted({x["chiet_khau_pct"] for x in pt if x.get("chiet_khau_pct") and x is not ck})
    rows = [{"label": _ma(x), "value": x.get("tom_tat") or x.get("ten", ""), "st": "ok", "src": "cdt"} for x in pt]

    def tl_items(x):
        acc, out = 0, []
        for o in x["dot"]:
            acc += o["pct"]
            t, _, m = o["dot"].partition(", ")
            out.append({"p": pct(o["pct"], 0), "t": t, "m": (m + " · " if m else "") + f"luỹ tiến {pct(acc, 0)}"})
        return out

    taps = {}
    sc = [intro(d, "PHƯƠNG THỨC THANH TOÁN", [f"{len(pt)} CÁCH ĐÓNG", f"CHIẾT KHẤU {_ck(ck['chiet_khau_pct']).upper()}"])]
    if ck.get("chiet_khau_pct"):
        sc.append({"type": "big", "k": "CHIẾT KHẤU CAO NHẤT", "title": ["TRẢ THEO", "TIẾN ĐỘ"], "value": ck["chiet_khau_pct"], "dec": 1, "unit": "%",
                   "label": f"{ck.get('ten', '')} ({_ma(ck)})", "src": src,
                   "pills": [{"v": f"{len(ck['dot'])} đợt", "l": _ma(ck)}] +
                            [{"v": _ck(c), "l": _mas([x for x in pt if x.get("chiet_khau_pct") == c])} for c in ck_khac]})
    sc.append(checklist(d, f"{len(pt)} PHƯƠNG THỨC", ["CHỌN CÁCH", "HỢP VỚI MÌNH"], rows, ["gia.pttt"]))
    sc.append({"type": "timeline", "k": f"{_ma(std).upper()} · {len(std['dot'])} ĐỢT", "title": ["LỊCH ĐÓNG", "BẢN CHUẨN"], "items": tl_items(std), "src": src})
    sc.append(outro(d, ["NHẬN LỊCH", "THEO CĂN"], "Số tiền từng đợt tính theo giá căn anh chị chọn"))
    taps["thanh-toan"] = sc
    if vays:
        tl = val(d, "gia.vay.ty_le_pct")[0] or max(x["vay_pct"] for x in vays)
        nh = val(d, "gia.vay.ngan_hang")[0]
        def von_ky(x):  # đóng trước đợt giải ngân đầu tiên
            acc = 0
            for o in x["dot"]:
                if o.get("vay"):
                    break
                acc += o["pct"]
            return acc
        vk = sorted({von_ky(x) for x in vays})
        sv = [intro(d, "VAY NGÂN HÀNG", [f"VAY {pct(tl, 0)}", "HỖ TRỢ LÃI"]),
              {"type": "big", "k": "KHOẢN VAY", "title": ["NGÂN HÀNG", "GIẢI NGÂN"], "value": tl, "dec": 0, "unit": "%",
               "label": "Giá trị căn, thế chấp bằng chính căn hộ", "src": src_line(d, ["gia.vay.ty_le_pct", "gia.vay.ngan_hang"]),
               "pills": ([{"v": nh, "l": "Ngân hàng"}] if nh else []) + [{"v": f"{len(vays)} cách", "l": "Phương thức có vay"}]},
              checklist(d, "CHÍNH SÁCH LÃI", ["CHỦ ĐẦU TƯ", "HỖ TRỢ LÃI"],
                        [{"label": _ma(x), "value": x.get("tom_tat") or x.get("ten", ""), "st": "ok", "src": "cdt"} for x in vays], ["gia.pttt", "gia.vay.ho_tro"]),
              {"type": "big", "k": "ĐÓNG TRƯỚC KHI VAY", "title": ["VỐN", "BAN ĐẦU"], "value": vk[0], "dec": 0, "unit": "%",
               "label": "Đóng trước khi ngân hàng giải ngân đợt đầu", "src": src,
               "pills": [{"v": pct(v, 0), "l": _mas([x for x in vays if von_ky(x) == v])} for v in vk]},
              outro(d, ["LÃI SAU ƯU ĐÃI", "TƯ VẤN RIÊNG"], "Lãi suất sau thời gian hỗ trợ tuỳ ngân hàng và hồ sơ từng người")]
        taps["vay"] = sv
    return taps


def tap_tai_chinh(d):
    if val(d, "loai")[0] in ("can-ho", "du-an") and not val(d, "gia.tong_vnd")[0] and val(d, "gia.pttt")[0]:
        return tap_tai_chinh_du_an(d)
    g = val(d, "gia.tong_vnd")[0]
    pm = price_m2(d)
    gom = val(d, "gia.gom_thue_phi")[0]
    pills = [{"v": vnd(pm) + "/m²", "l": "Đơn giá"}]
    if gom is not None:
        pills.append({"v": "Đã gồm" if gom else "Chưa gồm", "l": "Thuế, phí"})
    big_gia = {"type": "big", "k": "GIÁ BÁN", "title": ["GIÁ", "BAO NHIÊU?"], "value": round(g / 1e9, 2), "dec": 2, "unit": "tỷ",
               "label": f"Diện tích {m2(val(d, 'hien_trang.dien_tich_m2')[0])}", "pills": pills, "src": src_line(d, ["gia.tong_vnd", "gia.gom_thue_phi"])}
    fs = fees(d)
    tot = g + sum(f["vnd"] for f in fs)
    bd = {"type": "breakdown", "k": "TỔNG CHI PHÍ", "title": ["GIÁ + PHÍ", "THỰC TẾ TRẢ"],
          "items": [{"ten": "Giá bán", "vnd": g, "txt": vnd(g)}] + [{"ten": f["ten"], "vnd": f["vnd"], "txt": vnd(f["vnd"])} for f in fs],
          "total_label": "Tổng chi phí dự kiến", "total_txt": vnd(tot), "src": src_line(d, ["gia.tong_vnd", "gia.phi"])} if fs else None
    taps = {"gia": [intro(d, "GIÁ VÀ CHI PHÍ", ["TỔNG CỘNG", "HẾT BAO NHIÊU?"]), big_gia, bd,
                    outro(d, ["NHẬN BẢNG", "TÍNH CHI TIẾT"], "Chi phí thực tế tuỳ hồ sơ từng người")]}
    ln = loan(d)
    if ln:
        von = g - ln["L"] + sum(f["vnd"] for f in fs)
        lsrc = src_line(d, ["gia.vay.ty_le_pct", "gia.vay.lai_suat_pct", "gia.vay.nam"], "tiền trả tháng tự tính theo dư nợ giảm dần")
        pills2 = [{"v": vnd(ln["L"]), "l": f"Vay {pct(val(d, 'gia.vay.ty_le_pct')[0], 0)}"},
                  {"v": pct(val(d, "gia.vay.lai_suat_pct")[0]) + "/năm", "l": f"Lãi ưu đãi {val(d, 'gia.vay.uu_dai_thang')[0] or ''} tháng".replace("  ", " ").strip()},
                  {"v": f"{val(d, 'gia.vay.nam')[0]} năm", "l": "Thời gian vay"}]
        bv = {"type": "big", "k": "VỐN TỰ CÓ", "title": ["CẦN CHUẨN BỊ", "BAN ĐẦU"], "value": round(von / 1e9, 2), "dec": 2, "unit": "tỷ",
              "label": "Giá bán − khoản vay + các loại phí", "pills": pills2, "src": lsrc}
        items = [{"ten": "Gốc mỗi tháng", "vnd": ln["goc"], "txt": vnd(ln["goc"])},
                 {"ten": "Lãi tháng đầu", "vnd": ln["m1"] - ln["goc"], "txt": vnd(ln["m1"] - ln["goc"])}]
        tr = {"type": "breakdown", "k": "TRẢ HẰNG THÁNG", "title": ["MỖI THÁNG", "TRẢ BAO NHIÊU?"], "items": items,
              "total_label": "Tháng đầu tiên", "total_txt": "~" + vnd(ln["m1"]), "src": lsrc}
        if ln.get("m2"):
            tr["items"].append({"ten": f"Từ tháng {ln['uu'] + 1} (thả nổi {pct(ln['tn'])})", "vnd": 0, "txt": "~" + vnd(ln["m2"])})
        taps["vay"] = [intro(d, "VAY NGÂN HÀNG", ["VỐN BAO NHIÊU", "THÌ MUA ĐƯỢC?"]), bv, tr,
                       outro(d, ["TÍNH THỬ", "THEO LƯƠNG BẠN"], "Lãi thả nổi thực tế tuỳ ngân hàng từng thời điểm")]
    tt = val(d, "gia.thanh_toan")[0]
    if tt:
        acc, items = 0, []
        for x in tt:
            acc += x.get("pct", 0)
            items.append({"p": pct(x["pct"], 0), "t": x.get("dot", ""), "m": (x.get("moc", "") + (f" · ~{vnd(g * x['pct'] / 100)}" if x.get("pct") else "")).strip(" ·")})
        taps["thanh-toan"] = [intro(d, "TIẾN ĐỘ THANH TOÁN", ["TRẢ THEO", "TỪNG ĐỢT"]),
                              {"type": "timeline", "k": f"{len(tt)} ĐỢT · TỔNG {pct(acc, 0)}", "title": ["LỊCH", "THANH TOÁN"], "items": items,
                               "src": src_line(d, ["gia.thanh_toan", "gia.tong_vnd"])},
                              outro(d, ["HỎI KỸ", "LỊCH TRẢ TIỀN"], "Lịch thanh toán có thể đổi theo thoả thuận hoặc đợt mở bán")]
    return taps


def tap_so_sanh(d):
    if _du_an_mode(d) and val(d, "khai_thac.cho_thue")[0] and not val(d, "dau_tu.so_sanh")[0]:
        return tap_dau_tu_du_an(d)
    pm = price_m2(d)
    comps = val(d, "dau_tu.so_sanh")[0]
    mb = val(d, "dau_tu.mat_bang_m2_vnd")[0]
    avg = sum(c["gia_m2_vnd"] for c in comps) / len(comps)
    diff = (pm / avg - 1) * 100
    items = [{"ten": "Căn này", "v": pm, "txt": vnd(pm) + "/m²", "me": True}] + \
            [{"ten": c["ten"], "v": c["gia_m2_vnd"], "txt": vnd(c["gia_m2_vnd"]) + "/m²"} for c in comps]
    verdict = (f"Cao hơn trung bình {abs(round(diff))}%" if diff > 3 else f"Thấp hơn trung bình {abs(round(diff))}%" if diff < -3 else "Ngang mặt bằng các căn so sánh")
    srcs = "; ".join(sorted({c.get("nguon", "") for c in comps if c.get("nguon")}))
    bars = {"type": "bars", "k": f"GIÁ/M² · {len(comps)} CĂN TƯƠNG TỰ", "title": ["ĐẮT", "HAY RẺ?"], "items": items,
            "avg": mb or avg, "avg_label": "MẶT BẰNG" if mb else "TRUNG BÌNH", "verdict": verdict,
            "src": src_line(d, ["gia.tong_vnd", "dau_tu.so_sanh"], srcs or None)}
    taps = {"gia-khu-vuc": [intro(d, "SO SÁNH GIÁ", ["GIÁ NÀY", "ĐẮT HAY RẺ?"]), bars,
                            {"type": "big", "k": "CHÊNH LỆCH", "title": ["SO VỚI", "KHU VỰC"], "value": round(diff, 1), "dec": 1, "unit": "%",
                             "label": f"Giá/m² so với trung bình {len(comps)} căn tương tự", "pills": [{"v": vnd(pm), "l": "Căn này / m²"}, {"v": vnd(avg), "l": "Trung bình / m²"}],
                             "src": src_line(d, ["dau_tu.so_sanh"], "chênh lệch tự tính")},
                            outro(d, ["TỰ SO", "THÊM NỮA"], "Đối chiếu thêm tin giao dịch thực tế quanh khu")]}
    thue = val(d, "khai_thac.cho_thue")[0]
    g = val(d, "gia.tong_vnd")[0]
    sc = [intro(d, "PHÂN TÍCH ĐẦU TƯ", ["CHO THUÊ", "LỜI BAO NHIÊU?"])]
    if thue:
        rent = thue[0]["vnd_thang"] * 12
        hold = val(d, "dau_tu.chi_phi_nam_giu_nam_vnd")[0] or 0
        gross = rent / g * 100
        net = (rent - hold) / g * 100
        sc.append({"type": "big", "k": "TỶ SUẤT CHO THUÊ", "title": ["MỖI NĂM", "THU VỀ"], "value": round(gross, 1), "dec": 1, "unit": "%/năm",
                   "label": f"Thuê {vnd(thue[0]['vnd_thang'])}/tháng ({thue[0].get('loai', '')})".replace(" ()", ""),
                   "pills": ([{"v": pct(net) + "/năm", "l": "Sau chi phí nắm giữ"}] if hold else []) + [{"v": vnd(rent), "l": "Tiền thuê / năm"}],
                   "src": src_line(d, ["khai_thac.cho_thue", "dau_tu.chi_phi_nam_giu_nam_vnd"], "tỷ suất tự tính, chưa trừ thuế")})
        if hold:
            sc.append({"type": "breakdown", "k": "THU – CHI MỘT NĂM", "title": ["CÒN LẠI", "BAO NHIÊU?"],
                       "items": [{"ten": "Tiền thuê", "vnd": rent, "txt": vnd(rent)}, {"ten": "Chi phí nắm giữ", "vnd": hold, "txt": "−" + vnd(hold)}],
                       "total_label": "Còn lại mỗi năm", "total_txt": vnd(rent - hold), "src": src_line(d, ["khai_thac.cho_thue", "dau_tu.chi_phi_nam_giu_nam_vnd"])})
    hist = val(d, "dau_tu.lich_su_gia")[0]
    if hist and len(hist) >= 2:
        ch = (hist[-1]["gia_m2_vnd"] / hist[0]["gia_m2_vnd"] - 1) * 100
        sc.append({"type": "history", "k": "LỊCH SỬ GIÁ/M²", "title": ["GIÁ ĐÃ", "ĐI THẾ NÀO?"],
                   "items": [{"ky": h["ky"], "v": h["gia_m2_vnd"], "txt": vnd(h["gia_m2_vnd"])} for h in hist],
                   "verdict": f"{'+' if ch >= 0 else ''}{round(ch)}% từ {hist[0]['ky']} đến {hist[-1]['ky']}. Giá quá khứ không bảo đảm tương lai.",
                   "src": src_line(d, ["dau_tu.lich_su_gia"], "; ".join(sorted({h.get('nguon', '') for h in hist if h.get('nguon')})) or None)})
    tk = row(d, "dau_tu.thanh_khoan", "Thanh khoản", lambda v: "unk")
    if tk:
        sc.append(checklist(d, "THANH KHOẢN", ["BÁN LẠI", "CÓ DỄ?"], [tk], ["dau_tu.thanh_khoan"]))
    if len(sc) > 1:
        sc.append(outro(d, ["CÂN NHẮC", "THEO MỤC TIÊU"], "Số liệu để tham khảo, không phải cam kết lợi nhuận"))
        taps["dau-tu"] = sc
    return taps


BUILDERS = {"tong-quan": tap_tong_quan, "hien-trang": tap_hien_trang, "phap-ly": tap_phap_ly, "tai-chinh": tap_tai_chinh, "so-sanh": tap_so_sanh}
TAP_KICKER = {("tong-quan", "du-an"): "Giới thiệu dự án", ("tong-quan", "chu-dau-tu"): "Chủ đầu tư", ("hien-trang", "quy-mo"): "Quy mô dự án", ("so-sanh", "dau-tu"): "Đầu tư"}
TAP_NAMES = {"tong-quan": {"du-an": "Dự án trong 1 phút: chủ đầu tư, vị trí, quy mô, loại căn, kết nối, pháp lý, chính sách",
                           "chu-dau-tu": "Chủ đầu tư: tập đoàn, số dự án, dự án đã có sổ, pháp nhân dự án (cần du_an.tap_doan)"}, "hien-trang": {"quy-mo": "Căn hộ dự án đang bán: số căn, số tầng, loại căn, tiện ích nội khu", "tong-quan": "Tổng quan: ảnh, mặt bằng, diện tích", "chi-tiet": "Chi tiết: hiện trạng, đường, điện nước, ngập"},
             "phap-ly": {"lo-trinh": "Căn hộ dự án chưa bàn giao: 1/500, giấy phép, HĐMB hay booking, bàn giao, ra sổ",
                         "so-hong": "Căn hộ đã bàn giao: sổ hồng dự án, sổ của căn, sang tên",
                         "giay-to": "Nhà đất: loại sổ, loại đất, thời hạn, diện tích trên sổ",
                         "sang-ten": "Nhà đất: được xây, quy hoạch, thế chấp, sang tên"},
             "tai-chinh": {"gia": "Giá bán và tổng chi phí", "vay": "Vốn tự có và tiền trả hằng tháng (căn hộ dự án: % vay, chính sách hỗ trợ lãi, vốn ban đầu)",
                           "thanh-toan": "Tiến độ thanh toán (căn hộ dự án: so các phương thức thanh toán của chủ đầu tư)"},
             "so-sanh": {"gia-khu-vuc": "So với giá khu vực", "dau-tu": "Cho thuê, lịch sử giá, thanh khoản"}}

# ---------------- thời lượng ----------------
BASE = {"intro": 4.5, "outro": 6.0, "big": 5.5, "lot": 7.0, "history": 6.5}


def base_dur(s):
    t = s["type"]
    if t in BASE:
        return BASE[t]
    n = len(s.get("rows") or s.get("items") or [])
    return {"checklist": 2.0 + 1.3 * n, "breakdown": 2.2 + 1.0 * n, "bars": 2.8 + 0.9 * n, "timeline": 2.0 + 1.1 * n, "photos": 3.2 * n}[t]


def timing(scenes, target, vlen):
    durs = [base_dur(s) for s in scenes]
    if not vlen:
        mid = [i for i, s in enumerate(scenes) if s["type"] not in ("intro", "outro")]
        cur = sum(durs)
        if cur < target and mid:
            k = min(1.8, 1 + (target - cur) / sum(durs[i] for i in mid))
            for i in mid:
                durs[i] *= k
    for i, s in enumerate(scenes):
        if s["id"] in vlen:
            durs[i] = max(durs[i], vlen[s["id"]] + (1.8 if s["type"] == "outro" else 1.2))
    out, t = [], 0.0
    for s, dd in zip(scenes, durs):
        out.append({"start": round(t, 3), "dur": round(dd, 3)})
        t += dd
    for s, tm in zip(scenes, out):  # nhịp hiện từng dòng theo thời lượng cảnh
        n = len(s.get("rows") or s.get("items") or [])
        if n:
            s["step"] = round(min(1.6, max(0.35, (tm["dur"] - 2.2) / n)), 2)
        if s["type"] == "photos":
            s["per"] = round(tm["dur"] / max(1, n), 2)
    return out, round(t, 3)


def probe(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                                capture_output=True, text=True).stdout.strip())


# ---------------- lệnh ----------------
def _hero(hoso_path, p):
    """Ảnh phối cảnh ghi tương đối theo thư mục hồ sơ (vd anh/phoi-canh.jpg) → đường dẫn tuyệt đối cho tập."""
    if not p or os.path.isabs(p):
        return p
    q = os.path.join(os.path.dirname(os.path.abspath(hoso_path)), p)
    return q if os.path.exists(q) else p


def plan(hoso_path, tuyen, root, tap="all"):
    d = json.load(open(hoso_path, encoding="utf8"))
    must, nice = check(d, tuyen)
    if must:
        sys.exit(f"Thiếu dữ liệu bắt buộc cho tuyến {tuyen}: {', '.join(must)} (chạy hoso.py ask)")
    if tuyen not in BUILDERS:
        raise SystemExit(f"Tuyến không có: {tuyen}. Chọn: {', '.join(BUILDERS)}")
    taps = BUILDERS[tuyen](d)
    if tap != "all":
        taps = {tap: taps[tap]} if tap in taps else sys.exit(f"Không dựng được tập {tap} (thiếu dữ liệu). Có: {', '.join(taps)}")
    demo = any(val(d, p)[1] == "minh-hoa" for p in _leaves(d))
    made = []
    for tid, scenes in taps.items():
        scenes = [s for s in scenes if s]
        if len([s for s in scenes if s["type"] not in ("intro", "outro")]) == 0:
            print(f"  bỏ tập {tid}: không còn cảnh nội dung nào")
            continue
        for i, s in enumerate(scenes):
            s["id"] = f"s{i}"
        import avfx
        avfx.add_drafts(scenes, val(d, "ten")[0])
        pdir = os.path.join(root, f"{tuyen}-{tid}")
        os.makedirs(pdir, exist_ok=True)
        out = {"tuyen": tuyen, "tap": tid, "name": val(d, "ten")[0], "kicker": TAP_KICKER.get((tuyen, tid), TUYEN[tuyen]),
               "center": val(d, "vi_tri.center")[0], "demo": demo, "loai": val(d, "loai")[0],
               **({"theme": "giay", "hero": _hero(hoso_path, val(d, "phoi_canh")[0]), "ticker": ticker(d)} if tuyen in GIAY or (tuyen, tid) in TAP_KICKER else {}), "scenes": scenes, "music": {"source": "inspiration", "volume": 0.12}}
        if d.get("quy_dinh"):  # quy định truyền thông của chủ đầu tư, make kiểm trước khi đọc giọng
            out["quy_dinh"] = d["quy_dinh"]
        p = os.path.join(pdir, "scenes.json")
        if os.path.exists(p):
            old = json.load(open(p, encoding="utf8"))
            olds = {o["id"]: o for o in old.get("scenes", [])}
            for sc_ in out["scenes"]:  # giữ lời thoại đã sửa tay khi lên tập lại
                o = olds.get(sc_["id"])
                if o and o.get("type") == sc_["type"] and o.get("vo") and not o.get("vo_nhap"):
                    sc_["vo"] = o["vo"]; sc_.pop("vo_nhap", None)
                    if sc_["type"] in ("intro", "outro"):  # tiêu đề hook / kết đã viết tay theo CHUNG.md: giữ
                        for k in ("title", "k", "sub"):
                            if k in o:
                                sc_[k] = o[k]
            for k in ("voice", "music", "voice_name", "vo_lines", "hero", "ticker", "theme"):
                if k in old:
                    out[k] = old[k]
        json.dump(out, open(p, "w", encoding="utf8"), ensure_ascii=False, indent=2)
        made.append(pdir)
        print(f"  {tuyen}-{tid}: {len(scenes)} cảnh → {p}")
    return made


def _leaves(d, pre=""):
    for k, v in d.items():
        p = f"{pre}{k}"
        if isinstance(v, dict) and "v" not in v:
            yield from _leaves(v, p + ".")
        else:
            yield p


GIAY = {"phap-ly", "tai-chinh"}  # tuyến dùng nền sáng + ảnh phối cảnh nhỏ, không ảnh vệ tinh


def ticker(d):
    """Băng chữ chạy: vài dữ kiện ngắn của BĐS lấy từ hồ sơ."""
    out = [val(d, "ten")[0]]
    dt = val(d, "hien_trang.dien_tich_m2")[0]
    if dt:
        out.append(f"{dt:g} m²".replace(".", ","))
    for p in ("hien_trang.phong", "hien_trang.huong"):
        v = val(d, p)[0]
        if v:
            out.append(("Hướng " if p.endswith("huong") else "") + str(v))
    so = val(d, "phap_ly.so")[0]
    if so:
        out.append({"so-hong": "Sổ hồng", "so-do": "Sổ đỏ", "hdmb": "Hợp đồng mua bán", "vi-bang": "Vi bằng"}.get(so, "Chưa có sổ")
                   + (" riêng" if val(d, "phap_ly.so_rieng")[0] is True and so in ("so-hong", "so-do") else ""))
    g = val(d, "gia.tong_vnd")[0]
    if g:
        out.append(f"Giá {g / 1e9:.2f}".rstrip("0").rstrip(".").replace(".", ",") + " tỷ")
    dc = val(d, "vi_tri.dia_chi")[0]
    if dc:
        out.append(str(dc))
    return [str(x) for x in out if x]


def bg_tiles(pdir, center):
    dst = os.path.join(pdir, "assets", "bg.jpg")
    if os.path.exists(dst) or not center:
        return os.path.exists(dst)
    from build_data import Frame, mosaic
    from PIL import Image
    cache = os.path.join(os.path.dirname(pdir), ".tilecache")
    tmp = os.path.join(pdir, "assets", "_bg")
    os.makedirs(cache, exist_ok=True)
    os.makedirs(tmp, exist_ok=True)
    try:
        mosaic("bg", center[0], center[1], 17, 3, 5, tmp, Frame(*center), cache)
    except Exception as e:  # nền vệ tinh là phụ, mất mạng thì dùng nền màu
        print("  không tải được nền vệ tinh:", e)
        return False
    im = Image.open(os.path.join(tmp, "bg.jpg"))
    w, h = im.size
    from build_data import px
    X, Y = px(center[0], center[1], 17)
    hx, hy = X - (int(X // 256) - 3) * 256, Y - (int(Y // 256) - 5) * 256  # BĐS trong ảnh ghép
    th = int(min(hy / 0.27, (h - hy) / 0.73))  # BĐS ở 27% chiều cao, chừa chỗ cho tiêu đề phía dưới
    tw = int(th * 1080 / 1920)
    l, t = int(hx - tw / 2), int(hy - th * 0.27)
    im.crop((l, t, l + tw, t + th)).resize((1080, 1920)).save(dst, quality=86)
    shutil.rmtree(tmp)
    return True


def make(pdir, target=60):
    pdir = os.path.abspath(pdir)
    cfg = json.load(open(os.path.join(pdir, "scenes.json"), encoding="utf8"))
    scenes = cfg["scenes"]
    import avfx
    avfx.kiem_quy_dinh(cfg)
    vlen = avfx.ensure_voice(pdir, cfg)
    tms, total = timing(scenes, target, vlen)
    if total > 75:
        print(f"  CẢNH BÁO: tập dài {total}s (> 75s). Nên tách bớt cảnh sang tập khác.")
    os.makedirs(os.path.join(pdir, "assets"), exist_ok=True)
    shutil.copytree(FONTS, os.path.join(pdir, "assets", "fonts"), dirs_exist_ok=True)
    giay = cfg.get("theme") == "giay"
    has_bg = False if giay else bg_tiles(pdir, cfg.get("center"))
    hero = cfg.get("hero")
    if giay and hero:  # ảnh phối cảnh: đường dẫn tương đối theo thư mục tập, chép vào assets
        hp = hero if os.path.isabs(hero) else os.path.join(pdir, hero)
        if os.path.exists(hp):
            shutil.copy(hp, os.path.join(pdir, "assets", "hero" + os.path.splitext(hp)[1].lower()))
            hero = "assets/hero" + os.path.splitext(hp)[1].lower()
        else:
            print(f"  không thấy ảnh phối cảnh {hero}: dùng hình khối minh hoạ")
            hero = None
    data = {"name": cfg["name"], "kicker": cfg.get("kicker", ""), "scenes": scenes, "demo": bool(cfg.get("demo")),
            "loai": cfg.get("loai"), "ticker": cfg.get("ticker") or []}
    with open(os.path.join(pdir, "assets", "data.js"), "w", encoding="utf8") as f:
        f.write("window.CARD_DATA = " + json.dumps(data, ensure_ascii=False) + ";\n")
    with open(os.path.join(pdir, "assets", "timing.js"), "w", encoding="utf8") as f:
        f.write("window.RE_TIMING = " + json.dumps({"scenes": tms, "total": total}) + ";\n")
    html = open(os.path.join(LIB, "cards.html"), encoding="utf8").read()
    html = html.replace('data-duration="__DUR__"', f'data-duration="{total}"')
    if has_bg:
        html = html.replace("<!--BG-->", '<img src="assets/bg.jpg" alt="" />')
    if giay:
        html = html.replace("<body>", '<body class="giay">')
        if hero:
            html = html.replace("<!--HERO-->", f'<img src="{hero}" alt="" />')
    if cfg.get("demo"):
        html = html.replace("<!--DEMO-->", '<div id="demo">SỐ LIỆU MINH HOẠ</div>')
    html, ncap = avfx.assemble(pdir, cfg, scenes, tms, total, vlen, html, 1400 if giay else 1350)
    open(os.path.join(pdir, "index.html"), "w", encoding="utf8").write(html)
    for f in ("package.json",):
        p = os.path.join(pdir, f)
        if not os.path.exists(p):
            json.dump({"name": os.path.basename(pdir), "private": True, "type": "module"}, open(p, "w"), indent=2)
    if not os.path.exists(os.path.join(pdir, "hyperframes.json")):
        json.dump({"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json", "paths": {"assets": "assets"}, "media": {"autoProxy": True}}, open(os.path.join(pdir, "hyperframes.json"), "w"), indent=2)
    print(f"  {os.path.basename(pdir)}: {total}s · {len(scenes)} cảnh" + (f" · giọng {len(vlen)} câu · {ncap} phụ đề" if vlen else " · CHƯA CÓ GIỌNG (thêm \"vo\" cho từng cảnh)"))


def main():
    a = sys.argv[1:]
    opt = lambda k, dflt: a[a.index(k) + 1] if k in a else dflt
    if not a:
        print(__doc__)
        sys.exit(1)
    if a[0] == "plan":
        plan(a[1], a[2], a[3], opt("--tap", "all"))
    elif a[0] == "make":
        make(a[1], float(opt("--target", 60)))
    elif a[0] == "taps":
        for k, v in TAP_NAMES[a[1]].items():
            print(f"  {k:12} {v}")
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
