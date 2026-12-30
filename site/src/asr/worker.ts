// Nghe tiếng Việt trong Web Worker. Nhận { pcm } (16 kHz, 1 kênh), trả { load } | { at, words } | { done } | { error }.
import fastUrl from './tinyasr-relaxed.wasm?url';
import baseUrl from './tinyasr.wasm?url';
import type { Heard } from './captions';

const REV = '0b8ad96c026b90e3d47e20fa2b3d7b0c87a68239';
const MODEL = `https://huggingface.co/TelegramMessenger/TinyASR/resolve/${REV}/models/`;
const FILES = [['vi.tzf.gz', 36794068], ['silero_vad.onnx.gz', 1936861]] as const;
const TOTAL = FILES.reduce((a, f) => a + f[1], 0), STORE = 'asr-vi';
const post = (m: object) => (self as unknown as Worker).postMessage(m);

/** Tải một lần rồi để trong bộ nhớ trình duyệt; máy không cho lưu thì vẫn chạy, lần sau tải lại. */
async function model(got: number[], k: number) {
  const url = MODEL + FILES[k][0], store = await caches.open(STORE).catch(() => null);
  let gz: Blob | undefined = await store?.match(url).then(r => r?.blob()).catch(() => undefined);
  if (!gz) {
    const r = await fetch(url); if (!r.ok || !r.body) throw new Error('Không tải được bộ nghe (mã ' + r.status + ').');
    const parts: BlobPart[] = [], rd = r.body.getReader();
    for (let c; !(c = await rd.read()).done;) { parts.push(c.value as BlobPart); got[k] += c.value.length; post({ load: got.reduce((a, b) => a + b, 0) / TOTAL }); }
    gz = new Blob(parts);
    if (gz.size !== FILES[k][1]) throw new Error('Tải bộ nghe bị đứt giữa chừng.');
    await store?.put(url, new Response(gz)).catch(() => {});
  }
  return new Uint8Array(await new Response(gz.stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
}
async function engine() {
  const env = { env: { now: () => performance.now() / 1000 } };
  for (const url of [fastUrl, baseUrl]) {
    try { return (await WebAssembly.instantiate(await (await fetch(url)).arrayBuffer(), env)).instance.exports as any; }
    catch (e) { if (url === baseUrl) throw new Error('Trình duyệt này cũ quá, chưa chạy được bộ nghe. Bạn cập nhật rồi thử lại nhé.'); }
  }
}

self.onmessage = async ({ data: { pcm } }: MessageEvent<{ pcm: Float32Array }>) => {
  try {
    const got = [0, 0], [X, asr, vad] = await Promise.all([engine(), model(got, 0), model(got, 1)]);
    const put = (b: Uint8Array) => { const p = X.tinyasr_alloc(b.length); new Uint8Array(X.memory.buffer, p, b.length).set(b); return p; };
    const str = (p: number) => { const m = new Uint8Array(X.memory.buffer); let e = p; while (m[e]) e++; return new TextDecoder().decode(m.slice(p, e)); };
    const err = X.tinyasr_alloc(512), a = put(asr), v = put(vad), m = X.tinyasr_load(a, asr.length, v, vad.length, err, 512);
    if (!m) throw new Error('Bộ nghe bị lỗi: ' + str(err));
    X.tinyasr_dealloc(a, asr.length); X.tinyasr_dealloc(v, vad.length);
    const f = X.tinyasr_file_new(m, put(new TextEncoder().encode('vi\0')), 4, err, 512);
    if (!f) throw new Error('Bộ nghe bị lỗi: ' + str(err));
    const STEP = 16000, buf = X.tinyasr_alloc(STEP * 4);
    const drain = (at: number) => { const words: Heard[] = []; for (let s; (s = X.tinyasr_file_next(f));) words.push(...JSON.parse(str(s))); post({ at, words }); };
    for (let i = 0; i < pcm.length; i += STEP) {
      const c = pcm.subarray(i, i + STEP); new Float32Array(X.memory.buffer, buf, c.length).set(c);
      X.tinyasr_file_push(f, buf, c.length); drain(Math.min(1, (i + STEP) / pcm.length));
    }
    X.tinyasr_file_finish(f); drain(1); post({ done: true });
  } catch (e: any) {
    post({ error: e instanceof TypeError ? 'Không tải được bộ nghe. Bạn kiểm tra mạng rồi bấm lại nhé.' : e?.message || String(e) });
  }
};
