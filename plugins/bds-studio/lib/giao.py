#!/usr/bin/env python3
"""Gom mọi tập đã render thành một thư mục giao: đánh số theo thứ tự xem, ảnh bìa (khung tiêu đề, ẩn phụ đề)
nhúng vào mp4 + cover/*.jpg, noi-dung.txt (lời thoại + nguồn từng tập).

  python3 -I giao.py <ho-so.json> <thu-muc-out> [-o <thu-muc-giao>] [--at 4.5]

Mặc định thư mục giao: <thu-muc chứa ho-so.json>/giao/<TenDuAn>-video. Chạy lại an toàn: ghi đè bản cũ."""
import argparse, glob, json, os, re, shutil, subprocess, sys, tempfile, unicodedata

HF = ["npx", "--yes", "hyperframes@0.9.92"]
# thứ tự xem: mở màn → vị trí → hiện trạng → sống → hạ tầng → pháp lý → tài chính → so sánh
ORDER = [
    ("tong-quan-du-an", "gioi-thieu-du-an", "Giới thiệu dự án (xem đầu tiên)"),
    ("tong-quan-chu-dau-tu", "chu-dau-tu", "Chủ đầu tư"),
    ("vi-tri", "vi-tri", "Vị trí"),
    ("quy-mo", "quy-mo", "Quy mô"),
    ("hien-trang-quy-mo", "quy-mo", "Quy mô dự án"),
    ("hien-trang-tong-quan", "hien-trang", "Hiện trạng"),
    ("hien-trang-chi-tiet", "hien-trang-chi-tiet", "Hiện trạng chi tiết"),
    ("song-tien-ich", "tien-ich", "Tiện ích quanh nhà"),
    ("song-xanh", "song-xanh", "Sống xanh"),
    ("ha-tang-tong-quan", "ha-tang", "Hạ tầng"),
    ("phap-ly-lo-trinh", "phap-ly", "Pháp lý dự án"),
    ("phap-ly-so-hong", "phap-ly", "Pháp lý"),
    ("phap-ly-giay-to", "phap-ly", "Pháp lý giấy tờ"),
    ("phap-ly-sang-ten", "sang-ten", "Sang tên"),
    ("phap-ly-han-che", "phap-ly-han-che", "Pháp lý cần biết"),
    ("tai-chinh-gia", "gia", "Giá bán"),
    ("tai-chinh-thanh-toan", "thanh-toan", "Phương thức thanh toán"),
    ("tai-chinh-vay", "vay-ngan-hang", "Vay ngân hàng"),
    ("so-sanh-gia-khu-vuc", "so-gia-khu-vuc", "So sánh giá khu vực"),
    ("so-sanh-dau-tu", "dau-tu", "Đầu tư"),
]
RANK = {k: i for i, (k, _, _) in enumerate(ORDER)}


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw)


def dur(p):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).stdout)


def khong_dau(s):
    s = unicodedata.normalize("NFD", s.replace("Đ", "D").replace("đ", "d"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def lines_of(tap):
    """Lời thoại + nguồn của một tập (tập thẻ/bản đồ: scenes.json; tập vị trí 3D: vo_lines.json)."""
    sc = os.path.join(tap, "scenes.json")
    if os.path.exists(sc):
        s = json.load(open(sc))["scenes"]
        src = []
        for x in s:
            t = (x.get("src") or "").strip()
            if t and t not in src:
                src.append(t)
        return [x["vo"] for x in s if x.get("vo")], src
    vl = os.path.join(tap, "vo_lines.json")
    vo = list(json.load(open(vl)).values()) if os.path.exists(vl) else []
    return vo, ["Khoảng cách đường chim bay, thời gian ước tính", "Vị trí điểm đến: © OpenStreetMap contributors"]


def cover(tap, at, dst):
    """Chụp khung tiêu đề với phụ đề ẩn (#caps), không để lại thay đổi trong index.html."""
    idx = os.path.join(tap, "index.html")
    orig = open(idx, encoding="utf-8").read()
    tmp = tempfile.mkdtemp()
    try:
        open(idx, "w", encoding="utf-8").write(orig.replace("</head>", "<style>#caps{display:none!important}</style></head>", 1))
        run(HF + ["snapshot", "--at", str(at), "-o", tmp], cwd=tap)
    finally:
        open(idx, "w", encoding="utf-8").write(orig)
    png = sorted(glob.glob(os.path.join(tmp, "frame-*.png")))
    if not png:
        raise RuntimeError("không chụp được khung bìa: " + tap)
    run(["ffmpeg", "-v", "error", "-y", "-i", png[0], "-q:v", "2", dst])
    shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("hoso"); ap.add_argument("out"); ap.add_argument("-o"); ap.add_argument("--at", type=float, default=4.5)
    a = ap.parse_args()
    hs = json.load(open(a.hoso))
    ten = hs.get("ten", {}).get("v") if isinstance(hs.get("ten"), dict) else hs.get("ten")
    ten = ten or "Du an"
    dst = a.o or os.path.join(os.path.dirname(os.path.abspath(a.hoso)), "giao", re.sub(r"[^A-Za-z0-9]", "", khong_dau(ten)) + "-video")

    taps = []
    for r in sorted(glob.glob(os.path.join(a.out, "*", "renders", "*_fhd.mp4"))):
        tap = os.path.dirname(os.path.dirname(r))
        tid = os.path.basename(tap)
        taps.append((RANK.get(tid, len(ORDER)), tid, tap, r))
    if not taps:
        sys.exit("chưa có tập nào render (<thu-muc-out>/<tap>/renders/*_fhd.mp4)")
    taps.sort()
    meta = {k: (n, t) for k, n, t in ORDER}
    os.makedirs(os.path.join(dst, "cover"), exist_ok=True)
    for f in glob.glob(os.path.join(dst, "*.mp4")) + glob.glob(os.path.join(dst, "cover", "*.jpg")):
        os.remove(f)

    txt = [f"{ten.upper()} - BỘ {len(taps)} VIDEO SALE 9:16 (1080x1920)",
           "Số liệu theo hồ sơ dự án, mỗi số ghi nguồn. Ảnh bìa từng video nằm trong cover/.", ""]
    used = set()
    for i, (_, tid, tap, r) in enumerate(taps, 1):
        slug, nhan = meta.get(tid, (tid, tid))
        if slug in used:
            slug = tid
        used.add(slug)
        name = f"{i:02d}-{slug}"
        jpg = os.path.join(dst, "cover", name + ".jpg")
        cover(tap, a.at, jpg)
        run(["ffmpeg", "-v", "error", "-y", "-i", r, "-i", jpg, "-map", "0", "-map", "1", "-c", "copy",
             "-disposition:v:1", "attached_pic", os.path.join(dst, name + ".mp4")])
        d = dur(r)
        vo, src = lines_of(tap)
        txt.append(f"{name}.mp4  ·  {nhan}  ·  {int(d // 60)}:{int(d % 60):02d}")
        txt.append("Lời thoại:")
        txt += ["  - " + re.sub(r"[\[\]]", "", x) for x in vo]
        if src:
            txt.append("Nguồn:")
            txt += [f"  - {x}" for x in src]
        txt.append("")
        print(f"  {name}.mp4  {d:.0f}s  ← {tid}")
    open(os.path.join(dst, "noi-dung.txt"), "w", encoding="utf-8").write("\n".join(txt))
    size = sum(os.path.getsize(f) for f in glob.glob(os.path.join(dst, "**", "*"), recursive=True) if os.path.isfile(f))
    print(f"→ {dst}  ({len(taps)} video, {size / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
