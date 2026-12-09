"""Build gia-upper-north/index.html from tools/template.html and data/gia.json."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
data = json.loads((root / "data" / "gia.json").read_text(encoding="utf-8"))
tpl = (root / "tools" / "template.html").read_text(encoding="utf-8")
html = tpl.replace("/*DATA*/", json.dumps(data, ensure_ascii=False))
(root / "index.html").write_text(html, encoding="utf-8")
print("wrote", root / "index.html")
