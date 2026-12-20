"""Build device-wow-upper-north/index.html from device-upper-north/data/device.json
(written by that site's build; brands already split into iPhone and iPad).
usage: build.py [merged.csv shop_area.csv]  (arguments accepted for pipeline compatibility, unused)"""
import json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
D = json.loads((root.parent / 'device-upper-north' / 'data' / 'device.json').read_text(encoding='utf-8'))
assert 'iPad' in D['brands']
payload = json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
html = (root / 'tools' / 'template.html').read_text(encoding='utf-8').replace('__DATA__', payload)
(root / 'index.html').write_text(html, encoding='utf-8')
print('wrote', root / 'index.html', len(html))
