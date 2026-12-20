"""Build device-upper-north/index.html: all handset brands/models, Upper North shops only.
usage: build.py merged.csv shop_area.csv "label" """
import sys, json, pathlib, csv
from io import StringIO
from collections import defaultdict
import pandas as pd

root = pathlib.Path(__file__).resolve().parent.parent
src, shopmap, label = sys.argv[1], sys.argv[2], sys.argv[3]
d = pd.read_csv(StringIO(open(src, 'rb').read().decode('cp874', errors='replace')), dtype=str, keep_default_na=False)
allmap = {r['shop']: r for r in csv.DictReader(open(shopmap, encoding='utf-8'))}
d0 = d
shops = {c: r for c, r in allmap.items() if r['area'].strip() == 'UPC - Upper North'}
dall = d[d.COMPANY_NAME.str.contains('ไวร์') & (d.ORDER_STATUS == 'Payment') & d.DESCRIPTION.str.startswith('H/S,TECNO,POP20C')].copy()
d = d[d.COMPANY_NAME.str.contains('ไวร์') & (d.ORDER_STATUS == 'Payment') & (d.DESCRIPTION.str.startswith('H/S,') | d.DESCRIPTION.str.startswith('IPAD,')) & d.SHOP_CODE.isin(shops)]
d = d.assign(day=pd.to_datetime(d.BILL_DATE, format='%m/%d/%Y %I:%M:%S %p').dt.strftime('%Y-%m-%d'))
d = d[d.day >= '2026-11-16']
BR = {'SS': 'Samsung', 'IPH': 'iPhone', 'ADC': 'Alldocube', 'VIVO': 'vivo', 'OPPO': 'OPPO', 'XIAOMI': 'Xiaomi',
      'TECNO': 'TECNO', 'HONOR': 'HONOR', 'IPAD': 'iPad', 'REALME': 'realme', 'INFINIX': 'Infinix', 'HUAWEI': 'HUAWEI', 'ALLDOCUBE': 'Alldocube'}

def parse(desc):
    f = [x.strip() for x in desc.split(',')]
    a = f[1]
    if f[0] == 'IPAD':
        return 'iPad', 'iPad ' + f[1].title() + (' ' + f[2] + '"' if len(f) > 2 and f[2].isdigit() else '')
    if a.startswith('IPH '):
        m = a[4:].replace('PROMAX', ' Pro Max').replace('PRO', ' Pro').replace('PLUS', ' Plus').replace('AIR', 'Air').replace('DUO', 'Duo').replace('  ', ' ').strip()
        return 'iPhone', 'iPhone ' + m
    if ' ' in a:
        b, m = a.split(' ', 1)
    else:
        b, m = a, (f[2] if len(f) > 2 else '')
    b = BR.get(b.upper(), b.title())
    return b, m.strip().upper()

d[['b', 'm']] = d.DESCRIPTION.apply(lambda s: pd.Series(parse(s)))
d['q'] = pd.to_numeric(d.QTY, errors='coerce').fillna(0)
d['n'] = pd.to_numeric(d.NET_AMOUNT, errors='coerce').fillna(0)
BRANDS = ['iPhone', 'iPad', 'Samsung', 'OPPO', 'vivo', 'TECNO', 'HONOR', 'Xiaomi', 'Infinix']
d = d[d.b.isin(BRANDS)]
days = sorted(d.day.unique())
tgj = json.loads((root / 'data' / 'targets.json').read_text(encoding='utf-8')) if (root / 'data' / 'targets.json').exists() else {}
brands = list(BRANDS)
for mon, lst in tgj.items():
    for c, nm, ty, b, q, n in lst:
        if b not in brands: continue
        if c not in shops: shops[c] = {'name': nm, 'type': ty}
mods = d.groupby(['b', 'm']).q.sum().reset_index()
mods['bi'] = mods.b.map(brands.index)
mods = mods.sort_values(['bi', 'q'], ascending=[True, False])
mlist = [[brands.index(r.b), r.m] for r in mods.itertuples()]
mi = {(brands[b], m): i for i, (b, m) in enumerate(mlist)}
slist = sorted(set(d.SHOP_CODE) | {t[0] for l in tgj.values() for t in l}, key=lambda c: shops[c]['name'])
si = {c: i for i, c in enumerate(slist)}
agg = defaultdict(lambda: [0, 0])
for r in d.itertuples():
    k = (days.index(r.day), si[r.SHOP_CODE], mi[(r.b, r.m)])
    agg[k][0] += r.q; agg[k][1] += r.n
rows = [[*k, int(v[0]), int(round(v[1]))] for k, v in sorted(agg.items())]
oldp = root / 'data' / 'device.json'
if oldp.exists():  # carry over days that are no longer in merged.csv (e.g. 16-19 Nov)
    O = json.loads(oldp.read_text(encoding='utf-8'))
    miss = [x for x in O['days'] if x not in days]
    if miss:
        byn = {shops[c]['name']: si[c] for c in slist}
        newdays = sorted(set(days) | set(miss))
        rows = [[newdays.index(days[r[0]]), *r[1:]] for r in rows]
        days = newdays
        for r in O['rows']:
            dd = O['days'][r[0]]
            if dd not in miss: continue
            bn, mn = O['brands'][O['models'][r[2]][0]], O['models'][r[2]][1]
            bn = 'iPhone' if bn == 'Apple' else bn
            sn = O['shops'][r[1]]['n']
            if bn not in brands or sn not in byn: continue
            if (bn, mn) not in mi:
                mi[(bn, mn)] = len(mlist); mlist.append([brands.index(bn), mn])
            rows.append([days.index(dd), byn[sn], mi[(bn, mn)], r[3], r[4]])
        rows.sort()
        print('carried over days', miss)
data = {'label': label, 'days': days, 'brands': brands, 'models': mlist,
        'shops': [{'n': shops[c]['name'], 't': shops[c]['type']} for c in slist], 'rows': rows,
        'tg': {m: [[si[c], brands.index(b), q, n] for c, nm, ty, b, q, n in l if b in brands] for m, l in tgj.items()}}
pj = root / 'data' / 'pop20.json'
if pj.exists():
    P = json.loads(pj.read_text(encoding='utf-8'))
    pp = d[(d.b == 'TECNO') & (d.m == P['model'])].copy()
    pp['c'] = pp.DESCRIPTION.str.split(',').str[5].str.strip().str.title()
    cols = list(pp.groupby('c').q.sum().sort_values(ascending=False).index)
    pa = defaultdict(lambda: [0, 0])
    for r in pp.itertuples():
        k = (days.index(r.day), si[r.SHOP_CODE], cols.index(r.c)); pa[k][0] += r.q; pa[k][1] += r.n
    P['colors'] = cols
    P['rows'] = [[*k, int(v[0]), int(round(v[1]))] for k, v in sorted(pa.items())]
    dall['day'] = pd.to_datetime(dall.BILL_DATE, format='%m/%d/%Y %I:%M:%S %p').dt.strftime('%Y-%m-%d')
    dall['ar'] = dall.SHOP_CODE.map(lambda c: allmap.get(c, {}).get('area', ''))
    dall['q'] = pd.to_numeric(dall.QTY, errors='coerce').fillna(0)
    an = [x['a'] for x in P.get('areas', [])]
    dall = dall[dall.ar.isin(an) & (dall.day >= '2026-11-16')]
    P['adays'] = sorted(dall.day.unique())
    g = dall.groupby(['day', 'ar']).q.sum()
    P['arows'] = [[P['adays'].index(dy), an.index(a), int(v)] for (dy, a), v in g.items()]
    data['pop'] = P
AREAS = ['BMA I - North West', 'BMA II - South West', 'BMA III - North East', 'BMA IV - South East', 'BMA V - Central',
         'UPC - Central', 'UPC - East', 'UPC - Lower South', 'UPC - Upper South', 'UPC - West',
         'UPC - Central Northeast', 'UPC - Lower North', 'UPC - Lower Northeast', 'UPC - Upper North', 'UPC - Upper Northeast']
REG = ['BMA'] * 5 + ['UPC II'] * 5 + ['UPC I'] * 5
w = d0[d0.COMPANY_NAME.str.contains('ไวร์') & (d0.ORDER_STATUS == 'Payment') & (d0.DESCRIPTION.str.startswith('H/S,') | d0.DESCRIPTION.str.startswith('IPAD,'))].copy()
w['day'] = pd.to_datetime(w.BILL_DATE, format='%m/%d/%Y %I:%M:%S %p').dt.strftime('%Y-%m-%d')
w = w[w.day >= '2026-11-16']
w['ar'] = w.SHOP_CODE.map(lambda c: allmap.get(c, {}).get('area', '').strip())
w = w[w.ar.isin(AREAS)]
f1 = w.DESCRIPTION.str.split(',').str[1].fillna('').str.strip()
w['b'] = f1.where(w.DESCRIPTION.str.startswith('H/S,'), 'IPAD').where(~f1.str.startswith('IPH '), 'IPH').str.split(' ').str[0].str.upper().map(lambda x: BR.get(x, x.title()))
w = w[w.b.isin(brands)]
w['q'] = pd.to_numeric(w.QTY, errors='coerce').fillna(0); w['n'] = pd.to_numeric(w.NET_AMOUNT, errors='coerce').fillna(0)
adays = sorted(w.day.unique())
ga = w.groupby(['day', 'ar', 'b'])[['q', 'n']].sum()
atj = root / 'data' / 'area_targets.json'
atg = json.loads(atj.read_text(encoding='utf-8')) if atj.exists() else {}
data['area'] = {'areas': AREAS, 'reg': REG, 'days': adays,
                'rows': [[adays.index(dy), AREAS.index(a), brands.index(b), int(v.q), int(round(v.n))] for (dy, a, b), v in ga.iterrows()],
                'tg': {m: [[AREAS.index(a), brands.index(b), q, n] for a, b, q, n in l if a in AREAS and b in brands] for m, l in atg.items()}}
(root / 'data' / 'device.json').write_text(json.dumps({k: v for k, v in data.items() if k not in ('pop', 'area')}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
payload = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
html = (root / 'tools' / 'template.html').read_text(encoding='utf-8').replace('__DATA__', payload)
(root / 'index.html').write_text(html, encoding='utf-8')
print('wrote', root / 'index.html', len(html), 'rows', len(rows), 'shops', len(slist), 'models', len(mlist), 'qty', int(d.q.sum()))
