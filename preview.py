"""Build a portable local preview. Scripts are confined to the preview shell."""

from pathlib import Path
import argparse
import json
from demo import generate

cases = [
    (
        "firing",
        "01",
        "FIRING",
        "Three matching Audit records form one row for the same actor, operation and source.",
    ),
    (
        "grouped",
        "02",
        "Grouped",
        "Two distinct streams share this message. Never assign a combined count to a single actor.",
    ),
    (
        "reset",
        "03",
        "RESET",
        "The empty RESET reuses one earlier split row and identifies when that evidence was observed.",
    ),
    (
        "missing",
        "04",
        "No context",
        "Without a matching record the renderer leaves the identity unknown.",
    ),
]


def build(folder):
    entries = cases.copy()
    buttons = "".join(
        f'<button data-key="{key}"><small>{number}</small> {label}</button>'
        for key, number, label, _ in entries
    )
    payload = json.dumps(
        {
            key: [note, (folder / (key + ".html")).read_text()]
            for key, _, _, note in entries
        }
    ).replace("<", r"\u003c")
    page = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Log Analytics · Alert review</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#edf1f4;font:16px Arial;color:#132d40}
main{max-width:1024px;margin:auto;padding:32px 24px 0}header{display:flex;align-items:center;justify-content:space-between}
h1{margin:10px 0 20px;font-size:32px;letter-spacing:-1px}strong,small{font:700 12px monospace;letter-spacing:1px;color:#11645c}
nav{display:flex;gap:6px;flex-wrap:wrap;border-bottom:1px solid #b4c7d3;padding-bottom:12px}button{font:bold 14px Arial;background:white;color:inherit;border:1px solid #bdd0db;padding:12px 15px;border-radius:5px;cursor:pointer}button[aria-pressed=true]{background:#124e50;color:white;border-color:#124e50}button[aria-pressed=true] small{color:#95e1d6}
p{line-height:1.5;margin:15px 0 0;color:#42596a}iframe{border:0;width:100%;height:760px}.stage{overflow:auto}a{color:#11645c}footer{font-size:13px;padding-bottom:32px}@media(max-width:720px){main{padding:15px 10px}iframe{min-width:780px}h1{font-size:24px}}
</style><main><header><strong>OCI LOG ANALYTICS &nbsp; / &nbsp; LOCAL DEMO</strong><small>05 MIN</small></header>
<h1>Administrative API changes</h1><nav aria-label="Message examples">BUTTONS</nav>
<p id="note" aria-live="polite"></p><div class="stage"><iframe sandbox title="Rendered HTML email"></iframe></div>
<footer>Cases 01–04 use synthetic events. This viewer runs offline. On narrow screens scroll horizontally to inspect the full table.</footer></main>
<script>const data=PAYLOAD;const controls=document.querySelectorAll('button');function select(k){for(const b of controls)b.setAttribute('aria-pressed',b.dataset.key===k);document.getElementById('note').textContent=data[k][0];document.querySelector('iframe').srcdoc=data[k][1]}for(const b of controls)b.onclick=()=>select(b.dataset.key);select('firing')</script></html>"""
    (folder / "index.html").write_text(
        page.replace("BUTTONS", buttons).replace("PAYLOAD", payload), encoding="utf-8"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    generate(args.folder)
    build(args.folder)
