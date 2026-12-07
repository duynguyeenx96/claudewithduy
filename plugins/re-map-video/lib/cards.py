#!/usr/bin/env python3
"""Video dạng thẻ (9:16, ~60s/tập) từ hồ sơ BĐS: hiện trạng, pháp lý, tài chính, so sánh giá, rủi ro.

  python3 -I cards.py plan <ho-so.json> <tuyen> <thu-muc-goc> [--tap <id>|all] [--target 60]
      → <thu-muc-goc>/<tuyen>-<tap>/scenes.json (mỗi tập 1 thư mục). Sửa tiêu đề / câu chữ trong scenes.json nếu cần.
  python3 -I cards.py make <thu-muc-tap> [--target 60]
      → index.html + assets (nền vệ tinh mờ, fonts, nhạc/giọng) cho HyperFrames
  python3 -I cards.py taps <tuyen>      # liệt kê các tập của một tuyến

Âm thanh trong scenes.json: "voice": {"dir": "assets/audio"} dùng vo_<id cảnh>.wav (cảnh dài ra theo câu đọc),
"music": {"source": "city-sunshine", "volume": 0.1}  (bài kèm gói hoặc đường dẫn file).
Không bịa số: cảnh nào thiếu dữ liệu thì bỏ, nguồn từng dòng hiện bằng chip (TRÊN SỔ / CĐT / SALE / MINH HOẠ…).
"""
import json, math, os, shutil, subprocess, sys

LIB = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.dirname(LIB)
SCRIPTS = os.path.join(PLUGIN, "skills", "re-map-video", "scripts")
sys.path.insert(0, LIB)
sys.path.insert(0, SCRIPTS)
from hoso import val, has, check, TUYEN  # noqa: E402

FONTS = os.path.join(PLUGIN, "skills", "re-map-video", "template", "assets", "fonts")
MUSIC = os.path.join(PLUGIN, "skills", "re-map-video", "assets", "music")

# ---------------- định dạng ----------------
def _num(x, dec):
    s = f"{x:.{dec}f}".rstrip("0").rstrip(".") if dec else f"{round(x):,}".replace(",", ".")
    return s.replace(".", ",") if dec else s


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
    if note:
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


def derived_risks(d):
    """Hạn chế rút ra từ chính hồ sơ (không suy đoán thêm)."""
    out = []
    w = val(d, "hien_trang.duong_truoc_m")[0]
    if w and float(w) < 4:
        out.append({"nhom": "GIAO THÔNG", "noi_dung": f"Đường trước nhà {_num(float(w), 1)} m, ô tô khó ra vào", "muc": "vua"})
    ng = val(d, "hien_trang.ngap")[0]
    if ng and not str(ng).lower().startswith("không"):
        out.append({"nhom": "NGẬP NƯỚC", "noi_dung": f"Ngập: {ng}", "muc": "cao" if "thường" in str(ng) else "vua"})
    so = val(d, "phap_ly.so")[0]
    if so and so not in ("so-hong", "so-do"):
        out.append({"nhom": "PHÁP LÝ", "noi_dung": f"Giấy tờ hiện là: {SO_TXT.get(so, so)}", "muc": "cao" if so != "hdmb" else "vua"})
    for p, nhom in (("phap_ly.the_chap", "PHÁP LÝ"), ("phap_ly.quy_hoach", "QUY HOẠCH"), ("phap_ly.tranh_chap", "PHÁP LÝ")):
        v = val(d, p)[0]
        if v and neg_ok(v) == "warn":
            lab = {"phap_ly.the_chap": "Thế chấp", "phap_ly.quy_hoach": "Quy hoạch", "phap_ly.tranh_chap": "Tranh chấp"}[p]
            out.append({"nhom": nhom, "noi_dung": f"{lab}: {v}", "muc": "cao" if "tranh" in p else "vua"})
    pm, comps = price_m2(d), val(d, "dau_tu.so_sanh")[0]
    if pm and comps:
        avg = sum(c["gia_m2_vnd"] for c in comps) / len(comps)
        if pm > avg * 1.1:
            out.append({"nhom": "GIÁ", "noi_dung": f"Giá/m² cao hơn trung bình {len(comps)} căn so sánh khoảng {round((pm / avg - 1) * 100)}%", "muc": "vua"})
    for h in d.get("ha_tang") or []:
        if h.get("trang_thai") in ("phe-duyet", "de-xuat"):
            st = "mới được phê duyệt, chưa thi công" if h["trang_thai"] == "phe-duyet" else "mới ở mức đề xuất"
            out.append({"nhom": "HẠ TẦNG", "noi_dung": f"{h['ten']} {st}", "muc": "thap"})
    return out


def risk_pages(items, title, per=3):
    pages = []
    for i in range(0, len(items), per):
        part = items[i:i + per]
        n = i // per
        pages.append({"type": "risks", "k": f"HẠN CHẾ {i + 1}–{i + len(part)} / {len(items)}", "title": title if n == 0 else ["CÒN", "NỮA"],
                      "items": part, "src": "Nguồn: hồ sơ sale cung cấp và hạn chế tự rút từ chính hồ sơ."})
    return pages


# ---------------- tập của từng tuyến ----------------
def tap_hien_trang(d):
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


def tap_phap_ly(d):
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
    r2 = [row(d, "phap_ly.quy_hoach", "Quy hoạch", neg_ok), row(d, "phap_ly.tranh_chap", "Tranh chấp", lambda v: "ok" if neg_ok(v) == "ok" else "bad"),
          row(d, "phap_ly.the_chap", "Thế chấp ngân hàng", neg_ok), row(d, "phap_ly.duoc_xay", "Được phép xây dựng", yes_ok)]
    r3 = [row(d, "phap_ly.chuyen_nhuong", "Chuyển nhượng, sang tên", yes_ok), row(d, "phap_ly.tach_thua", "Tách thửa", yes_ok),
          row(d, "phap_ly.thu_tuc", "Thủ tục và thời gian", lambda v: "unk")]
    note = "Nên xem sổ gốc và kiểm tại văn phòng đăng ký đất đai"
    return {
        "giay-to": [intro(d, "PHÁP LÝ · GIẤY TỜ", ["SỔ RIÊNG", "HAY SỔ CHUNG?"]),
                    checklist(d, "GIẤY CHỨNG NHẬN", ["GIẤY TỜ", "ĐANG CÓ"], r1, ["phap_ly.so", "phap_ly.so_rieng", "phap_ly.loai_dat", "phap_ly.thoi_han"]),
                    big, outro(d, ["XEM SỔ GỐC", "TRƯỚC KHI CỌC"], note)],
        "han-che": [intro(d, "PHÁP LÝ · HẠN CHẾ", ["CÓ VƯỚNG", "GÌ KHÔNG?"]),
                    checklist(d, "QUY HOẠCH VÀ TRANH CHẤP", ["NHỮNG ĐIỂM", "CẦN KIỂM"], r2, ["phap_ly.quy_hoach", "phap_ly.tranh_chap", "phap_ly.the_chap", "phap_ly.duoc_xay"]),
                    checklist(d, "SANG TÊN", ["MUA XONG", "SANG TÊN NGAY?"], r3, ["phap_ly.chuyen_nhuong", "phap_ly.thu_tuc"]),
                    outro(d, ["KIỂM QUY HOẠCH", "TẠI PHƯỜNG"], note)],
    }


def tap_tai_chinh(d):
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


def tap_rui_ro(d):
    items = (d.get("rui_ro") or []) + derived_risks(d)
    for it in items:
        it["nhom"] = it.get("nhom", "").replace("-", " ").upper()
    if not items:
        return {}
    first = items[:6]
    taps = {"tong-hop": [intro(d, "RỦI RO VÀ HẠN CHẾ", ["ĐIỂM TRỪ", "CẦN BIẾT"], "Một video tư vấn không chỉ nói ưu điểm")]
            + risk_pages(first, ["NHỮNG", "HẠN CHẾ"]) + [outro(d, ["CÂN NHẮC", "KỸ TRƯỚC"], "Anh chị tự cân với kế hoạch và tài chính của mình")]}
    if len(items) > 6:
        taps["rui-ro-2"] = [intro(d, "RỦI RO · PHẦN 2", ["CÒN GÌ", "CẦN LƯU Ý?"])] + risk_pages(items[6:12], ["THÊM", "HẠN CHẾ"]) + \
                           [outro(d, ["HỎI KỸ", "TRƯỚC KHI CỌC"], "Anh chị tự cân với kế hoạch và tài chính của mình")]
    return taps


BUILDERS = {"hien-trang": tap_hien_trang, "phap-ly": tap_phap_ly, "tai-chinh": tap_tai_chinh, "so-sanh": tap_so_sanh, "rui-ro": tap_rui_ro}
TAP_NAMES = {"hien-trang": {"tong-quan": "Tổng quan: ảnh, mặt bằng, diện tích", "chi-tiet": "Chi tiết: hiện trạng, đường, điện nước, ngập"},
             "phap-ly": {"giay-to": "Giấy tờ: loại sổ, loại đất, thời hạn, diện tích trên sổ", "han-che": "Hạn chế: quy hoạch, tranh chấp, thế chấp, sang tên"},
             "tai-chinh": {"gia": "Giá bán và tổng chi phí", "vay": "Vốn tự có và tiền trả hằng tháng", "thanh-toan": "Tiến độ thanh toán"},
             "so-sanh": {"gia-khu-vuc": "So với giá khu vực", "dau-tu": "Cho thuê, lịch sử giá, thanh khoản"},
             "rui-ro": {"tong-hop": "Các hạn chế (tối đa 6/tập, nhiều hơn thì có rui-ro-2)"}}

# ---------------- thời lượng ----------------
BASE = {"intro": 4.5, "outro": 6.0, "big": 5.5, "lot": 7.0, "history": 6.5}


def base_dur(s):
    t = s["type"]
    if t in BASE:
        return BASE[t]
    n = len(s.get("rows") or s.get("items") or [])
    return {"checklist": 2.0 + 1.3 * n, "breakdown": 2.2 + 1.0 * n, "bars": 2.8 + 0.9 * n, "timeline": 2.0 + 1.1 * n,
            "risks": 2.0 + 2.0 * n, "photos": 3.2 * n}[t]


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
def plan(hoso_path, tuyen, root, tap="all"):
    d = json.load(open(hoso_path, encoding="utf8"))
    must, nice = check(d, tuyen)
    if must:
        sys.exit(f"Thiếu dữ liệu bắt buộc cho tuyến {tuyen}: {', '.join(must)} (chạy hoso.py ask)")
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
        out = {"tuyen": tuyen, "tap": tid, "name": val(d, "ten")[0], "kicker": f"{TUYEN[tuyen]}",
               "center": val(d, "vi_tri.center")[0], "demo": demo, "loai": val(d, "loai")[0],
               **({"theme": "giay", "hero": val(d, "phoi_canh")[0], "ticker": ticker(d)} if tuyen in GIAY else {}), "scenes": scenes, "music": {"source": "inspiration", "volume": 0.5}}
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


GIAY = {"phap-ly", "tai-chinh", "rui-ro"}  # tuyến dùng nền sáng + ảnh phối cảnh nhỏ, không ảnh vệ tinh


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
