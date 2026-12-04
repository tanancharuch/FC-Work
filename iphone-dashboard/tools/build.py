"""Build iPhone dashboard (layout based on prepay-dashboard/vivo) from focus-iphone/data/sales.json."""
import json, re, pathlib, collections
root = pathlib.Path(__file__).resolve().parents[1]
base = (root/'tools'/'base_vivo.html').read_text(encoding='utf-8')
S = json.loads((root.parent/'focus-iphone'/'data'/'sales.json').read_text(encoding='utf-8'))
G18 = {'18 Pro Max','18 Pro','Duo'}
TYPE = {'COCO':'Dtac Coco','Hall':'Dtac Hall','DTAC COCO':'Dtac Coco','DTAC HALL':'Dtac Hall'}
shops = [{'c':c,'n':'True Shop '+v['n'],'area':v['a'],'type':TYPE.get(v['t'],v['t']),'pc':0} for c,v in S['shops'].items()]
ep = root/'data'/'extra_shops.json'
if ep.exists():
    for c,v in json.loads(ep.read_text(encoding='utf-8')).items():
        if c not in S['shops']: shops.append({'c':c,'n':v['n'],'area':v['area'],'type':TYPE.get(v['type'],v['type']),'pc':0})
ORDER = ['18 Pro Max','18 Pro','Duo','17 Pro Max','17 Pro','17','Air','16','15']
agg = collections.defaultdict(lambda:[0,0,0]); price = collections.defaultdict(collections.Counter)
for d,h,s,m,cap,col,q,g,n in S['rows']:
    k = f'iPhone {m} {cap}'.strip()
    a = agg[(d,s,k)]; a[0]+=q; a[1]+=n; a[2]+=g
    if q: price[k][round(g/q)] += q
tg0 = json.loads((root/'data'/'targets.json').read_text(encoding='utf-8')) if (root/'data'/'targets.json').exists() else {}
keys = sorted({k for (_,_,k) in agg} | {r[1] for rows in tg0.values() for r in rows}, key=lambda k:(ORDER.index(k.split(' ',1)[1].rsplit(' ',1)[0]) if k.split(' ',1)[1].rsplit(' ',1)[0] in ORDER else 99, k))
models = []
for k in keys:
    fam = k.rsplit(' ',1)[0]; m = fam[7:]
    models.append({'k':k,'name':k,'family':fam,'series':'18' if m in G18 else 'N-','tgt':True,'rrp':price[k].most_common(1)[0][0] if price[k] else None})
sales = [[d,s,k,v[0],v[1],v[2]] for (d,s,k),v in sorted(agg.items())]
tg = {}
tp = root/'data'/'targets.json'
if tp.exists(): tg = json.loads(tp.read_text(encoding='utf-8'))
last = max(r[0] for r in S['rows'])
upd = S.get('updated','')
m = re.match(r'(\d+) (\S+) (\d+) (\d\d:\d\d)', upd)
TH=['ม.ค.','ก.พ.','มี.ค.','เม.ย.','พ.ค.','มิ.ย.','ก.ค.','ส.ค.','ก.ย.','ต.ค.','พ.ย.','ธ.ค.']
asof = (f"{2500+int(m.group(3))-543}-{TH.index(m.group(2))+1:02d}-{int(m.group(1)):02d}T{m.group(4)}" if m else last)
data = {'meta':{'sales_asof':asof,'first_sales':S['first'],'hist_asof':last,'stock_asof':'','pc_source':'','rrp_source':'ราคาเต็มที่พบบ่อยที่สุดในบิล TSM'},
        'shops':shops,'models':models,'sales':sales,'targets':tg,'staff':None,'stock':[],'locs':[]}
# --- assemble page: drop the password gate and encrypted data, inject plain data
body_start = base.find('<script id="vivo-data"'); body_end = base.find('</script>', body_start)+9
head = base[:body_start]
head = re.sub(r'<div class="gate".*?</form>\s*</div>', '', head, flags=re.S)
app_i = base.find('<script id="app-src"'); app_j = base.find('</script>', app_i)
app = base[base.find('>',app_i)+1:app_j]
tail = base[app_j+9:]
html = head + '<script>window.__VIVO=' + json.dumps(data, ensure_ascii=False, separators=(',',':')) + ';document.querySelector(".wrap").hidden=false;</script>\n<script>' + app + '</script>' + tail
# --- text: Vivo -> iPhone
html = html.replace('Vivo Dashboard','iPhone Dashboard').replace('Vivo ${m.series} Series','iPhone ${m.series} Series').replace('`Vivo ${MD[x].series} Series`','`iPhone ${MD[x].series} Series`').replace('`Vivo ${MD[k].series} Series`','`iPhone ${MD[k].series} Series`')
html = html.replace("replace(/^VIVO /, '')","replace(/^iPhone /, '')")
html = html.replace('PC Vivo','PC').replace('เครื่อง Vivo','เครื่อง iPhone')

# --- iPhone adaptations: no PC / Stock / staff data
html = html.replace("function renderTable(el, cols, rows, opt = {}) {", "function renderTable(el, cols, rows, opt = {}) { cols = cols.filter((c) => !/^PC( Vivo| \\/ No PC)?$/.test(c.h));", 1)
html = html.replace("<span>Stock ณ ${thDate(D.meta.stock_asof)}</span><span>PC: ${esc(D.meta.pc_source)}</span>", "", 1)
html = html.replace(" · Stock ณ ${thDate(D.meta.stock_asof)}`;", "`;", 1)
html = html.replace(", `PC: ${setLab(S.pc, 'ทั้งหมด', (x) => PCLAB[x])}`", "", 1)
css = """<style>
#tabs [data-t="stock"], #tabs [data-t="ms"], #s-stock, #s-ms { display:none !important; }
#f-pc, .f:has(> #f-pc) { display:none !important; }
#s-today .two > div:nth-child(2) { display:none !important; }
#s-today .two { grid-template-columns: 1fr !important; }
#kpis > *:nth-child(6) { display:none !important; }
header.top > .asof:last-child { display:none !important; }
</style>"""
html = html.replace('</head>', css + '\n</head>', 1)

html = re.sub(r"\$\{([\w\[\]\.]+)\.series\} Series", lambda m: "${%s.series}${%s.series==='18'?' Series':''}" % (m.group(1), m.group(1)), html)
html = html.replace("${ser} Series", "${ser}${ser==='18'?' Series':''}")
for a,b in (('7 · แนวโน้มการขาย','5 · แนวโน้มการขาย'),('8 · Productivity รายสาขา','6 · Productivity รายสาขา'),('9 · Focus Model','7 · Focus Model')):
    html = html.replace(a,b)

html = re.sub(r'<link rel="icon"[^>]*>', '<link rel="icon" href="data:,">', html)
html = re.sub(r'<link rel="apple-touch-icon"[^>]*>', '', html)
(root/'index.html').write_text(html, encoding='utf-8')
print('wrote', root/'index.html', len(html), 'models', len(models), 'sales rows', len(sales))
