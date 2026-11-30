"""Build the free reward pages (GitHub Pages) from content/rewards/rewards.json.

Writes docs/<slug>.html for each reward, plus docs/index.html (a "links"
page you can use as the Instagram bio link). GitHub Pages serves docs/ at
https://mayurjain98.github.io/promptpandit-content/

Usage:  .venv/bin/python scripts/build_rewards.py
"""
import html
import json
import re
import shutil
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "content" / "rewards" / "rewards.json"
OUT = ROOT / "docs"
CONFIG = yaml.safe_load((ROOT / "config.yaml").read_text())
BASE = CONFIG["rewards"]["base_url"].rstrip("/")


def reward_url(r: dict) -> str:
    return f"{BASE}/{r['slug']}.html"


def fmt(text: str) -> str:
    """Escape, then *word* -> lime, [x] -> placeholder."""
    t = html.escape(text)
    t = re.sub(r"\*([^*]+)\*", r'<b class="lime">\1</b>', t)
    return re.sub(r"\[([^\]]+)\]", r'<span class="ph">[\1]</span>', t)


CSS = """
@font-face { font-family: Poppins; font-weight: 700; src: url(fonts/Poppins-Bold.ttf); }
@font-face { font-family: Inter; src: url(fonts/Inter.ttf); }
:root { --lime: #C6FF00; --lime-hi: #EAFF7A; --lime-lo: #8FC400; --muted: #a3a3a3; }
* { box-sizing: border-box; }
body { margin: 0; color: #fff; font: 16px/1.6 Inter, system-ui, sans-serif;
  background: radial-gradient(ellipse at 50% 0%, #262626 0%, #000 70%) fixed, #000; }
main { max-width: 720px; margin: 0 auto; padding: 32px 16px 64px; }
header { text-align: center; margin-bottom: 28px; }
header img { width: 72px; }
h1 { font: 700 28px/1.25 Poppins, sans-serif; margin: 12px 0 8px;
  background: linear-gradient(90deg, var(--lime-hi), var(--lime), var(--lime-lo));
  -webkit-background-clip: text; background-clip: text; color: transparent; }
header p { color: #d4d4d4; margin: 0; }
h2 { font: 700 19px/1.35 Poppins, sans-serif; margin: 0 0 10px; }
.card { background: #111; border: 1px solid #262626; border-radius: 16px; padding: 18px; margin: 14px 0;
  box-shadow: 0 10px 30px rgba(0,0,0,.5); }
.card p { margin: 0; color: #e6e6e6; }
ul { margin: 0; padding-left: 20px; color: #e6e6e6; }
.lime { color: var(--lime); }
.ph { color: var(--lime-hi); background: rgba(198,255,0,.08); border-radius: 4px; padding: 0 3px; }
.prompt { position: relative; background: #0a0a0a; border: 1px solid rgba(198,255,0,.35); border-radius: 12px;
  padding: 14px 14px 48px; color: #f2f2f2; white-space: pre-wrap; }
button { position: absolute; right: 10px; bottom: 10px; font: 600 14px Inter, sans-serif; color: #000;
  background: var(--lime); border: 0; border-radius: 999px; padding: 7px 14px; cursor: pointer; }
a.link { display: block; text-decoration: none; color: #fff; }
a.link h2 { margin: 0 0 4px; }
a.link p { color: var(--muted); font-size: 14px; }
footer { text-align: center; color: var(--muted); font-size: 14px; margin-top: 36px; }
footer a { color: var(--lime); }
"""

JS = """
document.querySelectorAll('.prompt button').forEach(b => b.onclick = () => {
  navigator.clipboard.writeText(b.parentElement.dataset.text).then(() => {
    b.textContent = 'Copied ✓'; setTimeout(() => b.textContent = 'Copy', 1500);
  });
});
"""


def page(title: str, subtitle: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} | Prompt Pandit</title>
<meta name="description" content="{html.escape(subtitle)}">
<link rel="icon" href="watermark.png"><link rel="stylesheet" href="style.css"></head>
<body><main>
<header><img src="watermark.png" alt="Prompt Pandit"><h1>{html.escape(title)}</h1><p>{fmt(subtitle)}</p></header>
{body}
<footer>Free from <a href="https://www.instagram.com/promptpandit.in/">@promptpandit.in</a>: roz naye AI prompts &amp; tools.</footer>
</main><script>{JS}</script></body></html>
"""


def section(s: dict) -> str:
    out = f'<section class="card"><h2>{fmt(s["h"])}</h2>'
    if "text" in s:
        out += f"<p>{fmt(s['text'])}</p>"
    if "list" in s:
        out += "<ul>" + "".join(f"<li>{fmt(x)}</li>" for x in s["list"]) + "</ul>"
    if "prompt" in s:
        out += (f'<div class="prompt" data-text="{html.escape(s["prompt"], quote=True)}">'
                f"{fmt(s['prompt'])}<button>Copy</button></div>")
    return out + "</section>"


def main():
    data = json.loads(SRC.read_text())
    OUT.mkdir(exist_ok=True)
    (OUT / "fonts").mkdir(exist_ok=True)
    for f in ("Poppins-Bold.ttf", "Inter.ttf", "OFL-Poppins.txt", "OFL-Inter.txt"):   # fonts + their licences
        shutil.copy(ROOT / "templates" / "fonts" / f, OUT / "fonts" / f)
    shutil.copy(ROOT / "templates" / "brand" / "watermark_trimmed.png", OUT / "watermark.png")
    (OUT / "style.css").write_text(CSS)
    (OUT / ".nojekyll").write_text("")

    links = []
    for r in data["rewards"]:
        body = "".join(section(s) for s in r["sections"])
        (OUT / f"{r['slug']}.html").write_text(page(r["title"], r["subtitle"], body))
        links.append(f'<a class="link card" href="{r["slug"]}.html"><h2>{fmt(r["title"])}</h2>'
                     f'<p>{fmt(r["subtitle"])}</p></a>')
        print(f"{r['keyword']:<10} -> {reward_url(r)}")
    (OUT / "index.html").write_text(page("Free AI prompt packs",
                                         "Students aur job seekers ke liye. Copy karo, apni details bharo, use karo.",
                                         "".join(links)))
    print(f"wrote {len(links)} pages + index to docs/")


if __name__ == "__main__":
    main()
