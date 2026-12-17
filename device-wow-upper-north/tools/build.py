"""Build device-wow-upper-north/index.html from device-upper-north/data/device.json (written by that site's build)."""
import pathlib, json
root = pathlib.Path(__file__).resolve().parent.parent
data = json.loads((root.parent / 'device-upper-north' / 'data' / 'device.json').read_text(encoding='utf-8'))
payload = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
html = (root / 'tools' / 'template.html').read_text(encoding='utf-8').replace('__DATA__', payload)
(root / 'index.html').write_text(html, encoding='utf-8')
print('wrote', root / 'index.html', len(html))
