#!/usr/bin/env python3
"""Hồ sơ BĐS (ho-so.json) dùng chung cho mọi tuyến video.

Mỗi giá trị lá ghi được 2 kiểu:
  "dien_tich_m2": 82.5
  "dien_tich_m2": {"v": 82.5, "nguon": "so", "ghi": "trang 2 sổ hồng"}
nguon: ban-do (tự tính từ bản đồ / OSM / OSRM) · so (ghi trên sổ) · cdt (chủ đầu tư công bố)
       · sale (sale cung cấp, chưa có giấy tờ) · bao (báo / nguồn công khai, kèm "url") · minh-hoa (số giả lập, chỉ để demo)
Không có nguồn thì coi là "sale".

Dùng:
  python3 -I hoso.py new <ho-so.json> [--ten "…"] [--loai can-ho|dat-nen|nha-pho|du-an]
  python3 -I hoso.py check <ho-so.json> [tuyen …]      # tuyến nào làm được, thiếu câu nào
  python3 -I hoso.py ask <ho-so.json> <tuyen>          # in câu hỏi cho phần còn thiếu của 1 tuyến
"""
import json, os, sys

TUYEN = {
    "vi-tri": "Vị trí và kết nối",
    "hien-trang": "Hiện trạng lô đất / căn",
    "ha-tang": "Hạ tầng và quy hoạch",
    "song": "Môi trường sống",
    "phap-ly": "Pháp lý",
    "tai-chinh": "Giá và chi phí sở hữu",
    "so-sanh": "So sánh giá và đầu tư",
    "tong-quan": "Giới thiệu dự án",
}

# đường dẫn -> (câu hỏi cho sale, gợi ý cách điền)
Q = {
    "ten": ("Tên BĐS / dự án hiển thị trên video?", "vd: Masteri Thảo Điền, Lô B12 KDC Phú Hồng Thịnh"),
    "loai": ("Loại BĐS?", "can-ho | dat-nen | nha-pho | du-an"),
    "phoi_canh": ("Ảnh phối cảnh dự án / mặt tiền (CĐT hoặc sale gửi)?", "đường dẫn file ảnh ngang; không có thì video dùng hình khối minh hoạ"),
    "vi_tri.dia_chi": ("Địa chỉ chính xác?", "số nhà / lô, đường, phường, TP"),
    "vi_tri.center": ("Toạ độ (hoặc link Google Maps)?", "[lat, lon] — chạy resolve.py với link để lấy"),
    "hien_trang.anh": ("Ảnh chụp thực tế (sale chụp tại chỗ)?", '3–4 ảnh dọc/ngang: ["anh/mat-tien.jpg", {"src": "anh/duong.jpg", "cap": "Đường trước nhà"}]'),
    "hien_trang.dien_tich_m2": ("Tổng diện tích (m²)?", "số trên sổ nếu có"),
    "hien_trang.ngang_m": ("Chiều ngang / mặt tiền (m)?", ""),
    "hien_trang.dai_m": ("Chiều dài (m)?", ""),
    "hien_trang.huong": ("Hướng (cửa chính / mặt tiền)?", "Đông, Tây Nam, Đông Bắc…"),
    "hien_trang.hinh_dang": ("Hình dáng lô đất?", "vuông vức | nở hậu | tóp hậu | méo"),
    "hien_trang.dia_hinh": ("Địa hình?", "bằng phẳng | thấp hơn mặt đường x cm | cao"),
    "hien_trang.hien_trang": ("Hiện trạng?", "đất trống | có nhà cấp 4 | đang cho thuê | căn bàn giao thô/hoàn thiện"),
    "hien_trang.duong_truoc_m": ("Đường trước nhà rộng bao nhiêu mét?", "đo thực tế, gồm cả lề nếu ghi rõ"),
    "hien_trang.mat_duong": ("Mặt đường?", "nhựa | bê tông | đá | đất"),
    "hien_trang.dien_nuoc": ("Điện, nước, thoát nước?", "vd: điện lưới, nước máy, cống chung"),
    "hien_trang.ngap": ("Có ngập mùa mưa không?", "không | ngập nhẹ khi triều cường | ngập thường xuyên"),
    "hien_trang.tang": ("Tầng / block (căn hộ)?", "vd: tầng 18, block T3"),
    "hien_trang.phong": ("Số phòng ngủ / WC (căn hộ, nhà)?", "vd: 2PN 2WC"),
    "phap_ly.so": ("Loại giấy tờ?", "so-hong | so-do | hdmb (hợp đồng mua bán) | vi-bang | chua-co"),
    "phap_ly.so_rieng": ("Sổ riêng hay sổ chung?", "true = riêng"),
    "phap_ly.loai_dat": ("Loại đất trên sổ?", "ODT/ONT (đất ở), CLN, TMDV…"),
    "phap_ly.thoi_han": ("Thời hạn sử dụng?", "lâu dài | 50 năm (đến 2068)…"),
    "phap_ly.dien_tich_so_m2": ("Diện tích công nhận trên sổ (m²)?", "phần thổ cư nếu có"),
    "phap_ly.duoc_xay": ("Có được phép xây dựng không?", "true/false, ghi chú giới hạn"),
    "phap_ly.quy_hoach": ("Có nằm trong quy hoạch không?", "không | lộ giới x m | quy hoạch cây xanh một phần…"),
    "phap_ly.tranh_chap": ("Có tranh chấp không?", "không | có (ghi rõ)"),
    "phap_ly.the_chap": ("Có đang thế chấp ngân hàng không?", "không | có, giải chấp khi công chứng"),
    "phap_ly.chuyen_nhuong": ("Được chuyển nhượng, sang tên ngay không?", "true | cần chờ x"),
    "phap_ly.tach_thua": ("Có tách thửa được không?", "chỉ hỏi nếu khách quan tâm"),
    "phap_ly.thu_tuc": ("Thủ tục và thời gian công chứng, sang tên?", "vd: công chứng 1 ngày, sang tên 10–15 ngày"),
    "gia.tong_vnd": ("Giá bán tổng (VNĐ)?", "số nguyên, vd 6500000000"),
    "gia.gom_thue_phi": ("Giá đã gồm thuế, phí chưa?", "true/false; ghi rõ VAT, phí bảo trì"),
    "gia.phi": ("Các khoản phí người mua trả thêm?", '[{"ten": "Phí công chứng", "vnd": 15000000}]'),
    "gia.thanh_toan": ("Tiến độ thanh toán?", '[{"dot": "Ký HĐ", "pct": 30}, …]'),
    "gia.vay.ty_le_pct": ("Ngân hàng cho vay tối đa bao nhiêu %?", ""),
    "gia.vay.lai_suat_pct": ("Lãi suất / năm (%), ưu đãi bao lâu, sau đó thả nổi bao nhiêu?", "lai_suat_pct, uu_dai_thang, tha_noi_pct"),
    "gia.vay.nam": ("Thời gian vay (năm)?", ""),
    "gia.vay.ngan_hang": ("Ngân hàng liên kết?", ""),
    "gia.vay.ho_tro": ("Gói hỗ trợ vay của chủ đầu tư (ân hạn gốc, hỗ trợ lãi bao lâu)?", ""),
    "gia.pttt": ("Các phương thức thanh toán của chủ đầu tư (căn hộ dự án chưa có giá từng căn)?",
                 '[{"ma": "PT1", "ten": "…", "tom_tat": "…", "chiet_khau_pct": 0, "dot": [{"dot": "Ký HĐ", "pct": 30}]}]'),
    "du_an.chu_dau_tu": ("Chủ đầu tư (và đơn vị phát triển, xây dựng)?", "tên pháp nhân đầy đủ"),
    "du_an.dien_tich_dat_m2": ("Tổng diện tích khu đất dự án (m²)?", ""),
    "du_an.quy_mo": ("Quy mô: số block, số tầng, số căn?", "vd: 3 block · 40 tầng · 2.000 căn"),
    "du_an.mat_do_pct": ("Mật độ xây dựng của dự án (%)?", ""),
    "du_an.loai_can": ("Các loại căn và diện tích?", '[{"loai": "2PN", "dien_tich_m2": "65–75"}]'),
    "du_an.tien_ich": ("Tiện ích nội khu?", '["hồ bơi", "gym", "công viên nội khu"]'),
    "vi_tri.ket_noi": ("Kết nối chính (đo trên bản đồ, cùng số với tập vị trí)?", '[{"ten": "Ga Metro Suối Tiên", "km": 1.2}]'),
    "du_an.ban_giao": ("Thời điểm khởi công / bàn giao và tình trạng thi công?", "vd: khởi công 2023, bàn giao dự kiến Q4/2026, đang xây tới tầng 25"),
    "du_an.phap_ly": ("Pháp lý dự án (quyết định giao đất, giấy phép xây dựng, đủ điều kiện bán nhà hình thành trong tương lai, sổ hồng)?", "liệt kê từng giấy tờ kèm số/ngày nếu có"),
    "du_an.tinh_trang": ("Dự án đang ở giai đoạn nào?", "chua-xay | dang-xay (ghi tới đâu) | da-ban-giao (năm bàn giao)"),
    "du_an.qh_1500": ("Đã có quy hoạch chi tiết 1/500 chưa?", "số quyết định, ngày; chưa có thì ghi chưa"),
    "du_an.gpxd": ("Giấy phép xây dựng?", "số, ngày | miễn phép (văn bản số…)"),
    "du_an.giai_doan_ban": ("Đang ký hợp đồng mua bán hay mới nhận booking?", "hdmb | booking"),
    "du_an.ky_hdmb": ("Booking thì khi nào ký hợp đồng mua bán?", "vd: dự kiến tháng 3/2027"),
    "du_an.ra_so": ("Sổ hồng: đã cấp chưa, chưa thì dự kiến khi nào?", "đã cấp từ 2024 | dự kiến sau bàn giao …"),
    "du_an.ngan_hang": ("Ngân hàng bảo lãnh / cho vay dự án?", ""),
    "du_an.gia_ban_m2": ("Giá bán chủ đầu tư công bố (VNĐ/m²)?", "khoảng giá, ghi rõ đã gồm VAT chưa"),
    "du_an.gia_rao_m2": ("Giá rao thứ cấp tham khảo (VNĐ/m²)?", "khoảng giá từ tin rao, ghi rõ là giá rao, không phải giá giao dịch"),
    "khai_thac.tang_toi_da": ("Được xây tối đa mấy tầng?", "theo quy hoạch / giấy phép"),
    "khai_thac.mat_do_pct": ("Mật độ xây dựng cho phép (%)?", ""),
    "khai_thac.muc_dich": ("Khai thác được vào việc gì?", '["ở", "kinh doanh", "phòng trọ", "văn phòng", "kho"]'),
    "khai_thac.cho_thue": ("Giá thuê tham khảo của BĐS tương tự?", '[{"loai": "căn 2PN", "vnd_thang": 18000000, "nguon": "…"}]'),
    "dau_tu.so_sanh": ("Giá giao dịch các BĐS tương tự gần đây?", '[{"ten": "…", "gia_m2_vnd": …, "dien_tich_m2": …, "nguon": "…", "ngay": "2026-10"}] (≥3)'),
    "dau_tu.mat_bang_m2_vnd": ("Mặt bằng giá khu vực (VNĐ/m²)?", "kèm nguồn"),
    "dau_tu.lich_su_gia": ("Lịch sử giá (nếu có nguồn)?", '[{"ky": "2023", "gia_m2_vnd": …, "nguon": "…"}]'),
    "dau_tu.chi_phi_nam_giu_nam_vnd": ("Chi phí nắm giữ mỗi năm?", "phí quản lý, thuế đất, bảo trì…"),
    "dau_tu.thanh_khoan": ("Nhận xét thanh khoản (ai mua lại, bán mất bao lâu)?", "có nguồn hoặc ghi là nhận định của sale"),
    "ha_tang": ("Các dự án hạ tầng quanh đây và trạng thái?", '[{"ten": "Vành đai 3", "trang_thai": "xong|thi-cong|phe-duyet|de-xuat", "du_kien": "2026", "nguon": "url"}]'),
    "song.an_ninh": ("Tình hình an ninh khu vực?", "nhận định có nguồn / quan sát thực tế"),
    "song.dan_cu": ("Dân cư hiện hữu?", "đông | thưa | khu mới đang lấp đầy"),
    "song.tieng_on": ("Có tiếng ồn, khói bụi không?", ""),
}

# tuyến -> (bắt buộc, nên có). Bắt buộc thiếu thì không dựng; nên có thiếu thì bỏ cảnh đó.
NEED = {
    "vi-tri": (["ten", "vi_tri.center"], ["vi_tri.dia_chi"]),
    "hien-trang": (["ten", "vi_tri.center", "hien_trang.dien_tich_m2"],
                   ["hien_trang.anh", "hien_trang.ngang_m", "hien_trang.dai_m", "hien_trang.huong", "hien_trang.hinh_dang",
                    "hien_trang.duong_truoc_m", "hien_trang.mat_duong", "hien_trang.hien_trang",
                    "hien_trang.dia_hinh", "hien_trang.dien_nuoc", "hien_trang.ngap"]),
    "ha-tang": (["ten", "vi_tri.center"], ["ha_tang"]),
    "song": (["ten", "vi_tri.center"], ["song.dan_cu", "song.an_ninh", "song.tieng_on"]),
    "phap-ly": (["ten", "phap_ly.so"],
                ["phap_ly.so_rieng", "phap_ly.loai_dat", "phap_ly.thoi_han", "phap_ly.dien_tich_so_m2",
                 "phap_ly.quy_hoach", "phap_ly.tranh_chap", "phap_ly.the_chap", "phap_ly.chuyen_nhuong", "phap_ly.thu_tuc", "phoi_canh"]),
    "tai-chinh": (["ten", "gia.tong_vnd", "hien_trang.dien_tich_m2"],
                  ["gia.gom_thue_phi", "gia.phi", "gia.thanh_toan", "gia.vay.ty_le_pct", "gia.vay.lai_suat_pct", "gia.vay.nam", "phoi_canh"]),
    "tong-quan": (["ten"], ["du_an.chu_dau_tu", "vi_tri.dia_chi", "du_an.quy_mo", "du_an.loai_can", "vi_tri.ket_noi",
                            "du_an.qh_1500", "du_an.gpxd", "du_an.ban_giao", "gia.pttt", "khai_thac.cho_thue", "phoi_canh"]),
    "so-sanh": (["ten", "gia.tong_vnd", "hien_trang.dien_tich_m2", "dau_tu.so_sanh"],
                ["dau_tu.mat_bang_m2_vnd", "khai_thac.cho_thue", "dau_tu.lich_su_gia", "dau_tu.chi_phi_nam_giu_nam_vnd", "dau_tu.thanh_khoan"]),
}


def raw(d, path):
    for k in path.split("."):
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


def val(d, path):
    """(giá trị, nguồn, ghi chú). Giá trị None / "" / [] coi là thiếu."""
    x = raw(d, path)
    if isinstance(x, dict) and "v" in x:
        v, src, note = x["v"], x.get("nguon", "sale"), x.get("ghi", "")
    else:
        v, src, note = x, "sale", ""
    if v in (None, "", []):
        return None, None, ""
    return v, src, note


def has(d, path):
    return val(d, path)[0] is not None


# Căn hộ dự án: pháp lý là lộ trình dự án (đã xây chưa, 1/500, HĐMB hay booking, bàn giao, ra sổ).
NEED_DU_AN = {"phap-ly": (["ten", "du_an.tinh_trang"],
                          ["du_an.qh_1500", "du_an.gpxd", "du_an.giai_doan_ban", "du_an.ky_hdmb", "du_an.ban_giao", "du_an.ra_so",
                           "du_an.ngan_hang", "phap_ly.so", "phap_ly.thoi_han", "phoi_canh"]),
              # căn hộ dự án chưa có giá từng căn: tài chính kể theo các phương thức thanh toán của chủ đầu tư
              "tai-chinh": (["ten", "gia.pttt"], ["gia.vay.ty_le_pct", "gia.vay.ngan_hang", "gia.vay.ho_tro", "phoi_canh"]),
              # căn hộ dự án đang bán: "hiện trạng" là quy mô dự án (chưa có căn thật để chụp)
              "hien-trang": (["ten", "du_an.quy_mo"], ["du_an.dien_tich_dat_m2", "du_an.mat_do_pct", "du_an.loai_can", "du_an.tien_ich", "phoi_canh"]),
              # chưa có giá từng căn: đầu tư kể theo chính sách thuê lại / khai thác của chủ đầu tư
              "so-sanh": (["ten", "khai_thac.cho_thue"], ["phoi_canh"])}


def need(d, tuyen):
    if tuyen not in NEED:
        raise SystemExit(f"Tuyến không có: {tuyen}. Chọn: {', '.join(NEED)}")
    if raw(d, "loai") in ("can-ho", "du-an") and tuyen in NEED_DU_AN:
        return NEED_DU_AN[tuyen]
    return NEED[tuyen]


def check(d, tuyen):
    must, nice = need(d, tuyen)
    return [p for p in must if not has(d, p)], [p for p in nice if not has(d, p)]


def demo_sources(d, paths):
    return [p for p in paths if val(d, p)[1] == "minh-hoa"]


def template(ten="", loai=""):
    t = {"ten": ten or None, "loai": loai or None, "vi_tri": {}, "hien_trang": {}, "phap_ly": {}, "gia": {"vay": {}},
         "khai_thac": {}, "dau_tu": {}, "song": {}, "ha_tang": []}
    for p in Q:
        parts = p.split(".")
        if len(parts) == 1:
            continue
        cur = t
        for k in parts[:-1]:
            cur = cur.setdefault(k, {})
        cur.setdefault(parts[-1], None)
    return t


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ("new", "check", "ask"):
        print(__doc__)
        sys.exit(1)
    cmd, path = a[0], a[1]
    if cmd == "new":
        ten = a[a.index("--ten") + 1] if "--ten" in a else ""
        loai = a[a.index("--loai") + 1] if "--loai" in a else ""
        if os.path.exists(path):
            sys.exit(f"{path} đã có, không ghi đè")
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        json.dump(template(ten, loai), open(path, "w", encoding="utf8"), ensure_ascii=False, indent=2)
        print(f"đã tạo {path}")
        return
    d = json.load(open(path, encoding="utf8"))
    if cmd == "check":
        for t in (a[2:] or list(TUYEN)):
            must, nice = check(d, t)
            mark = "LÀM ĐƯỢC" if not must else "THIẾU"
            ps = sum(need(d, t), [])
            demo = demo_sources(d, ps)
            print(f"[{mark:8}] {t:11} {TUYEN[t]}" + (f"  · {len(demo)} số minh hoạ" if demo else ""))
            for p in must:
                print(f"     bắt buộc  {p:28} {Q[p][0]}")
            for p in nice:
                print(f"     nên có    {p:28} {Q[p][0]}  (thiếu thì bỏ cảnh)")
    else:
        t = a[2]
        must, nice = check(d, t)
        for p in must + nice:
            q, hint = Q[p]
            print(f"- {q}" + (f"  [{hint}]" if hint else "") + f"  → {p}")
        if not must and not nice:
            print(f"Đủ dữ liệu cho tuyến {t}.")


if __name__ == "__main__":
    main()
