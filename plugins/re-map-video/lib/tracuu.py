#!/usr/bin/env python3
"""Gộp kết quả tra cứu (tài liệu dự án + web) vào ho-so.json, an toàn, có nguồn; rồi báo độ phủ.

  python3 -I tracuu.py quet <thư-mục-tài-liệu>             # liệt kê tài liệu có trong thư mục để đọc
  python3 -I tracuu.py gop <ho-so.json> <tra-cuu.json>     # chỉ điền ô trống, không ghi đè số của sale / sổ
  python3 -I tracuu.py con-thieu <ho-so.json>              # trường cấp dự án còn trống → đem đi tra web
  python3 -I tracuu.py bao-cao <ho-so.json> [tra-cuu.json]  # trường nào có, lấy từ đâu, còn gì phải hỏi sale

tra-cuu.json:
{
  "du_an": "Bcons Aria", "ngay": "2026-12-07",
  "tim": [
    {"path": "du_an.chu_dau_tu", "v": "Công ty …", "nguon": "tai-lieu", "tep": "10 Pháp Lý/3925….pdf", "trang": 1, "ghi": "trích ngắn"},
    {"path": "du_an.gia_rao_m2", "v": "…", "nguon": "cdt|bao", "url": "https://…", "ghi": "trích nguyên văn ngắn"},
    {"path": "ha_tang", "v": {"ten": "…", "trang_thai": "thi-cong", "du_kien": "2026"}, "nguon": "bao", "url": "…"},
    …
  ],
  "lech": [{"path": "…", "cac_gia_tri": [{"v": …, "url": …}, …], "chon": …, "ly_do": "…"}],
  "khong_tim_thay": ["du_an.mat_do_pct", …]
}
Trường danh sách (ha_tang, dau_tu.so_sanh, du_an.loai_can, du_an.tien_ich, du_an.phap_ly) được nối thêm, bỏ trùng.
Giá trị lấy từ web luôn mang "xac_nhan": false: sale xác nhận xong thì xoá khoá này (hoặc đổi nguồn sang so / sale).
Dữ kiện từ tài liệu dự án ("nguon": "tai-lieu", có "tep" thay cho "url") ghi vào hồ sơ là nguồn cdt kèm tên tệp,
được thay số web cũ, và được điền thêm chính sách chung của dự án (tiến độ thanh toán, VAT, vay).
"""
import json, os, sys, unicodedata, re
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hoso import Q, raw, val  # noqa: E402

WEB = {"bao", "cdt", "ban-do"}  # nguồn tra cứu được ghi (ban-do: đo từ OSM, url = trang OSM)
SAFE_OVERWRITE = {"minh-hoa"}  # số giả lập thì được thay bằng số thật có nguồn
LISTS = {"ha_tang", "dau_tu.so_sanh", "du_an.loai_can", "du_an.tien_ich", "du_an.phap_ly"}
# Cấp từng căn: web không biết, chỉ sale / sổ mới có. Tra cứu không được điền.
UNIT_ONLY = ("hien_trang.", "phap_ly.", "gia.")
# Chính sách chung cả dự án: tài liệu chủ đầu tư được điền (web thì không, dễ là tin cũ / tin môi giới).
DOC_FULL = {"du_an.loai_can", "du_an.tien_ich", "du_an.phap_ly"}
DOC_OK = ("gia.thanh_toan", "gia.gom_thue_phi", "gia.vay.")
# Trường cấp dự án (tra được); phần còn lại là của từng căn, sale / sổ.
PROJ = ("du_an.", "vi_tri.", "ten", "loai", "phoi_canh", "ha_tang", "song.", "dau_tu.mat_bang", "dau_tu.lich_su", "khai_thac.cho_thue")
DOC_EXT = {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".csv", ".ppt", ".pptx", ".txt", ".md",
           ".jpg", ".jpeg", ".png", ".webp", ".heic"}


def norm(s):
    s = unicodedata.normalize("NFD", str(s).lower().replace("đ", "d"))
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn")).strip()


def key_of(item):
    if isinstance(item, dict):
        for k in ("ten", "noi_dung", "loai", "giay_to"):
            if item.get(k):
                return norm(item[k])
        return norm(json.dumps(item, ensure_ascii=False, sort_keys=True))
    return norm(item)


def setp(d, path, value):
    cur = d
    ks = path.split(".")
    for k in ks[:-1]:
        cur = cur.setdefault(k, {})
    cur[ks[-1]] = value


def gop(hp, tp):
    d = json.load(open(hp, encoding="utf8"))
    t = json.load(open(tp, encoding="utf8"))
    ngay = t.get("ngay") or date.today().isoformat()
    added, kept, conflicts, refused = [], [], [], []
    for f in t.get("tim", []):
        p, v, src = f["path"], f["v"], f.get("nguon", "bao")
        doc = src == "tai-lieu" or bool(f.get("tep"))
        if doc:
            if not f.get("tep"):
                refused.append((p, "tài liệu không ghi tên tệp"))
                continue
        else:
            if src not in WEB:
                src = "bao"
            if not f.get("url"):
                refused.append((p, "không có link nguồn"))
                continue
        if p != "ha_tang" and p.startswith(UNIT_ONLY) and not (doc and p.startswith(DOC_OK)):
            refused.append((p, "thông tin cấp từng căn, chỉ sale / sổ mới có"))
            continue
        if p not in Q and p not in LISTS:
            refused.append((p, "không có trong hồ sơ"))
            continue
        if doc:
            meta = {"nguon": "cdt", "tep": f["tep"] + (f" (trang {f['trang']})" if f.get("trang") else ""), "ngay": ngay}
        else:
            meta = {"nguon": src, "url": f["url"], "ngay": ngay, "xac_nhan": False}
        if f.get("ghi"):
            meta["ghi"] = f["ghi"]
        if p in LISTS:
            cur = raw(d, p)
            cur = cur.get("v") if isinstance(cur, dict) and "v" in cur else cur
            cur = list(cur or [])
            # loại căn, tiện ích, pháp lý: tài liệu chủ đầu tư là bản đầy đủ; hạ tầng thì cộng nhiều nguồn
            has_doc = p in DOC_FULL and any(isinstance(x, dict) and x.get("tep") for x in cur)
            if not doc and has_doc:  # danh sách đã lấy từ tài liệu: web không trộn thêm
                kept.append((p, "đã có từ tài liệu"))
                continue
            if doc and not has_doc:  # tài liệu thay các mục web chưa xác nhận
                cur = [x for x in cur if not (isinstance(x, dict) and x.get("xac_nhan") is False)]
            have ={key_of(x.get("v", x) if isinstance(x, dict) else x) for x in cur}
            item = {**v, **{k: meta[k] for k in meta if k not in v}} if isinstance(v, dict) else {"ten": v, **meta}
            if p == "ha_tang" and not doc:  # tuyến hạ tầng đọc link nguồn ở khoá "nguon"
                item["nguon"] = meta["url"]
            if key_of(v) in have:
                kept.append((p, "đã có"))
                continue
            cur.append(item)
            setp(d, p, cur)
            added.append((p, key_of(v)[:50]))
            continue
        old, osrc, _ = val(d, p)
        oweb = isinstance(raw(d, p), dict) and raw(d, p).get("xac_nhan") is False
        if old is None or osrc in SAFE_OVERWRITE:
            setp(d, p, {"v": v, **meta})
            added.append((p, str(v)[:60]))
        elif doc and oweb:  # tài liệu chủ đầu tư thay số web
            setp(d, p, {"v": v, **meta})
            added.append((p, f"{str(v)[:40]}  (thay số web: {str(old)[:30]})"))
        elif osrc in WEB and norm(old) != norm(v):
            conflicts.append((p, old, v, f["url"]))
        else:
            kept.append((p, f"giữ số nguồn {osrc}"))
    # quy định truyền thông của chủ đầu tư (chữ cấm, hình cấm đăng): gộp vào hồ sơ, video kiểm lúc dựng
    q = d.setdefault("quy_dinh", {})
    for k in ("cam_tu", "cam_hinh"):
        for w in t.get(k, []):
            if w not in q.setdefault(k, []):
                q[k].append(w)
    if any(f.get("tep") or f.get("nguon") == "tai-lieu" for f in t.get("tim", [])):
        q["gia_theo_tai_lieu"] = True  # có tài liệu chủ đầu tư: giá, ưu đãi trên video phải khớp tài liệu
    if not any(q.values()):
        d.pop("quy_dinh")
    elif t.get("quy_dinh_nguon") and not q.get("nguon"):
        q["nguon"] = t["quy_dinh_nguon"]
    json.dump(d, open(hp, "w", encoding="utf8"), ensure_ascii=False, indent=2)
    if d.get("quy_dinh"):
        print("Quy định truyền thông: " + "; ".join(f"{k}: {', '.join(map(str, v)) if isinstance(v, list) else v}" for k, v in q.items()))
    print(f"Đã điền {len(added)} · giữ nguyên {len(kept)} · lệch {len(conflicts)} · từ chối {len(refused)}")
    for p, s in added:
        print(f"  + {p:26} {s}")
    for p, o, n, u in conflicts:
        print(f"  ! {p:26} hồ sơ: {str(o)[:40]} | web: {str(n)[:40]} ({u})")
    for p, why in refused:
        print(f"  x {p:26} {why}")


def bao_cao(hp, tp=None):
    d = json.load(open(hp, encoding="utf8"))
    rows = {}
    for p in list(Q):
        v, src, _ = val(d, p)
        if v is None:
            rows[p] = "TRỐNG"
            continue
        x = raw(d, p)
        if isinstance(x, list):  # danh sách: nguồn lấy từ từng mục (ha_tang ghi link ở "nguon" → coi là báo)
            ss = {("bao" if str(i.get("nguon", "")).startswith("http") else i.get("nguon", "sale"))
                  for i in x if isinstance(i, dict)} or {"sale"}
            src = "+".join(sorted(ss))
        if isinstance(x, dict) and x.get("tep"):
            src = "tài liệu"
        elif isinstance(x, list) and any(isinstance(i, dict) and i.get("tep") for i in x):
            src = "tài liệu" + ("+web" if any(isinstance(i, dict) and i.get("url") for i in x) else "")
        unconf = (isinstance(x, dict) and x.get("xac_nhan") is False) or (
            isinstance(v, list) and any(isinstance(i, dict) and i.get("xac_nhan") is False for i in v))
        rows[p] = f"{src}{' · chưa xác nhận' if unconf else ''}"
    proj = [p for p in Q if p.startswith(PROJ)]
    unit = [p for p in Q if p not in proj]
    for title, ps in (("CẤP DỰ ÁN (tra cứu được)", proj), ("CẤP TỪNG CĂN (sale / sổ)", unit)):
        have = [p for p in ps if rows[p] != "TRỐNG"]
        print(f"\n{title}: {len(have)}/{len(ps)}")
        for p in ps:
            print(f"  {'✓' if rows[p] != 'TRỐNG' else '·'} {p:30} {rows[p]:26} {Q[p][0]}")
    if tp and os.path.exists(tp):
        t = json.load(open(tp, encoding="utf8"))
        if t.get("lech"):
            print("\nNGUỒN LỆCH NHAU (cần sale chốt):")
            for l in t["lech"]:
                print(f"  {l['path']}: chọn {l.get('chon')} · {l.get('ly_do', '')}")
                for c in l.get("cac_gia_tri", []):
                    print(f"     - {c.get('v')}  {c.get('url', '')}")
        if t.get("khong_tim_thay"):
            print("\nKHÔNG TÌM THẤY NGUỒN CÔNG KHAI: " + ", ".join(t["khong_tim_thay"]))


def quet(root):
    """Liệt kê tài liệu (theo thư mục con) để Claude đọc từng tệp; không mở, không chạy gì trong thư mục."""
    rows = []
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(x for x in dns if not x.startswith("."))
        for fn in sorted(fns):
            ext = os.path.splitext(fn)[1].lower()
            if fn.startswith(".") or ext not in DOC_EXT:
                continue
            fp = os.path.join(dp, fn)
            rows.append((os.path.relpath(fp, root), ext, os.path.getsize(fp)))
    by = {}
    for r, ext, sz in rows:
        by.setdefault(os.path.dirname(r) or ".", []).append((os.path.basename(r), ext, sz))
    img = (".jpg", ".jpeg", ".png", ".webp", ".heic")
    print(f"{len(rows)} tệp trong {root}")
    for k in sorted(by):
        fs = by[k]
        ims = [f for f in fs if f[1] in img]
        print(f"\n[{k}]")
        for n, ext, sz in fs:
            if ext not in img or len(ims) <= 3:
                print(f"  {n}  ({sz // 1024} KB)")
        if len(ims) > 3:
            print(f"  + {len(ims)} ảnh: {', '.join(f[0] for f in ims[:3])}, …")


def con_thieu(hp):
    d = json.load(open(hp, encoding="utf8"))
    miss = [p for p in Q if p.startswith(PROJ) and val(d, p)[0] is None]
    print(f"Còn trống {len(miss)} trường cấp dự án (đem đi tra web):")
    for p in miss:
        print(f"  · {p:30} {Q[p][0]}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == "gop":
        gop(a[1], a[2])
    elif len(a) >= 2 and a[0] == "quet":
        quet(a[1])
    elif len(a) >= 2 and a[0] == "con-thieu":
        con_thieu(a[1])
    elif len(a) >= 2 and a[0] == "bao-cao":
        bao_cao(a[1], a[2] if len(a) > 2 else None)
    else:
        print(__doc__)
