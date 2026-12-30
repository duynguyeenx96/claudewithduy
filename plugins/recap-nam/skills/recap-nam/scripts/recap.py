#!/usr/bin/env python3
"""Recap năm: ảnh + vài mốc trong năm -> video dọc 1080x1920. Chỉ cần Python 3.9+, FFmpeg, Node 22+.

  recap.py doctor                      kiểm tra máy
  recap.py quet [năm] [thư mục...]     liệt kê project trong năm: tháng làm, số commit, ảnh có sẵn
  recap.py goi-y <thư mục ảnh> [năm]   gom ảnh theo tháng, ra tờ ảnh nhỏ để chọn
  recap.py nhac <file nhạc>            đoán BPM và giây nhạc vào cao trào
  recap.py nghe-thu [thư mục]          xuất 3 bản nhạc tự tạo để nghe rồi chọn
  recap.py dung <recap.json>           sinh project HyperFrames (chưa xuất video)
  recap.py xem <recap.json> 5,8,12     chụp vài khung để kiểm
  recap.py xuat <recap.json>           kiểm lỗi rồi xuất MP4
"""
import array, hashlib, html, json, math, os, random, re, shutil, subprocess, sys, time, wave
from pathlib import Path

HF = "hyperframes@0.8.127"
GSAP = "https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"
GSAP_SHA = "92bb9a96476f983d212a2bc4f54c889039c1696dd4461d40a736860938570fbb"
HERE = Path(__file__).resolve().parent.parent
IMG = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}
VID = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}
T1 = 4.34                                  # giây cú chạm cuối loạt ảnh mở đầu
STUT = [3.57, 3.73, 3.93, 4.17]            # 4 ảnh cuối giật theo nhịp này
SLOT = [(290,340,450,420),(820,330,430,420),(165,800,310,420),(925,790,310,420),(255,1740,420,250),
        (815,1735,420,250),(545,400,360,330),(140,1200,270,360),(945,1220,270,360),(545,170,400,230)]


def die(m): sys.exit("LỖI: " + m)
def run(c, **k): return subprocess.run([str(x) for x in c], capture_output=True, text=True, **k)


def ff(*a):
    r = run(["ffmpeg", "-v", "error", "-y", *a])
    if r.returncode: die("ffmpeg: " + r.stderr.strip()[-400:])


def probe(f):
    r = run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration", "-of", "json", f])
    try: d = json.loads(r.stdout)
    except ValueError: die(f"không đọc được {f}")
    v = next((s for s in d.get("streams", []) if s["codec_type"] == "video"), {})
    return v.get("width", 0), v.get("height", 0), float(d.get("format", {}).get("duration", 0) or 0), \
        any(s["codec_type"] == "audio" for s in d.get("streams", []))


# ---------- doctor
def doctor():
    ok = True
    for name, cmd, fix in [("FFmpeg", ["ffmpeg", "-version"], "macOS: brew install ffmpeg | Windows: winget install ffmpeg | Linux: sudo apt install ffmpeg"),
                           ("Node 22+", ["node", "-v"], "tải tại https://nodejs.org (bản LTS)")]:
        r = run(cmd) if shutil.which(cmd[0]) else None
        good = bool(r and r.returncode == 0)
        if good and cmd[0] == "node": good = int(re.sub(r"\D.*", "", r.stdout.strip().lstrip("v")) or 0) >= 22
        print(("[có]    " if good else "[thiếu] ") + name + ("" if good else "  ->  " + fix)); ok &= good
    sys.exit(0 if ok else 1)


# ---------- quét project
SKIP = {"node_modules", ".git", ".venv", "venv", "dist", "build", "target", "Pods", "DerivedData", "__pycache__", "vendor", ".next", ".cache", "Library"}


def quet(year=None, *roots):
    """Chỉ đọc tên thư mục, dòng đầu README, ngày commit của chính người dùng và tên file ảnh. Không đọc mã nguồn hay nội dung chat."""
    year = int(year or time.localtime().tm_year); dirs = {}
    if roots:
        for r in roots:
            r = Path(r).expanduser().resolve()
            for d in [r, *sorted(x for x in r.glob("*") if x.is_dir() and not x.name.startswith("."))]: dirs[d] = 1
    else:                                       # các thư mục từng mở bằng Claude Code: chỉ lấy trường cwd
        for f in (Path.home()/".claude/projects").glob("*/*.jsonl"):
            if time.localtime(f.stat().st_mtime).tm_year < year: continue
            with open(f, encoding="utf-8", errors="ignore") as h:
                for _, l in zip(range(40), h):
                    m = re.search(r'"cwd":"((?:[^"\\\\]|\\\\.)*)"', l)
                    if m: dirs[Path(json.loads(f'"{m[1]}"'))] = 1; break
        for d in list(dirs):
            if d.is_dir() and d != Path.home() and not (d/".git").exists():
                for x in d.glob("*"):
                    if any((x/f).exists() for f in (".git", "README.md", "package.json", "CLAUDE.md", "Package.swift", "pyproject.toml", "pom.xml", "go.mod", "Cargo.toml")): dirs[x] = 1
    git = {d for d in dirs if (d/".git").exists()}
    dirs = [d for d in dirs if d in git or not (any(p in dirs for p in d.parents if p in git) or any(d in x.parents for x in dirs))]
    good = re.compile(r"screen|preview|demo|cover|poster|thumb|hero|banner|render|final|mockup", re.I); rows = []
    for d in dirs:
        try:
            if not d.is_dir() or d == Path.home() or str(d).startswith(("/private/tmp", "/tmp", "/var")): continue
            months = {}
            if (d/".git").exists():
                me = run(["git", "-C", d, "config", "user.email"]).stdout.strip()
                q = ["git", "-C", d, "log", "--all", f"--since={year}-01-01", f"--until={year}-12-31 23:59:59", "--format=%ad", "--date=format:%m"]
                mine = run(q + [f"--author={me}"]).stdout.split() if me else []
                for x in mine or run(q).stdout.split(): months[int(x)] = months.get(int(x), 0)+1
            else: mine = [1]
            title = "" if mine or not months else "(commit của email khác, hỏi lại có phải project của mình không)"
            for f in ("README.md", "readme.md", "CLAUDE.md"):
                if (d/f).is_file():
                    title += next((l.strip("# ").strip() for l in open(d/f, encoding="utf-8", errors="ignore") if l.startswith("#")), ""); break
            pics = []; seen = 0; rec = [0]*13
            for b, ds, fs in os.walk(d):
                ds[:] = [x for x in ds if x not in SKIP and not x.startswith(".") and not (Path(b)/x/".git").exists()]
                if len(Path(b).relative_to(d).parts) > 4: ds[:] = []
                seen += len(fs)
                for f in fs:
                    p = Path(b)/f
                    try: st = p.stat()
                    except OSError: continue        # liên kết hỏng
                    t = time.localtime(st.st_mtime)
                    if t.tm_year == year:
                        rec[t.tm_mon] += 1
                        if p.suffix.lower() in IMG | VID and st.st_size > 40000: pics.append((not good.search(str(p.relative_to(d))), p.suffix.lower() in VID, -st.st_size, p))
                if seen > 20000: break
            if not months and not any(rec): continue
            first = min(months) if months else next(i for i in range(1, 13) if rec[i])
            top = []; folders = {}
            for g0, v, z, p in sorted(pics):        # mỗi thư mục con tối đa 2 file cho đỡ trùng
                folders[p.parent] = folders.get(p.parent, 0)+1
                if folders[p.parent] <= 2: top.append((v, z, p))
                if len(top) == 5: break
            rows.append((first, d, title, months, top, len(pics)))
        except OSError: continue
    if not rows: die("không thấy project nào trong năm, thử đưa thư mục: recap.py quet 2026 ~/code")
    for first, d, title, months, pics, n in sorted(rows, key=lambda x: (x[0], str(x[1]))):
        print(f"\n[tháng {first}] {d.name}" + (f" - {title}" if title and title != d.name else "") + f"\n  {d}")
        if months: print("  commit theo tháng: " + ", ".join(f"T{m}:{c}" for m, c in sorted(months.items())))
        for v, _, p in pics: print(f"  {'video' if v else 'ảnh  '} {p}")
        if n > len(pics): print(f"  ... còn {n-len(pics)} ảnh/video nữa")


# ---------- gợi ý
def day_of(p):
    """Ngày chụp trong EXIF, không có thì lấy ngày sửa file."""
    with open(p, "rb") as f: m = re.search(rb"(20\d\d):(\d\d):(\d\d) \d\d:\d\d:\d\d", f.read(262144))
    if m and 1 <= int(m[2]) <= 12: return int(m[1]), int(m[2]), int(m[3]), "exif"
    t = time.localtime(p.stat().st_mtime); return t.tm_year, t.tm_mon, t.tm_mday, "ngày file"


def to_jpg(src, dst, vf, q=3):
    src = Path(src)
    if src.suffix.lower() in (".heic", ".heif"):
        if not shutil.which("sips"): die(f"{src.name}: ảnh HEIC chỉ đổi được trên macOS, xuất sang JPG rồi thử lại")
        tmp = Path(dst).with_suffix(".tmp.jpg")
        if run(["sips", "-s", "format", "jpeg", src, "--out", tmp]).returncode: die(f"không đổi được {src.name}")
        ff("-i", tmp, "-vf", vf, "-frames:v", 1, "-q:v", q, dst); tmp.unlink()
    else: ff("-i", src, "-vf", vf, "-frames:v", 1, "-q:v", q, dst)


def goi_y(folder, year=None):
    root = Path(folder).expanduser()
    if not root.is_dir(): die(f"không có thư mục {root}")
    by = {}
    for p in sorted(root.rglob("*")):
        if p.suffix.lower() in IMG and not any(x.startswith(".") for x in p.relative_to(root).parts):
            y, m, d, src = day_of(p)
            if year is None or y == int(year): by.setdefault((y, m), []).append((d, p, src))
    if not by: die("không thấy ảnh nào (jpg, png, webp, heic)" + (f" của năm {year}" if year else ""))
    out = Path.cwd() / "recap-goi-y"; out.mkdir(exist_ok=True)
    for (y, m), L in sorted(by.items()):
        L.sort(key=lambda x: (x[0], str(x[1]))); step = max(1, math.ceil(len(L) / 24)); pick = L[::step][:24]
        tmp = out / "tmp"; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir()
        for i, (_, p, _) in enumerate(pick):
            to_jpg(p, tmp / f"{i:02}.jpg", "scale=240:240:force_original_aspect_ratio=decrease,pad=250:250:(ow-iw)/2:(oh-ih)/2:white,format=yuvj420p")
        sheet = out / f"{y}-{m:02}.jpg"
        ff("-framerate", 1, "-i", tmp / "%02d.jpg", "-vf", f"tile=6x{math.ceil(len(pick)/6)}", "-frames:v", 1, sheet)
        shutil.rmtree(tmp)
        print(f"\nTHÁNG {m}/{y}: {len(L)} ảnh, tờ ảnh nhỏ {sheet} (trái sang phải, trên xuống dưới)")
        for i, (d, p, src) in enumerate(pick): print(f"  {i+1:>2}. ngày {d:02} ({src})  {p}")


# ---------- nhạc
def nhac(f):
    """Nghe năng lượng 100 lần/giây: tự tương quan ra BPM, chỗ to lên rõ nhất ra cao trào."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-t", "240", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout
    a = array.array("h"); a.frombytes(raw[:len(raw)//2*2]); n = 80
    e = [math.sqrt(sum(x*x for x in a[i:i+n])/n) for i in range(0, len(a)-n, n)]
    if len(e) < 1500: die("nhạc quá ngắn, cần ít nhất 15 giây")
    on = [max(0, e[i]-e[i-1]) for i in range(1, len(e))]; mean = sum(on)/len(on); on = [x-mean for x in on]
    def ac(lag):
        lo = int(lag); w = lag-lo
        return sum(on[i]*(on[i+lo]*(1-w)+on[i+lo+1]*w) for i in range(0, len(on)-lo-2))
    best = max((ac(6000/b)+.5*ac(12000/b), b) for b in range(70, 181))[1]
    c = [0]
    for x in e: c.append(c[-1]+x)
    avg = lambda i, j: (c[j]-c[i])/(j-i)
    top = max(avg(i, i+400) for i in range(0, len(e)-400, 50))
    drop = max(range(300, min(len(e)-400, 9000)), key=lambda i: (avg(i, i+300)-avg(i-200, i))*(1 if avg(i, i+400) > .75*top else .3))
    # cao trào thật là chỗ đủ to đầu tiên sau đoạn dâng, rồi bắt vào đúng tiếng trống gần nhất
    drop = next((i for i in range(drop-50, min(drop+400, len(e)-110)) if avg(i, i+100) > .9*top), drop)
    drop = max(range(max(1, drop-20), drop+30), key=lambda i: e[i]-e[i-1])
    print(json.dumps({"bpm": best, "drop": round(drop/100, 2)}))
    print("Số này là đoán. Nghe lại quanh giây đó, lệch thì sửa bpm / drop trong recap.json.")


# ---------- nhạc tự tạo: tổng hợp bằng code, không dùng mẫu âm của ai
MAU = {"house": (124, [(45, 0), (41, 1), (48, 1), (43, 1)]), "lofi": (84, [(50, 0), (43, 1), (48, 1), (45, 0)]), "phonk": (130, [(38, 0), (38, 0), (41, 1), (36, 1)])}
SR = 32000


def tao_nhac(kind, dst, seconds):
    """4 ô nhịp đầu nhẹ, từ ô thứ 5 vào đủ trống. Trả (bpm, giây vào)."""
    if kind not in MAU: die(f"nhạc mẫu chỉ có: {', '.join(MAU)}")
    bpm, ch = MAU[kind]; beat = 60/bpm; nb = int(beat*SR)*4; r = random.Random(3); hz = lambda m: 440*2**((m-69)/12)
    def add(b, at, w, g):
        i0 = int(at*nb/4)
        for i, v in enumerate(w):
            if i0+i >= nb: break
            b[i0+i] += v*g
    def tone(f, d, dec, kindw):
        o = []
        for i in range(int(d*SR)):
            t = i/SR; p = f*t % 1; a = min(1, i/200)*math.exp(-t*dec)*min(1, (int(d*SR)-i)/400)
            o.append(a*(math.sin(2*math.pi*p)+.35*math.sin(4*math.pi*p) if kindw == "ep" else math.tanh(2.2*math.sin(2*math.pi*p)) if kindw == "bass" else (math.sin(2*math.pi*p)+.6*math.sin(2*math.pi*f*1.48*t))*.7))
        return o
    ph = 0; kick = []
    for i in range(int(.32*SR)):
        t = i/SR; ph += 2*math.pi*(48+130*math.exp(-t*34))/SR; kick.append(math.sin(ph)*math.exp(-t*9))
    def noise(d, dec, hp):
        o = []; l = 0
        for i in range(int(d*SR)): x = r.uniform(-1, 1); o.append((x-l*hp)*math.exp(-i/SR*dec)); l = x
        return o
    hat, ohat, clap = noise(.05, 90, .95), noise(.2, 18, .95), noise(.16, 24, .5)
    def bar(root, major, full):
        b = [0.0]*nb; notes = [root+12, root+12+(4 if major else 3), root+19, root+24+(-1 if major else -2)]
        for at in ([0, 1.5, 3] if kind == "house" else [0, 2.5] if kind == "lofi" else []):
            for m in notes: add(b, at, tone(hz(m+12), beat*(1.2 if kind == "house" else 2.2), 4 if kind == "house" else 1.6, "ep"), .10 if full else .13)
        if kind == "phonk":
            for at, m in [(0, 24), (.75, 24), (1.5, 27), (2, 24), (2.75, 31), (3.5, 29)]: add(b, at, tone(hz(root+m+12), .28, 12, "bell"), .22)
        if not full: return b
        for at in ([0, 1, 2, 3] if kind == "house" else [0, 2.5] if kind == "lofi" else [0, .75, 2, 2.5]): add(b, at, kick, .95)
        for at in (1, 3): add(b, at, clap, .32)
        for j in range(8 if kind != "phonk" else 16): add(b, j*(4/(8 if kind != "phonk" else 16)), hat, .13 if j % 2 else .08)
        if kind == "house":
            for j in range(4): add(b, j+.5, ohat, .12)
        for at, d in ([(.5, .4), (1.5, .4), (2.5, .4), (3.5, .4)] if kind == "house" else [(0, 1.4), (2.5, 1)] if kind == "lofi" else [(0, .7), (.75, 1), (2, .45), (2.5, 1.3)]):
            add(b, at, tone(hz(root-(0 if kind != "phonk" else 0)), d*beat, 1.2, "bass"), .42)
        return b
    soft = [bar(*c, False) for c in ch]; full = [bar(*c, True) for c in ch]; n = math.ceil(seconds*SR/nb)+1
    out = array.array("h")
    conv = lambda b: array.array("h", (int(30000*math.tanh(v*1.1)) for v in b))
    S, F = [conv(b) for b in soft], [conv(b) for b in full]
    for i in range(max(n, 8)): out += (S if i < 4 else F)[i % 4]
    with wave.open(str(dst), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(out.tobytes())
    return 60*SR*4/nb, 4*nb/SR


def nghe_thu(folder="."):
    d = Path(folder).expanduser(); d.mkdir(parents=True, exist_ok=True)
    for k in MAU:
        f = d/f"nhac-mau-{k}.wav"; b, t = tao_nhac(k, f, 24); print(f"{f}  ({b:.0f} BPM, vào trống ở giây {t:.1f})")


# ---------- dựng
class B:
    def __init__(s, cfg):
        s.base = Path(cfg).expanduser().resolve()
        if not s.base.is_file(): die(f"không có {s.base}")
        try: s.c = json.loads(s.base.read_text("utf-8"))
        except ValueError as e: die(f"recap.json sai cú pháp: {e}")
        s.dir = s.base.parent; s.out = s.dir / (s.base.stem + "-project"); s.a = s.out / "assets"

    def path(s, x):
        p = Path(os.path.expanduser(x)); p = p if p.is_absolute() else s.dir / p
        if not p.is_file(): die(f"không thấy file {p}")
        return p

    def spec(s, x): return {"file": x} if isinstance(x, str) else dict(x)

    def pic(s, x):
        """Ảnh bay quanh: thu về tối đa 1000px, trả (đường dẫn, rộng, cao)."""
        p = s.path(x); k = "i" + hashlib.md5(str(p).encode()).hexdigest()[:10]
        if k not in s.cache:
            d = s.a / f"{k}.jpg"
            to_jpg(p, d, "scale=min(1000\\,iw):min(1000\\,ih):force_original_aspect_ratio=decrease,format=yuvj420p"); s.cache[k] = (f"assets/{k}.jpg", *probe(d)[:2])
        return s.cache[k]

    def media(s, x, name, vf, dur):
        """Ảnh hoặc video cho khung giữa / giao diện app, trả (thẻ file, là video, rộng, cao)."""
        x = s.spec(x); p = s.path(x["file"]); vid = p.suffix.lower() in VID
        d = s.a / (name + (".mp4" if vid else ".jpg"))
        if vid:
            sp = float(x.get("nhanh", 1)); tu = float(x.get("tu", 0)); L = probe(p)[2]
            den = min(float(x.get("den", L)), tu + dur*sp + .5, L)
            if den <= tu: die(f"{p.name}: đoạn tu/den không hợp lệ")
            ff("-ss", tu, "-t", den-tu, "-i", p, "-an", "-vf", f"{vf},setsar=1,setpts=(PTS-STARTPTS)/{sp},fps=30,tpad=stop_mode=clone:stop_duration={dur+1}",
               "-t", dur+.2, "-c:v", "libx264", "-preset", "veryfast", "-crf", 17, "-g", 15, "-pix_fmt", "yuv420p", d)
        else: to_jpg(p, d, vf + ",format=yuvj420p", 2)
        return (f"assets/{name}{d.suffix}", vid, *probe(d)[:2])

    def tag(s, m, i, t, d, cls=""):
        f, vid = m[0], m[1]
        return f'<video id="{i}" class="{cls}" src="{f}" muted playsinline data-start="{t:.3f}" data-duration="{d:.3f}" data-media-start="0" data-track-index="2"></video>' if vid \
            else f'<img id="{i}" class="{cls}" src="{f}" alt="">'

    # --- tiếng mở đầu tự tổng hợp, không dùng mẫu âm của ai
    def synth(s, times, dst):
        sr = 44100; N = int(sr*(T1+1.3)); x = [0.0]*N; r = random.Random(7)
        for t in times:
            i0 = int(t*sr); f = r.uniform(900, 1700)
            for i in range(1300):
                if i0+i < N: x[i0+i] += math.exp(-i/170)*(.75*r.uniform(-1, 1)+.55*math.sin(2*math.pi*f*i/sr))
        lp = 0.0; n1 = int(T1*sr)
        for i in range(n1):
            u = i/n1; k = .01+.35*u**3; lp += k*(r.uniform(-1, 1)-lp); x[i] += 1.9*u**1.6*lp
        ph = 0.0
        for i in range(N-n1):
            t = i/sr; ph += 2*math.pi*(42+95*math.exp(-t*16))/sr
            x[n1+i] += .85*math.exp(-t*4.2)*math.sin(ph)+.35*math.exp(-t*26)*r.uniform(-1, 1)
        pk = max(map(abs, x)); y = array.array("h", (int(29000*math.tanh(1.5*v/pk)/math.tanh(1.5)) for v in x))
        with wave.open(str(dst), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(y.tobytes())

    def build(s):
        c = s.c; esc = lambda t: "<br>".join(html.escape(q) for q in str(t).split("\n")); s.cache = {}
        nam = int(c.get("nam", time.localtime().tm_year)); CH = c.get("moc") or die("recap.json chưa có mốc nào (moc)")
        if nam % 10 == 9: die("chưa hỗ trợ năm tận cùng bằng 9")
        if not 3 <= len(CH) <= 14: die(f"nên có 3 đến 14 mốc, đang có {len(CH)}")
        mau = c.get("mau", "#b8431a"); nen = c.get("nen", "#efeee7")
        for m in (mau, nen):
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", m): die(f"màu {m} phải dạng #RRGGBB")
        mu = c.get("nhac"); mu = s.spec(mu) if mu else None
        if mu and mu.get("mau"):
            f = s.dir/f'.nhac-{mu["mau"]}.wav'; mu["bpm"], mu["drop"] = tao_nhac(mu["mau"], f, 150); mu["file"] = str(f); mu["tam"] = f
        BAR = 240/float((mu or {}).get("bpm", 110))
        while BAR < 1.7: BAR *= 2
        while BAR > 3.2: BAR /= 2
        shutil.rmtree(s.a, ignore_errors=True); s.a.mkdir(parents=True)
        for f in (HERE/"fonts").glob("*.ttf"): shutil.copy(f, s.a)
        g = Path.home()/".cache/recap-nam/gsap.min.js"
        if not g.exists():
            g.parent.mkdir(parents=True, exist_ok=True)
            if run(["curl", "-sfL", GSAP, "-o", g]).returncode: die("không tải được GSAP, kiểm tra mạng")
        if hashlib.sha256(g.read_bytes()).hexdigest() != GSAP_SHA: g.unlink(); die("file GSAP tải về không khớp, chạy lại")
        shutil.copy(g, s.a)
        J = []; H = []
        # clip có tiếng chen giữa mở đầu và phần recap
        t = T1; clips = []
        for i, x in enumerate(c.get("clip", [])):
            x = s.spec(x); p = s.path(x["file"]); L = probe(p); tu = float(x.get("tu", 0)); d = float(x.get("den", L[2]))-tu
            if d <= 0: die(f"clip {p.name}: tu/den không hợp lệ")
            ff("-ss", tu, "-t", d, "-i", p, "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30", "-c:v", "libx264", "-preset", "veryfast",
               "-crf", 17, "-g", 30, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", 48000, s.a/f"clip{i}.mp4")
            clips.append(f'<video class="full" id="clip{i}" src="assets/clip{i}.mp4" playsinline {"data-has-audio=" + chr(34) + "true" + chr(34) if L[3] else "muted"} data-start="{t:.3f}" data-duration="{d:.3f}" data-media-start="0" data-track-index="1" data-volume="1"></video>'); t += d
        T0 = t; LEN = [max(1, int(m.get("nhip", 2 if m.get("app") else 1))) for m in CH]; n = len(CH)
        CS = [T0+sum(LEN[:i])*BAR for i in range(n+1)]; X0 = CS[n]; END = round(X0+max(5.0, 2.5*BAR), 2); W = X0-T0
        fit = lambda im, w, h: tuple(round(v*min(w/im[1], h/im[2])) for v in im[1:])
        rnd = random.Random(nam)
        # mở đầu: chồng ảnh lướt nhanh, đi ngược từ cuối năm về đầu năm
        main = [a for m in CH for a in m.get("anh", [])]
        extra = [a for a in c.get("mo_dau", []) if a not in main]
        for m in CH:                               # ảnh giao diện app cũng cho vào loạt ảnh mở đầu
            for x in (m.get("app") or {}).values():
                f = s.spec(x)["file"]
                if Path(f).suffix.lower() in IMG: extra.append(f)
        seq = main[::-1]; rnd.shuffle(extra)
        for i, a in enumerate(extra): seq.insert(int((i+.5)*max(1, len(seq))/len(extra)), a)
        if len(seq) < 6: die("cần ít nhất 6 ảnh (moc[].anh cộng mo_dau) cho phần mở đầu")
        while len(seq) < 34: seq = seq + seq
        seq = seq[:52]; body = seq[:-4]
        w = [.2*(.062/.2)**(i/(len(body)-1)) for i in range(len(body))]; k = STUT[0]/sum(w); times = []; q = 0
        for x in w: times.append(q); q += x*k
        times += STUT
        for i, (a, q) in enumerate(zip(seq, times)):
            im = s.pic(a); iw, ih = fit(im, 900, 1240); dx, dy, r = rnd.randint(-60, 60), rnd.randint(-110, 110), rnd.uniform(-5, 5)
            H.append(f'<img class="p" id="p{i}" src="{im[0]}" alt="" style="width:{iw}px;height:{ih}px;left:{540-iw//2+dx}px;top:{960-ih//2+dy}px">')
            J.append(f'tl.set("#p{i}",{{opacity:1,rotation:{r:.1f}}},{q:.3f});tl.fromTo("#p{i}",{{scale:1.07}},{{scale:1,duration:.18,ease:"power2.out",immediateRender:false}},{q:.3f});')
        pile = "\n".join(H); H = []
        # ảnh bay quanh khung giữa; tới mốc có app thì dọn hết
        app = [bool(m.get("app")) for m in CH]; items = []
        for i, m in enumerate(CH):
            if app[i]: continue
            A = m.get("anh", []); A = A[:6*LEN[i]]
            if not m.get("nen") and len(A) > 1: A = A[1:]
            stop = next((CS[j] for j in range(i+1, n) if app[j]), None)
            items += [(CS[i]+j*LEN[i]*BAR/len(A)+(.12 if i == 0 and j == 0 else 0), a, stop) for j, a in enumerate(A)]
        N = len(items)
        for i, (q, a, stop) in enumerate(items):
            im = s.pic(a); sl = SLOT[i % 10]; f = .88+.12*min(1, (q-T0)/8); x = 540+(sl[0]-540)*f; y = 1000+(sl[1]-1000)*f
            iw, ih = fit(im, sl[2], sl[3]); r = rnd.uniform(-3, 3)
            H.append(f'<img class="q" id="q{i}" src="{im[0]}" alt="" style="width:{iw}px;height:{ih}px;left:{x-iw/2:.0f}px;top:{y-ih/2:.0f}px">')
            J.append(f'tl.fromTo("#q{i}",{{opacity:0,scale:.86,y:26,rotation:{r:.1f}}},{{opacity:1,scale:1,y:0,duration:.34,ease:"power3.out"}},{q:.3f});')
            o = items[i+10][0]-.05 if i+10 < N else X0+max(0, i-(N-10))*BAR/8
            if stop: o = min(o, stop-.12)
            J.append(f'tl.to("#q{i}",{{opacity:0,scale:.94,duration:.3,ease:"power1.in"}},{max(o, q+.36):.3f});')
        photos = "\n".join(H)
        # khung giữa
        cover = "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920"; heroes = ""; last = None
        for i, m in enumerate(CH):
            src = m.get("nen") or (m.get("anh") or [None])[0]
            if app[i] or not src: continue
            end = next((CS[j] for j in range(i+1, n) if not app[j] and (CH[j].get("nen") or CH[j].get("anh"))), END)
            md = s.media(src, f"nen{i}", cover, min(end, END)-CS[i]+.4)
            heroes += f'<div class="hero" id="h{i}">{s.tag(md, f"hm{i}", CS[i], min(end+.35, END)-CS[i], "fill")}</div>'
            back = i and app[i-1]
            if last is None: J.append(f'tl.set("#h{i}",{{opacity:1}},{max(0, CS[i]-.03):.3f});')
            elif back: J.append(f'tl.set("#h{i}",{{opacity:1}},{CS[i]-.03:.3f});')
            else: J.append(f'tl.fromTo("#h{i}",{{opacity:0,scale:1.08}},{{opacity:1,scale:1,duration:.3,ease:"power2.out"}},{CS[i]:.3f});')
            last = i
        ket = c.get("ket", {})
        if ket.get("nen"):
            md = s.media(ket["nen"], "ket", cover+",eq=brightness=-0.03", END-X0)
            heroes += f'<div class="hero" id="hk">{s.tag(md, "hkm", X0, END-X0, "fill")}</div>'
            J.append(f'tl.fromTo("#hk",{{opacity:0}},{{opacity:1,duration:.4,ease:"power1.inOut"}},{X0:.3f});')
        vis = [not a for a in app]+[True]
        J.append(f'tl.set(["#card","#year"],{{opacity:{int(vis[0])}}},{T0:.3f});')
        for i in range(1, n+1):
            if vis[i] and not vis[i-1]: J.append(f'tl.to(["#card","#year"],{{opacity:1,duration:.25,ease:"power1.out"}},{CS[i]-.02:.3f});')
            if vis[i-1] and not vis[i]: J.append(f'tl.to(["#card","#year"],{{opacity:0,duration:.2,ease:"power1.in"}},{CS[i]-.14:.3f});')
        # giao diện app: mac (cả màn hình), cua_so (ảnh cửa sổ), iphone
        ui = ""
        for i, m in enumerate(CH):
            if not app[i]: continue
            A = m["app"]; a = CS[i]; d = LEN[i]*BAR; ids = []; two = bool(A.get("iphone") and (A.get("mac") or A.get("cua_so")))
            show = lambda e, y, q: J.append(f'tl.fromTo("#{e}",{{opacity:0,y:{y}}},{{opacity:1,y:0,duration:.4,ease:"power3.out"}},{q:.3f});')
            big = A.get("mac") or A.get("cua_so")
            if big:
                md = s.media(big, f"ui{i}", "scale=1920:-2:flags=lanczos", d); o = s.spec(big); mac = bool(A.get("mac"))
                w0 = 1012 if mac else 1020; h = min(round(w0*md[3]/md[2]), 1180); top = 760-h//2; e = f"big{i}"; ids.append(e)
                inner = f'<div class="scr" style="width:{w0}px;height:{h}px"><div class="z" id="z{i}">{s.tag(md, f"um{i}", a, d, "fill")}</div></div>'
                z, ch = o.get("zoom"), o.get("cham")
                if z:
                    J.append(f'tl.set("#z{i}",{{transformOrigin:"{float(z.get("x",50))}% {float(z.get("y",50))}%"}},0);tl.fromTo("#z{i}",{{scale:1}},{{scale:{float(z.get("muc",1.4))},duration:.5,ease:"power2.inOut"}},{a+float(z["luc"]):.3f});')
                if ch:
                    inner += f'<div class="ring" id="r{i}" style="left:{w0*float(ch["x"])/100-73+(14 if mac else 0):.0f}px;top:{h*float(ch["y"])/100-73+(14 if mac else 0):.0f}px"></div>'
                    J.append(f'tl.fromTo("#r{i}",{{opacity:.9,scale:.35}},{{opacity:0,scale:1.5,duration:.6,ease:"power2.out",immediateRender:false}},{a+float(ch["luc"]):.3f});')
                ui += f'<div class="ui" id="{e}" style="left:{20 if mac else 30}px;top:{top}px"><div class="{"lap" if mac else "win"}" id="in{i}" style="width:{w0+28 if mac else w0}px;height:{h+28 if mac else h}px">{inner}{"<div class=base style=top:" + str(h+28) + "px></div>" if mac else ""}</div></div>'
                show(e, 70, a)
                if two: J.append(f'tl.to("#in{i}",{{y:{130-top},duration:.45,ease:"power3.inOut"}},{a+d*.42:.3f});')
            if A.get("iphone"):
                q = a+(d*.46 if two else 0); md = s.media(A["iphone"], f"ip{i}", "scale=900:-2:flags=lanczos", a+d-q)
                h = 827 if two else 1220; w1 = round(h*md[2]/md[3]); w1 = min(w1, 900)
                ui += f'<div class="ui ip" id="ip{i}" style="left:{986-w1 if two else 540-w1//2}px;top:{560 if two else 160}px;width:{w1}px;height:{h}px">{s.tag(md, f"ipm{i}", q, a+d-q, "fill")}</div>'
                show(f"ip{i}", 260, q); ids.append(f"ip{i}")
            if not ids: die(f'mốc "{m.get("chu")}": app cần mac, cua_so hoặc iphone')
            for e in ids: J.append(f'tl.to("#{e}",{{opacity:0,duration:.14,ease:"power1.in"}},{a+d-.14:.3f});')
        # nhãn mốc và số ngày
        DAY = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]; tot = 366 if nam % 4 == 0 else 365
        days = []
        for m in CH:
            th = int(m.get("thang", 0))
            if not 1 <= th <= 12: die(f'mốc "{m.get("chu")}": thang phải từ 1 đến 12')
            days.append(DAY[th-1]+min(int(m.get("ngay", 1)), 31)+(1 if tot == 366 and th > 2 else 0))
        for i in range(1, n):
            if days[i] < days[i-1]: die(f'mốc "{CH[i].get("chu")}" đứng sau mốc muộn hơn, xếp lại theo thời gian')
        caps = ""
        for i, m in enumerate(CH):
            chu = str(m.get("chu", "")).strip() or die("có mốc thiếu chu"); phu = str(m.get("phu", "")).strip()
            lines = chu.split("\n"); L = max(map(len, lines)); fs = min(56, int(56*27/L)) if L > 27 else 56
            if fs < 38 or len(lines) > 2 or (len(lines) == 2 and phu): die(f'chữ mốc "{chu}" quá dài, tối đa khoảng 38 ký tự mỗi dòng, 2 dòng')
            two = len(lines) == 2 or phu; a = CS[i]; d = LEN[i]*BAR; nd = days[i+1] if i < n-1 else tot
            ps = f'<small style="font-size:{min(42, int(42*36/len(phu)))}px">{esc(phu)}</small>' if phu else ""
            caps += f'<div class="cap{" two" if two else ""}" id="c{i}"><span class="m">THÁNG {int(m["thang"])}<em class="d">{days[i]}/{tot}</em></span><span class="h" style="font-size:{fs}px">{esc(chu)}</span>{ps}</div>\n'
            J.append(f'tl.fromTo("#c{i}",{{opacity:0,y:34}},{{opacity:1,y:0,duration:.26,ease:"power3.out"}},{a:.3f});tl.to("#c{i}",{{opacity:0,y:-24,duration:.14,ease:"power2.in"}},{a+d-.14:.3f});')
            J.append(f'tl.fromTo(day,{{v:{days[i]}}},{{v:{nd},duration:{d-.02:.4f},ease:"none",onUpdate:show,immediateRender:false}},{a:.3f});')
        k1, k2 = str(ket.get("dong1", c.get("ten", ""))), str(ket.get("dong2", ""))
        if not k2: k1, k2 = "", k1
        cend = f'<div class="cap" id="cend">{f"<span class=m>{esc(k1)}</span>" if k1 else ""}<span class="h" style="font-size:{min(56, int(56*27/max(1, len(k2))))}px">{esc(k2)}</span></div>' if k2 else ""
        if cend: J.append(f'tl.fromTo("#cend",{{opacity:0,y:34}},{{opacity:1,y:0,duration:.35,ease:"power3.out"}},{X0+BAR:.3f});')
        # tiếng
        aud = ""; sf = c.get("sfx")
        if sf:
            sf = s.spec(sf); off = float(sf.get("cham", T1))-T1; p = s.path(sf["file"])
            pre = ["-ss", off] if off >= 0 else []; dl = f"adelay={int(-off*1000)}:all=1," if off < 0 else ""
            ff(*pre, "-i", p, "-af", f"{dl}alimiter=limit=0.9,afade=t=out:st={T1+.2}:d=1.1", "-t", T1+1.3, "-ar", 48000, s.a/"sfx.wav")
        else: s.synth(times, s.a/"sfx.wav")
        aud += f'<audio id="sfx" src="assets/sfx.wav" data-start="0" data-duration="{T1+1.25:.2f}" data-track-index="10" data-volume="1"></audio>\n'
        if mu:
            p = s.path(mu["file"]); need = END-T1; off = float(mu.get("drop", 0))-(T0-T1); v = float(mu.get("to", .56)); r0 = T0-T1
            pre = ["-ss", off] if off > 0 else []; dl = f"adelay={int(-off*1000)}:all=1," if off < 0 else ""
            if probe(p)[2]-max(off, 0) < need-1: print("Lưu ý: nhạc ngắn hơn video, đoạn cuối sẽ im.")
            vol = f"volume='if(lt(t,{max(0, r0-.12):.3f}),{v*.3:.3f},{v})':eval=frame" if r0 > .2 else f"volume={v}"
            ff(*pre, "-i", p, "-af", f"{dl}{vol},afade=t=in:d=0.05,afade=t=out:st={need-1.8:.2f}:d=1.75", "-t", need, "-ar", 48000, s.a/"nhac.wav")
            if mu.get("tam"): mu["tam"].unlink()
            aud += f'<audio id="music" src="assets/nhac.wav" data-start="{T1}" data-duration="{need:.2f}" data-track-index="11" data-volume="1"></audio>'
        else: print("Lưu ý: chưa có nhạc, phần recap sẽ không có tiếng.")
        P, d6, d7 = str(nam)[:3], str(nam)[3], str(nam+1)[3]; al = "data-layout-allow-overlap data-layout-allow-overflow data-layout-allow-occlusion"; js = "\n".join(J)
        (s.out/"index.html").write_text(f'''<!doctype html>
<html lang="vi"><head><meta charset="UTF-8"><meta name="viewport" content="width=1080, height=1920"><title>Recap {nam}</title>
<script src="assets/gsap.min.js"></script>
<style>
@font-face{{font-family:"Anton";src:url(assets/Anton.ttf)}}
@font-face{{font-family:"BVP";font-weight:700;src:url(assets/BeVietnamPro-Bold.ttf)}}
@font-face{{font-family:"BVP";font-weight:800;src:url(assets/BeVietnamPro-ExtraBold.ttf)}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1080px;height:1920px;overflow:hidden;background:{nen}}}
#root{{position:relative;width:100%;height:100%;overflow:hidden;background:{nen};font-family:"BVP",sans-serif}}
.lay{{position:absolute;inset:0}}
.p,.q{{position:absolute;display:block;opacity:0;border-radius:10px;box-shadow:0 14px 40px rgba(20,18,12,.28)}}
#card{{position:absolute;inset:0;overflow:hidden;opacity:0;background:#111;box-shadow:0 30px 90px rgba(20,18,12,.4)}}
#shade{{position:absolute;inset:0;background:linear-gradient(rgba(0,0,0,0) 35%,rgba(0,0,0,.62) 54%,rgba(0,0,0,.62) 74%,rgba(0,0,0,.35) 100%)}}
.fill{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}.hero{{position:absolute;inset:0;opacity:0}}
.full{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}
#year{{position:absolute;left:0;top:1050px;width:1080px;height:218px;display:flex;justify-content:center;font:210px/218px "Anton";color:#fff;opacity:0;text-shadow:0 6px 30px rgba(0,0,0,.45)}}
#dg{{position:relative;width:97px;height:218px}}#dg span{{position:absolute;left:0;top:0;display:block;width:97px;height:218px}}
.d{{font-style:normal;color:#6b6860;margin-left:18px;font-variant-numeric:tabular-nums}}
.cap{{position:absolute;left:90px;top:1448px;width:900px;height:140px;display:flex;flex-direction:column;align-items:center;justify-content:center;background:#fff;border-radius:26px;opacity:0;box-shadow:0 16px 46px rgba(20,18,12,.3)}}
.cap.two{{top:1408px;height:214px}}.m{{font-weight:800;font-size:30px;line-height:38px;color:{mau}}}
.h{{font-weight:800;line-height:1.25;color:#1b1a17;white-space:nowrap;text-align:center}}.cap small{{font-weight:700;line-height:1.45;color:#4a4843;white-space:nowrap}}
.ui{{position:absolute;opacity:0}}.win .scr{{border-radius:26px;box-shadow:0 24px 70px rgba(20,18,12,.32)}}
.ip{{border-radius:58px;overflow:hidden;border:9px solid #0b0b0c;background:#0b0b0c;box-shadow:0 24px 70px rgba(20,18,12,.36)}}
.lap{{position:relative;background:#0b0b0c;border-radius:30px 30px 8px 8px;box-shadow:0 30px 80px rgba(20,18,12,.32)}}.win{{position:relative}}
.lap .scr{{position:absolute;left:14px;top:14px;border-radius:16px 16px 0 0}}.scr{{position:relative;overflow:hidden}}.z{{position:absolute;inset:0}}
.base{{position:absolute;left:-14px;width:1068px;height:24px;background:#b9bab8;border-radius:3px 3px 22px 22px}}
.ring{{position:absolute;width:146px;height:146px;border-radius:50%;border:7px solid #1f74e8;opacity:0}}
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{END}" data-width="1080" data-height="1920">
<div class="lay" id="pile">{pile}</div>
<div id="card">{heroes}<div id="shade"></div></div>
<div class="lay" id="photos">{photos}</div>
<div id="year" {al}><span>{P}</span><div id="dg"><span id="d6" {al}>{d6}</span><span id="d7" {al}>{d7}</span></div></div>
{ui}
{caps}{cend}
{chr(10).join(clips)}
{aud}
</div>
<script>
const tl=gsap.timeline({{paused:true}});const day={{v:{days[0]}}},els=[...document.querySelectorAll(".d")];
const show=()=>{{const s=Math.round(day.v)+"/{tot}";els.forEach(e=>e.textContent=s)}};
{js}
tl.set("#pile",{{opacity:0}},{T1});
tl.fromTo("#card",{{scale:.57,y:40}},{{scale:.45,y:40,duration:.4,ease:"expo.out"}},{T0:.3f});
tl.to("#card",{{scale:1,y:0,duration:{W-.42:.3f},ease:"sine.in"}},{T0+.41:.3f});
tl.fromTo("#year",{{scale:1.5}},{{scale:1,duration:.4,ease:"expo.out"}},{T0:.3f});
tl.fromTo("#d7",{{y:178}},{{y:158,duration:{W+BAR/2-.03:.3f},ease:"none"}},{T0:.3f});
tl.fromTo("#d6",{{y:0}},{{y:-34,duration:{W+BAR/2-.03:.3f},ease:"none"}},{T0:.3f});
tl.to("#d7",{{y:0,duration:.75,ease:"power3.inOut"}},{X0+BAR/2:.3f});
tl.to("#d6",{{y:-210,opacity:0,duration:.75,ease:"power3.inOut"}},{X0+BAR/2:.3f});
window.__timelines=window.__timelines||{{}};window.__timelines["main"]=tl;tl.seek(0);
</script></body></html>''', "utf-8")
        (s.out/"package.json").write_text(json.dumps({"name": "recap-nam", "private": True, "scripts": {"check": f"npx --yes {HF} check", "render": f"npx --yes {HF} render"}}))
        (s.out/"meta.json").write_text(json.dumps({"id": "recap-nam", "name": f"Recap {nam}"}))
        print(f"Xong project {s.out}\nVideo dài {END:.1f} giây, {n} mốc, mở đầu {len(seq)} lượt ảnh.")
        for i, m in enumerate(CH): print(f'  {CS[i]:6.2f}s  tháng {m["thang"]}: ' + str(m["chu"]).replace("\n", " "))
        print(f"  {X0:6.2f}s  {nam} -> {nam+1}")

    def hf(s, *a):
        npx = shutil.which("npx") or die("chưa có Node, chạy: recap.py doctor")
        return subprocess.run([npx, "--yes", HF, *map(str, a)], cwd=s.out)


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"): print(__doc__); return
    k, r = a[0], a[1:]
    if k == "doctor": doctor()
    if k not in ("quet", "goi-y", "nhac", "nghe-thu", "dung", "xem", "xuat"): die(f"không có lệnh {k}")
    if k == "quet": quet(*r); return
    if not r and k != "nghe-thu": die("thiếu đường dẫn")
    for t in ("ffmpeg", "ffprobe"):
        if not shutil.which(t): die("chưa có FFmpeg, chạy: recap.py doctor")
    if k == "goi-y": goi_y(*r[:2])
    elif k == "nghe-thu": nghe_thu(*r[:1])
    elif k == "nhac": nhac(Path(r[0]).expanduser())
    else:
        b = B(r[0])
        if k == "dung": b.build(); return
        if not (b.out/"index.html").exists(): b.build()
        if k == "xem": sys.exit(b.hf("snapshot", "--at", r[1] if len(r) > 1 else "3,6,10,15,20").returncode)
        if b.hf("check").returncode: die("bước kiểm tra báo lỗi, xem ở trên; chưa xuất video")
        out = b.dir/f"{b.base.stem}.mp4"; i = 2
        while out.exists(): out = b.dir/f"{b.base.stem}-{i}.mp4"; i += 1
        if b.hf("render", "--output", out, "--fps", 30).returncode or not out.exists(): die("xuất video không thành công")
        print("Video:", out)


if __name__ == "__main__": main()
