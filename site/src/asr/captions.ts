// Lời thoại -> phụ đề. Hàm thuần, không đụng DOM. Luật chia màn giống plugins/auto-caption/.../auto_caption.py (tidy, chunk).
export type Heard = { text: string; start: number; end: number };
/** w: chữ đang có (rỗng = bỏ khỏi phụ đề), o: chữ máy nghe được. */
export type Word = { w: string; o: string; s: number; e: number };
export type Mode = 'ngan' | 'vua' | 'cau';
const LEN: Record<Mode, [number, number]> = { ngan: [3, 6], vua: [6, 10], cau: [8, 16] };

const EARLY = 0.2;       // giây: máy nghe báo mốc sớm chừng này so với tiếng thật
const FR = 160;          // khung 10 ms ở 16 kHz

/** Độ to của giọng: RMS mức 95% trên các khung 20 ms. */
export function loudness(pcm: Float32Array) {
  const r: number[] = [];
  for (let i = 0; i + 320 <= pcm.length; i += 320) { let s = 0; for (let j = i; j < i + 320; j++) s += pcm[j] * pcm[j]; r.push(Math.sqrt(s / 320)); }
  r.sort((a, b) => a - b);
  return r.length ? r[Math.floor(r.length * 0.95)] : 0;
}

/** Khoảng lặng từ 0.25 s trở lên. Ngưỡng -40 dB, clip thu bé thì hạ ngưỡng theo. */
export function silences(pcm: Float32Array, loud = loudness(pcm)): [number, number][] {
  const thr = Math.min(0.01, loud * 0.06), out: [number, number][] = [];
  let from = -1; const n = Math.floor(pcm.length / FR);
  for (let k = 0; k <= n; k++) {
    let quiet = k < n;
    if (quiet) for (let j = k * FR, z = j + FR; j < z; j++) if (Math.abs(pcm[j]) >= thr) { quiet = false; break; }
    if (quiet && from < 0) from = k;
    if (!quiet && from >= 0) { if (k - from >= 25) out.push([from / 100, k / 100]); from = -1; }
  }
  return out;
}

/** Ghép mảnh tách rời: "14" ".000" -> "14.000", dấu câu đứng riêng thì dính vào chữ trước. */
export function tidy(heard: Heard[]): Heard[] {
  const out: Heard[] = [];
  for (const h of heard) {
    const t = h.text.trim(), p = out[out.length - 1];
    if (!t) continue;
    if (p && (/^[.,]\d/.test(t) || !/[\p{L}\p{N}]/u.test(t))) { p.text += t; p.end = h.end; continue; }
    if (/[\p{L}\p{N}]/u.test(t)) out.push({ ...h, text: t });
  }
  return out;
}

/** Dời mốc về đúng tiếng nói: chữ kéo tới chữ sau (tối đa 0.6 s), hai bên khoảng lặng thì bám mép tiếng. */
export function align(heard: Heard[], gaps: [number, number][]): Word[] {
  const ws = heard.map(h => ({ w: h.text, o: h.text, s: h.start + EARLY, e: h.end + EARLY })), edge = new Map<number, number>();
  for (const [a, b] of gaps) {
    let i = ws.findIndex(w => w.s >= (a + b) / 2); if (i < 0) i = ws.length;
    if (i < ws.length) { if (Math.abs(ws[i].s - b) > 0.4) continue; ws[i].s = b; }
    if (i && ws[i - 1].s < a && a <= ws[i - 1].s + 1.2) edge.set(i - 1, a);
  }
  ws.forEach((w, i) => {
    const nxt = i + 1 < ws.length ? ws[i + 1].s : Infinity;
    w.e = edge.get(i) ?? Math.min(nxt, Math.max(w.e, w.s + 0.6));
    w.s = +w.s.toFixed(3); w.e = +Math.max(w.e, w.s + 0.04).toFixed(3);
  });
  return ws;
}

const upper = (t: string) => /^\p{Lu}/u.test(t);
/** Có dấu tiếng Việt: chữ hoa kiểu này thường là đầu câu, không phải tên riêng. */
const vnMark = (t: string) => /[đĐ]/.test(t) || /\p{M}/u.test(t.normalize('NFD'));

export function chunk(words: Word[], mode: Mode): Word[][] {
  const [lo, hi] = LEN[mode], out: Word[][] = []; let cur: Word[] = [];
  const txt = (w: Word) => w.w || w.o, cut = () => { out.push(cur); cur = []; };
  words.forEach((w, i) => {
    cur.push(w);
    const nxt = words[i + 1]; if (!nxt) return;
    const a = txt(w), b = txt(nxt), gap = nxt.s - w.e, n = cur.length, punct = /[.?!,;:]$/.test(a);
    if (upper(b) && vnMark(b) && !punct && n >= 2 && mode !== 'cau') return cut();
    const glue = upper(a) && upper(b) && !punct, ends = /[.?!]$/.test(b) && gap < 0.35;
    if ((n >= hi && !glue && !(ends && n === hi)) || n > hi || (n >= lo && (punct || gap >= 0.35)) || gap >= 0.8 || /[.?!]$/.test(a)) cut();
  });
  if (cur.length) {
    const p = out[out.length - 1];
    if (p && cur.length < lo && cur[0].s - p[p.length - 1].e < 0.35 && !/[.?!]$/.test(txt(p[p.length - 1]))) {
      const both = [...p, ...cur], k = both.length >> 1;
      out.splice(-1, 1, ...(both.length <= hi + 1 ? [both] : [both.slice(0, k), both.slice(k)]));
    } else out.push(cur);
  }
  return out;
}

export const cueText = (c: Word[]) => c.map(w => w.w).filter(Boolean).join(' ');

const bare = (t: string) => t.normalize('NFC').toLowerCase().replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}%]+$/gu, '');
/** Tìm cụm chữ (một hay nhiều chữ, không phân biệt hoa thường) và thay. Cụm nhiều chữ gộp thành một. Trả về số chỗ đã thay. */
export function replaceAll(cues: Word[][], find: string, to: string) {
  const f = find.trim().split(/\s+/).map(bare).filter(Boolean); to = to.trim().replace(/\s+/g, ' ');
  if (!f.length) return 0;
  const flat = cues.flatMap(c => c.map(w => ({ c, w }))).filter(x => x.w.w); let n = 0;
  for (let i = 0; i + f.length <= flat.length; i++) {
    const hit = flat.slice(i, i + f.length);
    if (!hit.every((x, k) => bare(x.w.w) === f[k])) continue;
    const a = hit[0].w, z = hit[hit.length - 1].w, tail = z.w.match(/[^\p{L}\p{N}%]+$/u)?.[0] ?? '';
    a.w = to && to + (/[.,?!;:]$/.test(to) ? '' : tail);
    if (hit.length > 1) { a.o = hit.map(x => x.w.o).join(' '); a.e = z.e; hit.slice(1).forEach(x => x.c.splice(x.c.indexOf(x.w), 1)); }
    n++; i += f.length - 1;
  }
  for (let i = cues.length - 1; i >= 0; i--) if (!cues[i].length) cues.splice(i, 1);
  return n;
}

const stamp = (x: number) => {
  const ms = Math.round(x * 1000), p = (v: number, n = 2) => String(v).padStart(n, '0');
  return `${p(Math.floor(ms / 3600000))}:${p(Math.floor(ms / 60000) % 60)}:${p(Math.floor(ms / 1000) % 60)},${p(ms % 1000, 3)}`;
};
/** Dòng dài quá 42 ký tự thì chẻ làm hai ở khoảng trắng gần giữa nhất. */
function twoLines(t: string) {
  if (t.length <= 42) return t;
  let best = -1; for (let i = 0; i < t.length; i++) if (t[i] === ' ' && (best < 0 || Math.abs(i - t.length / 2) < Math.abs(best - t.length / 2))) best = i;
  return best < 0 ? t : t.slice(0, best) + '\n' + t.slice(best + 1);
}
export function toSrt(cues: Word[][]) {
  const live = cues.map(c => c.filter(w => w.w)).filter(c => c.length);
  return live.map((c, i) => {
    const s = c[0].s, nxt = live[i + 1]?.[0].s ?? Infinity, e = Math.max(s + 0.1, Math.min(nxt, c[c.length - 1].e + 0.15));
    return `${i + 1}\n${stamp(s)} --> ${stamp(e)}\n${twoLines(cueText(c))}\n`;
  }).join('\n');
}
/** Lời liền mạch, xuống đoạn khi hết câu mà người nói nghỉ lâu, hoặc đoạn đã dài. */
export function toTxt(cues: Word[][]) {
  const ws = cues.flat().filter(w => w.w), paras: string[] = []; let p = '';
  ws.forEach((w, i) => {
    p += (p && ' ') + w.w; const nxt = ws[i + 1];
    if (nxt && /[.?!]$/.test(w.w) && (nxt.s - w.e > 0.9 || p.length > 400)) { paras.push(p); p = ''; }
  });
  if (p) paras.push(p);
  return paras.join('\n\n') + '\n';
}
