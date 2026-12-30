// node site/src/asr/captions.test.ts
import assert from 'node:assert/strict';
import { align, chunk, cueText, replaceAll, silences, tidy, toSrt, toTxt, type Word } from './captions.ts';
const mk = (t: string, step = 0.3): Word[] => t.split(' ').map((w, i) => ({ w, o: w, s: +(i * step).toFixed(2), e: +(i * step + step).toFixed(2) }));

assert.deepEqual(tidy([{ text: '2', start: 0, end: 1 }, { text: '.373', start: 1, end: 2 }, { text: ',', start: 2, end: 2 }]), [{ text: '2.373,', start: 0, end: 2 }]);

const pcm = new Float32Array(32000); for (let i = 0; i < pcm.length; i++) if (i < 8000 || i >= 16000) pcm[i] = 0.3 * Math.sin(i / 5);
assert.deepEqual(silences(pcm), [[0.5, 1]]);
assert.deepEqual(silences(pcm.map(v => v * 0.02)), [[0.5, 1]], 'clip thu bé vẫn thấy khoảng lặng');

const al = align([{ text: 'một', start: 0, end: 0.1 }, { text: 'hai', start: 0.75, end: 0.8 }], [[0.5, 1]]);
assert.deepEqual(al.map(w => [w.s, w.e]), [[0.2, 0.5], [1, 1.6]], 'chữ bám mép tiếng');

const words = mk('Hôm nay mình thử Claude Code để dựng video, nhanh lắm luôn. Các bạn xem nhé.');
for (const m of ['ngan', 'vua', 'cau'] as const) assert.deepEqual(chunk(words, m).flat(), words, 'không rơi chữ: ' + m);
assert(chunk(words, 'ngan').every(c => c.length <= 7));
assert(!chunk(words, 'ngan').some(c => c.at(-1)!.w === 'Claude'), 'tên riêng 2 chữ không bị tách');

const cues = chunk(mk('Dự án của Bi kênh, rất đẹp. bi kênh AI là tên.'), 'ngan');
assert.equal(replaceAll(cues, 'bi kênh', 'Bcons'), 2);
assert.equal(cues.map(cueText).join(' '), 'Dự án của Bcons, rất đẹp. Bcons AI là tên.');
assert.equal(replaceAll(cues, 'không có', 'x'), 0);
assert.equal(replaceAll(cues, 'rất', ''), 1);
assert.equal(cues.map(cueText).join(' '), 'Dự án của Bcons, đẹp. Bcons AI là tên.');

const srt = toSrt(cues), t = [...srt.matchAll(/(\d+):(\d+):(\d+),(\d+)/g)].map(m => +m[1] * 3600 + +m[2] * 60 + +m[3] + +m[4] / 1000);
assert(srt.startsWith('1\n00:00:00,000 --> 00:00:0')); assert(t.every((v, i) => !i || v >= t[i - 1]), 'mốc giờ không chồng nhau');
assert.equal(toSrt([[{ w: '', o: 'ờ', s: 0, e: 1 }]]), '', 'dòng bị bỏ hết chữ thì không xuất');
assert.match(toSrt([[{ w: 'a', o: 'a', s: 3661.5, e: 3662 }]]), /^1\n01:01:01,500 --> 01:01:02,150\na\n$/);
assert.equal(toTxt(cues), 'Dự án của Bcons, đẹp. Bcons AI là tên.\n');
console.log('captions: đạt');
