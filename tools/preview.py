"""Builds preview.html, a local page that imitates GitHub's profile layout. Run: python tools/preview.py"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
out = []
for block in (ROOT / "README.md").read_text(encoding="utf-8").split("\n\n"):
    block = block.strip()
    if block and not block.startswith("<"):
        block = "<p>" + re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", block) + "</p>"
    out.append(block)
body = re.sub(r"<picture><source[^>]*><img ", "<img ", "\n".join(out)).replace("</picture>", "")
(ROOT / "preview.html").write_text("""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>GitHub profile preview</title><style>
body{margin:0;font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;background:#fff;color:#1f2328}
body.dark{background:#0d1117;color:#f0f6fc}nav{padding:12px;text-align:center}button{font:inherit;padding:6px 14px;margin:0 4px}
main{box-sizing:border-box;max-width:881px;margin:0 auto 40px;padding:24px;border:1px solid #d1d9e0;border-radius:6px}
.dark main{border-color:#3d444d}body.phone main{max-width:390px;padding:16px}img{max-width:100%;vertical-align:middle;box-sizing:content-box}
p{margin:0 0 16px}h3{margin:24px 0 16px;font-size:20px;line-height:1.25}</style>
<nav><button id="t">Light / dark</button><button id="w">Desktop / phone</button></nav><main>
""" + body + """
</main><script>
const b=document.body;function theme(d){b.classList.toggle('dark',d);document.querySelectorAll('main img').forEach(i=>i.src=i.src.replace(/-(light|dark)\\.svg/,d?'-dark.svg':'-light.svg'))}
t.onclick=()=>theme(!b.classList.contains('dark'));w.onclick=()=>b.classList.toggle('phone');
if(location.hash.includes('dark'))theme(true);if(location.hash.includes('phone'))b.classList.add('phone');
</script></html>
""", encoding="utf-8")
