#!/usr/bin/env python3
"""Xếp hàng email hàng loạt cho khách đã mua; worker (cron 10 phút) gửi dần trong hạn mức Resend mỗi ngày.

  # 1. Xem trước: in số người nhận + ghi file HTML xem thử, chưa gửi gì
  python3 tools/notify_buyers.py update --pack fx-pack-1 --subject "FX Pack 1 có 5 hiệu ứng mới" --body thong-bao.md
  # 2. Gửi thử 1 mail tới email chủ shop (đi qua hàng đợi thật, tới trong ~10 phút)
  python3 tools/notify_buyers.py update ... --test
  # 3. Gửi thật
  python3 tools/notify_buyers.py update ... --send
  # Xem tiến độ các đợt
  python3 tools/notify_buyers.py status

Loại:
  update  báo bản cập nhật của gói đã mua: mọi người mua --pack (đơn paid/delivered). Thông tin dịch vụ.
  promo   hiệu ứng / gói mới: chỉ người tick "nhận email" ở form mua (notify = 1). Quảng cáo, cần đồng ý trước.
Người đã bấm huỷ nhận (bảng unsubscribed) bị bỏ ở cả hai loại; mỗi email trùng chỉ nhận 1 thư.

Nội dung --body: markdown đơn giản (đoạn văn, **đậm**, [chữ](link), dòng bắt đầu "- " là danh sách).
Thư tự có "Chào <tên>," ở đầu, chữ ký Duy và link huỷ nhận ở cuối.
"""
import argparse, html, json, re, subprocess, sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / 'site'
DB = 'claudewithduy-shop'
OUT = Path(__file__).resolve().parent.parent / 'work' / 'email'


def d1(sql):
    r = subprocess.run(['npx', 'wrangler', 'd1', 'execute', DB, '--remote', '--json', '--command', sql],
                       cwd=SITE, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f'wrangler lỗi:\n{r.stderr[-1500:] or r.stdout[-1500:]}')
    out = json.loads(r.stdout)
    return out[-1].get('results', []) if out else []


def q(s):
    return "'" + str(s).replace("'", "''") + "'"


def inline(t):
    t = html.escape(t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    return re.sub(r'\[(.+?)\]\((https?://[^)\s]+)\)', r'<a href="\2" style="color:#A93B0D">\1</a>', t)


def render(md):
    """markdown đơn giản -> (html, plain). {{name}}/{{unsub}} để worker thay cho từng người."""
    blocks, out = re.split(r'\n\s*\n', md.strip()), []
    for b in blocks:
        lines = [l.strip() for l in b.splitlines() if l.strip()]
        if all(l.startswith('- ') for l in lines):
            out.append('<ul style="padding-left:20px">' + ''.join(f'<li style="margin:4px 0">{inline(l[2:])}</li>' for l in lines) + '</ul>')
        else:
            out.append(f'<p>{inline(" ".join(lines))}</p>')
    body = '\n'.join(out)
    h = f'''<div style="font-family:-apple-system,Segoe UI,Roboto,sans-serif;max-width:520px;margin:0 auto;color:#1a1a1a;line-height:1.55">
<p>Chào {{{{name}}}},</p>
{body}
<p>Duy<br><a href="https://claudewithduy.io.vn" style="color:#A93B0D">claudewithduy.io.vn</a></p>
<p style="font-size:12px;color:#888;margin-top:28px;border-top:1px solid #eee;padding-top:12px">Bạn nhận thư này vì đã mua gói trên claudewithduy.io.vn. Không muốn nhận nữa? <a href="{{{{unsub}}}}" style="color:#888">Huỷ nhận email thông báo</a>.</p>
</div>'''
    plain_body = re.sub(r'\*\*(.+?)\*\*', r'\1', md.strip())
    plain_body = re.sub(r'\[(.+?)\]\((https?://[^)\s]+)\)', r'\1 (\2)', plain_body)
    p = f'Chào {{{{name}}}},\n\n{plain_body}\n\nDuy\nclaudewithduy.io.vn\n\n---\nHuỷ nhận email thông báo: {{{{unsub}}}}\n'
    return h, p


def who(kind, pack):
    # mỗi email 1 dòng; SQLite lấy name của đúng dòng có max(created_at) (tên ở đơn mới nhất). Bỏ người đã huỷ nhận.
    cond = f"pack = {q(pack)}" if kind == 'update' else 'notify = 1'
    return f"""SELECT lower(trim(email)) AS email, name, max(created_at) AS last FROM orders
      WHERE status IN ('paid','delivered') AND {cond} AND email IS NOT NULL AND email <> ''
        AND lower(trim(email)) NOT IN (SELECT email FROM unsubscribed)
      GROUP BY lower(trim(email))"""


def status():
    rows = d1("""SELECT c.id, c.kind, c.pack, c.subject, c.created_at,
        SUM(q.status='pending') AS cho, SUM(q.status='sent') AS da_gui, SUM(q.status='failed') AS loi
      FROM campaigns c LEFT JOIN mail_queue q ON q.campaign = c.id GROUP BY c.id ORDER BY c.id DESC LIMIT 20""")
    if not rows:
        print('Chưa có đợt nào.')
    for r in rows:
        print(f"#{r['id']} [{r['kind']}{' ' + r['pack'] if r['pack'] else ''}] {r['subject']} · {r['created_at']} UTC · "
              f"chờ {r['cho'] or 0} · đã gửi {r['da_gui'] or 0} · lỗi {r['loi'] or 0}")
    u = d1('SELECT COUNT(*) AS n FROM unsubscribed')
    print(f"Đã huỷ nhận: {u[0]['n'] if u else 0}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('kind', choices=['update', 'promo', 'status'])
    ap.add_argument('--pack', help='gói (bắt buộc với update), vd fx-pack-1')
    ap.add_argument('--subject')
    ap.add_argument('--body', help='file markdown nội dung thư')
    g = ap.add_mutually_exclusive_group()
    g.add_argument('--test', nargs='?', const='@owner', metavar='EMAIL', help='chỉ xếp 1 thư gửi thử; không ghi email = gửi tới email chủ shop (NOTIFY_EMAIL của worker)')
    g.add_argument('--send', action='store_true', help='xếp hàng gửi thật cho mọi người nhận')
    a = ap.parse_args()
    if a.kind == 'status':
        return status()
    if not a.subject or not a.body:
        ap.error('cần --subject và --body')
    if a.kind == 'update' and not a.pack:
        ap.error('update cần --pack')
    h, p = render(Path(a.body).read_text(encoding='utf-8'))

    OUT.mkdir(parents=True, exist_ok=True)
    prev = OUT / 'xem-truoc.html'
    prev.write_text(h.replace('{{name}}', 'Tên khách').replace('{{unsub}}', '#'), encoding='utf-8')
    rows = d1(who(a.kind, a.pack))
    print(f'Loại: {a.kind}{" · gói " + a.pack if a.pack else ""} · tiêu đề: {a.subject}')
    print(f'Người nhận: {len(rows)}')
    print(f'Xem trước: {prev}')
    if not (a.test or a.send):
        print('Chưa gửi. Thêm --test <email> để gửi thử, --send để gửi thật.')
        return

    subj = ('[THỬ] ' if a.test else '') + a.subject
    d1(f"INSERT INTO campaigns (kind, pack, subject, html, plain) VALUES ({q(a.kind)}, {q(a.pack or '')}, {q(subj)}, {q(h)}, {q(p)})")
    cid = d1('SELECT max(id) AS id FROM campaigns')[0]['id']
    if a.test:
        d1(f"INSERT INTO mail_queue (campaign, email, name, token) VALUES ({cid}, {q(a.test.strip().lower())}, 'bạn', lower(hex(randomblob(16))))")
        n = 1
    else:
        d1(f"""INSERT OR IGNORE INTO mail_queue (campaign, email, name, token)
               SELECT {cid}, email, name, lower(hex(randomblob(16))) FROM ({who(a.kind, a.pack)})""")
        n = d1(f'SELECT COUNT(*) AS n FROM mail_queue WHERE campaign = {cid}')[0]['n']
    print(f'Đã xếp hàng đợt #{cid}: {n} thư. Worker gửi dần mỗi 10 phút, tối đa ~80 thư/ngày (gói Resend free).')
    print('Xem tiến độ: python3 tools/notify_buyers.py status')


if __name__ == '__main__':
    main()
