"""Build device-wow-upper-north/index.html.
Base data: device-upper-north/data/device.json (H/S, Upper North). Apple is split into iPhone and iPad:
iPad sales come from merged.csv (DESCRIPTION starting 'IPAD,'), iPad targets from data/ipad_targets.json.
usage: build.py merged.csv shop_area.csv"""
import sys, json, pathlib, csv
from io import StringIO
from collections import defaultdict
import pandas as pd
root = pathlib.Path(__file__).resolve().parent.parent
D = json.loads((root.parent / 'device-upper-north' / 'data' / 'device.json').read_text(encoding='utf-8'))
src, shopmap = sys.argv[1], sys.argv[2]
amap = {r['shop']: r for r in csv.DictReader(open(shopmap, encoding='utf-8'))}
un = {c: r for c, r in amap.items() if r['area'].strip() == 'UPC - Upper North'}
assert D['brands'][0] == 'Apple'
D['brands'] = ['iPhone', 'iPad'] + D['brands'][1:]
sh = lambda b: b if b == 0 else b + 1
D['models'] = [[sh(b), m] for b, m in D['models']]
D['tg'] = {m: [[s, sh(b), q, n] for s, b, q, n in l] for m, l in D['tg'].items()}
byname = {s['n']: i for i, s in enumerate(D['shops'])}
def si(code):
    nm = un[code]['name']
    if nm not in byname:
        byname[nm] = len(D['shops']); D['shops'].append({'n': nm, 't': un[code]['type']})
    return byname[nm]
d = pd.read_csv(StringIO(open(src, 'rb').read().decode('cp874', errors='replace')), dtype=str, keep_default_na=False)
d = d[d.COMPANY_NAME.str.contains('ไวร์') & (d.ORDER_STATUS == 'Payment') & d.DESCRIPTION.str.startswith('IPAD,') & d.SHOP_CODE.isin(un)].copy()
d['day'] = pd.to_datetime(d.BILL_DATE, format='%m/%d/%Y %I:%M:%S %p').dt.strftime('%Y-%m-%d')
d = d[d.day >= '2026-11-16']
def mdl(s):
    f = [x.strip() for x in s.split(',')]
    m = 'iPad ' + f[1].title().replace('(M', '(M').replace('A16', 'A16')
    return m + (' ' + f[2] + '"' if len(f) > 2 and f[2].isdigit() else '')
d['m'] = d.DESCRIPTION.map(mdl)
d['q'] = pd.to_numeric(d.QTY, errors='coerce').fillna(0); d['n'] = pd.to_numeric(d.NET_AMOUNT, errors='coerce').fillna(0)
days = sorted(set(D['days']) | set(d.day)); remap = {i: days.index(x) for i, x in enumerate(D['days'])}
D['rows'] = [[remap[r[0]], *r[1:]] for r in D['rows']]; D['days'] = days
mi = {}
for m in d.groupby('m').q.sum().sort_values(ascending=False).index:
    mi[m] = len(D['models']); D['models'].append([1, m])
agg = defaultdict(lambda: [0, 0])
for r in d.itertuples():
    k = (days.index(r.day), si(r.SHOP_CODE), mi[r.m]); agg[k][0] += r.q; agg[k][1] += r.n
D['rows'] += [[*k, int(v[0]), int(round(v[1]))] for k, v in sorted(agg.items())]
tp = root / 'data' / 'ipad_targets.json'
for mon, l in json.loads(tp.read_text(encoding='utf-8')).items():
    D['tg'].setdefault(mon, []).extend([[si(c), 1, q, n] for c, q, n in l if c in un])
payload = json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
html = (root / 'tools' / 'template.html').read_text(encoding='utf-8').replace('__DATA__', payload)
(root / 'index.html').write_text(html, encoding='utf-8')
print('wrote', root / 'index.html', len(html), 'ipad qty', int(d.q.sum()), 'models', len(mi))
