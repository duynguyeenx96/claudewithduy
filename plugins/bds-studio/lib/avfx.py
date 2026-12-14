#!/usr/bin/env python3
"""Giọng đọc, phụ đề và âm thanh hiệu ứng dùng chung cho cards.py và map2d.py.

Mỗi cảnh trong scenes.json có "vo": "lời sale nói" → tự sinh vo_<id>.wav bằng ZeroTTS (chỉ sinh lại câu đổi chữ),
cảnh dài ra theo câu đọc, phụ đề hiện theo câu (3–6 chữ một lần, chữ sáng dần theo lời). Không có âm thanh hiệu ứng (người dùng không muốn).
Giọng: scenes.json "voice_name" (mặc định baotrang). Python có zerotts: biến PYTTS, không có thì chạy setup_tts.sh.
"""
import hashlib, json, os, re, subprocess

LIB = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(os.path.dirname(LIB), "skills", "vi-tri")


def _py():
    p = os.environ.get("PYTTS")
    if p:
        return p
    out = subprocess.run(["bash", os.path.join(SK, "scripts", "setup_tts.sh")], capture_output=True, text=True).stdout
    return out.strip().splitlines()[-1].replace("READY ", "").strip()


def probe(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                                capture_output=True, text=True).stdout.strip())


MARK = re.compile(r"\[([^\]]+)\]")


def say(text):
    """Lời để đọc / làm phụ đề: bỏ dấu [tên] (dấu chỉ dùng để canh lúc cắm pin)."""
    return MARK.sub(r"\1", text)


def word_times(text, t0, dur):
    toks = say(text).split()
    w = [len(x) + (6 if x[-1] in ".!?" else 3 if x[-1] in ",;:" else 0) + 1 for x in toks]
    tot, acc, times = sum(w) or 1, 0, []
    for x in w:
        times.append(t0 + dur * acc / tot)
        acc += x
    return toks, times


_WM = None


def _nw(x):
    import unicodedata
    x = unicodedata.normalize("NFD", x.lower().replace("đ", "d"))
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in x if unicodedata.category(c) != "Mn"))


def heard(pdir, sid, text):
    """Mốc bắt đầu thật của từng chữ trong vo_<id>.wav (Whisper, nếu máy có). Lưu cache theo nội dung câu."""
    global _WM
    wav = os.path.join(pdir, "assets", "audio", f"vo_{sid}.wav")
    cp = os.path.join(pdir, "assets", "audio", f"words_{sid}.json")
    h = hashlib.md5((say(text) + str(os.path.getmtime(wav))).encode()).hexdigest()[:12]
    if os.path.exists(cp):
        c = json.load(open(cp))
        if c.get("h") == h:
            return c["w"]
    try:
        import whisper  # noqa
    except Exception:  # noqa
        return None
    import warnings
    warnings.filterwarnings("ignore")
    if _WM is None:
        _WM = whisper.load_model(os.environ.get("WHISPER_MODEL", "small"))
    r = _WM.transcribe(wav, language="vi", fp16=False, word_timestamps=True, initial_prompt=say(text))
    w = [[x["word"].strip(), round(x["start"], 3)] for sg in r["segments"] for x in sg["words"]]
    json.dump({"h": h, "w": w}, open(cp, "w"), ensure_ascii=False)
    return w


def mark_times(s, tm, vlen, pdir=None):
    """Thời điểm giọng đọc tới từng [tên] trong lời của cảnh (theo thứ tự xuất hiện).
    Có Whisper thì canh theo chữ nghe được; không thì chia theo độ dài chữ."""
    if s["id"] not in vlen:
        return []
    t0 = vo_start(s, tm)
    toks, times = word_times(s["vo"], t0, vlen[s["id"]] - 0.25)
    idx = [len(say(s["vo"][:m.start()]).split()) for m in MARK.finditer(s["vo"])]
    out = [round(times[min(i, len(times) - 1)], 3) for i in idx]
    hw = heard(pdir, s["id"], s["vo"]) if pdir else None
    if hw:
        import difflib
        A, B = [_nw(x) for x in toks], [_nw(x[0]) for x in hw]
        pairs = [(b.a + k, b.b + k) for b in difflib.SequenceMatcher(None, A, B, autojunk=False).get_matching_blocks() for k in range(b.size)]
        for n, i in enumerate(idx):
            before = [p for p in pairs if p[0] <= i]
            if before:
                ai, bj = before[-1]
                j = min(len(hw) - 1, bj + (i - ai))
                out[n] = round(t0 + hw[j][1], 3)
    return out


VO_LUFS = "-18"  # đo thực tế: giọng -18 + nhạc nền → bản render ra -14 LUFS (chuẩn TikTok / Reels), khỏi loudnorm lần hai


def _bo_dau(s):
    import unicodedata
    s = unicodedata.normalize("NFD", str(s).lower().replace("đ", "d"))
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn"))).strip()


ANH_MAT_BANG = re.compile(r"mat ?bang|layout|floor ?plan|hop ?den|\bmb\b|\bmbt\b", re.I)
TIEN = re.compile(r"triệu|tỷ|phần trăm|%|chiết khấu|ưu đãi|giảm giá|thuê lại", re.I)


def _chuoi(x, path=""):
    if isinstance(x, str):
        yield path, x
    elif isinstance(x, dict):
        for k, v in x.items():
            yield from _chuoi(v, f"{path}.{k}" if path else k)
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from _chuoi(v, f"{path}[{i}]")


def kiem_quy_dinh(cfg):
    """Quy định truyền thông của chủ đầu tư (ho-so → scenes.json "quy_dinh"): chữ cấm và ảnh mặt bằng thì dừng,
    nhắc giá / chiết khấu thì nhắc đối chiếu tài liệu. Không có "quy_dinh" thì bỏ qua."""
    q = cfg.get("quy_dinh") or {}
    cam = [w for w in q.get("cam_tu", []) if w.strip()]
    loi, nhac = [], []
    for path, s in _chuoi({"scenes": cfg.get("scenes", []), "ticker": cfg.get("ticker", []), "name": cfg.get("name", "")}):
        ns = " " + _bo_dau(s) + " "
        for w in cam:
            if " " + _bo_dau(w) + " " in ns:
                loi.append(f"{path}: có chữ cấm \"{w}\" → {s[:70]}")
        if q.get("cam_hinh") and re.search(r"\.(jpe?g|png|webp|heic)$", s, re.I) and ANH_MAT_BANG.search(_bo_dau(os.path.basename(s))):
            loi.append(f"{path}: ảnh có vẻ là mặt bằng ({os.path.basename(s)}); chủ đầu tư cấm đăng {', '.join(q['cam_hinh'])}")
        if q.get("gia_theo_tai_lieu") and path.endswith((".vo", ".text", ".sub", ".title")) and TIEN.search(s):
            nhac.append(f"{path}: {s[:70]}")
    hero = cfg.get("hero")
    if q.get("cam_hinh") and hero and ANH_MAT_BANG.search(_bo_dau(os.path.basename(str(hero)))):
        loi.append(f"hero: ảnh có vẻ là mặt bằng ({hero})")
    for n in nhac:
        print("  NHẮC (giá, ưu đãi phải đúng chính sách chủ đầu tư, đối chiếu tài liệu): " + n)
    if loi:
        raise SystemExit("Dừng: vi phạm quy định truyền thông của chủ đầu tư\n  " + "\n  ".join(loi)
                         + "\nSửa lời thoại / ảnh trong scenes.json rồi chạy lại.")


def _doc_fn():
    """normalize() của tts.py (cách đọc theo ~/.zerotts/voice_dict.json); lỗi thì dùng chữ gốc."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("_bds_tts", os.path.join(SK, "scripts", "tts.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        d = m.load_dict()
        return lambda t: m.normalize(t, d)
    except Exception:
        return lambda t: t


def ensure_voice(pdir, cfg):
    """Sinh vo_<id>.wav cho cảnh có "vo". Trả {id: thời lượng}."""
    scenes = [s for s in cfg["scenes"] if s.get("vo")]
    if not scenes:
        return {}
    nhap = [s["id"] for s in scenes if s.get("vo_nhap")]
    if nhap:
        print(f"  LƯU Ý: {len(nhap)} cảnh còn lời nháp tự sinh ({', '.join(nhap)}): viết lại cho tự nhiên rồi xoá \"vo_nhap\".")
    for s in scenes:  # hook 3 giây đầu: không mở bằng câu hỏi / câu dẫn cứng (CHUNG.md)
        if s["type"] == "intro":
            v = s["vo"].lower()
            cung = [c for c in ("cùng em", "điểm qua", "em nói nhanh", "hôm nay em", "giới thiệu", "thế nào", "ra sao", "có gì") if c in v]
            if "?" in v or "[viết hook" in v or cung:
                print(f"  CẢNH BÁO hook: lời intro ({s['id']}) mở bằng câu hỏi / câu dẫn ({', '.join(cung) or '?'}). Nói thẳng con số hoặc lợi thế mạnh nhất (CHUNG.md, Hook 3 giây đầu).")
    ad = os.path.join(pdir, "assets", "audio")
    os.makedirs(ad, exist_ok=True)
    voice = cfg.get("voice_name", "baotrang")
    stamp_p = os.path.join(ad, "vo_stamp.json")
    stamp = json.load(open(stamp_p)) if os.path.exists(stamp_p) else {}
    todo = {}
    doc = _doc_fn()
    for s in scenes:  # băm theo câu đã áp từ điển cách đọc: sửa voice_dict là sinh lại đúng câu đó
        h = hashlib.md5((voice + "|" + doc(say(s["vo"]))).encode()).hexdigest()[:12]
        if stamp.get(s["id"]) != h or not os.path.exists(os.path.join(ad, f"vo_{s['id']}.wav")):
            todo[s["id"]] = say(s["vo"])
            stamp[s["id"]] = h
    if todo:
        lp = os.path.join(ad, "_lines.json")
        json.dump(todo, open(lp, "w", encoding="utf8"), ensure_ascii=False)
        print(f"  giọng đọc: sinh {len(todo)} câu ({voice})…")
        subprocess.run([_py(), "-I", os.path.join(SK, "scripts", "tts.py"), ad, lp, "--voice", voice], check=True,
                       stdout=subprocess.DEVNULL)
        os.remove(lp)
    # chuẩn âm lượng giọng ngay trên file wav (nhỏ), để render ra thẳng bản giao, không cần nén / loudnorm lần hai
    done = stamp.get("_norm", {})
    for s in scenes:
        w = os.path.join(ad, f"vo_{s['id']}.wav")
        if done.get(s["id"]) != stamp[s["id"]] + VO_LUFS:
            sr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=sample_rate",
                                 "-of", "csv=p=0", w], capture_output=True, text=True).stdout.strip() or "24000"
            tmp = w[:-4] + "_n.wav"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", w, "-af", f"loudnorm=I={VO_LUFS}:TP=-1.5:LRA=7", "-ar", sr, tmp], check=True)
            os.replace(tmp, w)
            done[s["id"]] = stamp[s["id"]] + VO_LUFS
    stamp["_norm"] = done
    json.dump(stamp, open(stamp_p, "w"))
    return {s["id"]: probe(os.path.join(ad, f"vo_{s['id']}.wav")) for s in scenes}


def vo_start(s, tm):
    return round(tm["start"] + (0.3 if s["type"] == "intro" else 0.4), 2)


# ---------------- phụ đề ----------------
KEY = re.compile(r"\d|%|tỷ|triệu|km\b", re.I)


def captions(scenes, tms, vlen):
    """Chia lời thành cụm 3–6 chữ, thời điểm từng chữ chia theo độ dài ký tự (dấu câu = nghỉ)."""
    caps = []
    for s, tm in zip(scenes, tms):
        if s["id"] not in vlen:
            continue
        t0, dur = vo_start(s, tm), vlen[s["id"]] - 0.25
        toks, times = word_times(s["vo"], t0, dur)
        end_t = t0 + dur
        chunk = []
        for i, x in enumerate(toks):
            chunk.append(i)
            brk = x[-1] in ".!?,;:" and len(chunk) >= 2
            width = sum(len(toks[j]) * (1.35 if KEY.search(toks[j]) else 1) + 1 for j in chunk)
            nxt = len(toks[i + 1]) if i + 1 < len(toks) else 0
            if width + nxt > 30 or brk or i == len(toks) - 1:  # tối đa ~2 dòng ngắn
                a, b = chunk[0], chunk[-1]
                caps.append({"t0": round(times[a], 3), "t1": round(times[b + 1] if b + 1 < len(toks) else end_t, 3),
                             "w": [{"x": toks[j].rstrip(",;:"), "t": round(times[j], 3), "k": bool(KEY.search(toks[j]))} for j in chunk]})
                chunk = []
    for i in range(len(caps) - 1):  # không chồng nhau
        caps[i]["t1"] = min(caps[i]["t1"] + 0.15, caps[i + 1]["t0"])
    return caps


CAP_CSS = """
      #caps { position: absolute; left: 70px; right: 130px; top: var(--cap-top, 1400px); height: 160px; pointer-events: none; }
      .cap { position: absolute; left: 0; right: 0; top: 0; opacity: 0; font-family: "BeVN", sans-serif; font-weight: 700; font-size: 58px;
             line-height: 1.22; text-shadow: 0 3px 14px rgba(0,0,0,0.75), 0 1px 3px rgba(0,0,0,0.6); }
      .cap .w { display: inline-block; color: rgba(255,255,255,0.42); margin-right: 0.24em; }
      .cap .w.k { font-weight: 800; font-size: 1.32em; }
"""

CAP_JS = """
      (function () {
        const CAPS = (window.CAPS_DATA || []), box = document.getElementById("caps");
        if (!box || !CAPS.length) return;
        const cs = getComputedStyle(document.body), C0 = cs.getPropertyValue("--cap-dim").trim() || "rgba(255,255,255,0.42)", C1 = cs.getPropertyValue("--cap-on").trim() || "#ffffff";
        CAPS.forEach((c, i) => {
          const e = document.createElement("div"); e.className = "cap";
          e.innerHTML = c.w.map((w) => `<span class="w${w.k ? " k" : ""}">${w.x.replace(/</g, "&lt;")}</span>`).join("");
          box.appendChild(e);
          tl.fromTo(e, { opacity: 0, y: 18, filter: "blur(6px)" }, { opacity: 1, y: 0, filter: "blur(0px)", duration: 0.22, ease: "power2.out" }, c.t0);
          e.querySelectorAll(".w").forEach((s, j) => tl.fromTo(s, { color: C0 }, { color: C1, duration: 0.12 }, c.w[j].t));
          tl.to(e, { opacity: 0, duration: 0.15 }, Math.max(c.t0 + 0.3, c.t1 - 0.15));
        });
      })();
"""


MUSIC = os.path.join(SK, "assets", "music")


def grain(pdir):
    """Ô hạt phim 256x256 (lặp lại), cố định seed để render ra giống nhau."""
    from PIL import Image
    import random
    f = os.path.join(pdir, "assets", "grain.png")
    if not os.path.exists(f):
        rnd = random.Random(7)
        im = Image.new("L", (256, 256))
        im.putdata([int(128 + rnd.gauss(0, 42)) for _ in range(256 * 256)])
        im.save(f)


def assemble(pdir, cfg, scenes, tms, total, vlen, html, cap_top):
    """Nhạc + giọng + phụ đề vào index.html. Template cần: <!--AUDIO-->, /*CAPCSS*/, <!--CAPS-->, //CAPJS."""
    ad = os.path.join(pdir, "assets", "audio")
    os.makedirs(ad, exist_ok=True)
    grain(pdir)
    audio = []
    mus = cfg.get("music")
    if mus:
        src = mus.get("source") or mus.get("src")
        own = os.path.join(MUSIC, f"{src}.m4a")
        srcf = own if os.path.exists(own) else os.path.join(pdir, os.path.expanduser(src))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", srcf, "-t", str(total), "-af",
                        f"afade=t=in:d=0.6,afade=t=out:st={max(0, total - 2.5):.2f}:d=2.5", "-c:a", "aac", "-b:a", "192k",
                        os.path.join(ad, "bgm.m4a")], check=True)
        vol = mus.get("volume", 0.12 if vlen else 0.5)
        audio.append(f'<audio id="bgm" src="assets/audio/bgm.m4a" data-start="0" data-duration="{total}" data-volume="{vol}" data-track-index="8"></audio>')
    n = 0
    for s, tm in zip(scenes, tms):
        if s["id"] in vlen:
            audio.append(f'<audio id="vo-{n}" src="assets/audio/vo_{s["id"]}.wav" data-start="{vo_start(s, tm)}" '
                         f'data-duration="{round(vlen[s["id"]], 3)}" data-track-index="9"></audio>')
            n += 1
    caps = captions(scenes, tms, vlen) if cfg.get("captions", True) else []
    open(os.path.join(pdir, "assets", "caps.js"), "w", encoding="utf8").write("window.CAPS_DATA = " + json.dumps(caps, ensure_ascii=False) + ";\n")
    html = html.replace("<!--AUDIO-->", "\n      ".join(audio))
    html = html.replace("/*CAPCSS*/", CAP_CSS + f"      :root {{ --cap-top: {cap_top}px; }}\n")
    html = html.replace("<!--CAPS-->", '<div id="caps"></div>')
    html = html.replace('<script src="assets/timing.js"></script>', '<script src="assets/timing.js"></script>\n    <script src="assets/caps.js"></script>')
    html = html.replace("//CAPJS", CAP_JS)
    return html, len(caps)


# ---------------- lời thoại nháp ----------------
CTA_VO = "Anh chị quan tâm hay cần tư vấn thêm hãy để lại bình luận, em sẽ gửi thêm thông tin chi tiết."


def _cap(x):
    return str(x).strip().capitalize()


def draft(s, name=""):
    """Câu nháp cho một cảnh, lấy đúng số trên màn hình. Claude viết lại cho tự nhiên trước khi dựng."""
    t, T = s["type"], [x for x in s.get("title", []) if x]
    title = " ".join(T).lower()
    if t == "intro":
        return f"{name}: [viết hook, nói thẳng con số / lợi thế mạnh nhất của tập, không đặt câu hỏi]."
    if t == "outro":
        return f"{s.get('sub', '')}. {CTA_VO}"
    if t == "checklist":
        return ". ".join(f"{r['label']}: {r['value']}" for r in s["rows"]) + "."
    if t == "big":
        v = str(s["value"]).replace(".", ",")
        extra = ", ".join(f"{p['l'].lower()} {p['v']}" for p in s.get("pills", []))
        return f"{_cap(s.get('k', '').lower())} là {v} {s.get('unit', '')}. {s.get('label', '')}." + (f" {_cap(extra)}." if extra else "")
    if t == "breakdown":
        return ", ".join(f"{i['ten'].lower()} {i['txt']}" for i in s["items"]).capitalize() + f". {s['total_label']}: {s['total_txt']}."
    if t == "bars":
        return f"Đặt cạnh {len(s['items']) - 1} căn tương tự. {s.get('verdict', '')}."
    if t == "timeline":
        return ". ".join(f"{i['t']} {i['p']}" for i in s["items"]) + "."
    if t == "history":
        return s.get("verdict", "")
    if t == "lot":
        L = s["lot"]
        return f"Lô ngang {L['ngang_txt']}, dài {L['dai_txt']}, {L['area_txt']}. {L.get('huong_txt', '').capitalize()}. {L.get('road_txt', '').capitalize()}."
    if t == "photos":
        return ". ".join(p.get("cap", "") for p in s["items"] if p.get("cap")) or "Đây là ảnh chụp thực tế tại chỗ."
    if t == "cat":
        c = s.get("count")
        if c:
            w = c["word"].lower()
            return f"{_cap(w)}, {c['n1']} điểm trong một cây số, mở rộng ra ba cây số là {c['n3']} điểm."
        return f"{_cap(title)}. {s.get('sub', '')}."
    if t == "rings":
        return "Em vẽ hai vòng, một cây số là quãng đi bộ, ba cây số là quãng chạy xe ngắn."
    if t == "summary":
        return "Tổng lại trong bán kính ba cây số là như vậy. Số đếm từ bản đồ mở là con số tối thiểu."
    if t == "line":
        return f"{_cap(T[0].lower())}, {s.get('sub', '').lower()}, {T[1].lower()}."
    if t == "legend":
        return "Đây là toàn bộ công trình, phân rõ cái nào đã xong, cái nào đang làm, cái nào mới trên giấy."
    return ""


def add_drafts(scenes, name):
    for s in scenes:
        if not s.get("vo"):
            s["vo"] = draft(s, name)
            s["vo_nhap"] = True
