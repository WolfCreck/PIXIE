"""Static business website generator — PIXIE builds and updates the user's site."""
import json
from pathlib import Path

from . import files

SITE_DIRNAME = "business-site"

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: system-ui, sans-serif; color: #222; line-height: 1.6; }}
  header {{ background: {accent}; color: #fff; text-align: center; padding: 80px 20px; }}
  header h1 {{ font-size: 2.6rem; margin-bottom: 8px; }}
  header p {{ font-size: 1.2rem; opacity: 0.9; }}
  section {{ max-width: 900px; margin: 0 auto; padding: 48px 20px; }}
  h2 {{ color: {accent}; margin-bottom: 16px; }}
  .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px; }}
  .card {{ background: #f6f6fa; border-radius: 12px; padding: 20px; }}
  .card h3 {{ margin-bottom: 8px; }}
  footer {{ background: #1a1a26; color: #aaa; text-align: center; padding: 32px 20px; }}
  a {{ color: {accent}; }}
</style>
</head>
<body>
<header>
  <h1>{title}</h1>
  <p>{tagline}</p>
</header>
<section id="about">
  <h2>About</h2>
  <p>{about}</p>
</section>
<section id="services">
  <h2>What we offer</h2>
  <div class="cards">{cards}</div>
</section>
<footer>
  <p><strong>{title}</strong> — {contact_text}</p>
</footer>
</body>
</html>
"""


def _clean(name: str) -> str:
    return "".join(c for c in name if c.isalnum() or c in "-_ .").strip() or "page"


def build_website(content: dict) -> str:
    """content: title, tagline, about, services [{name, description}], contact, accent."""
    title = content.get("title", "My Business")
    services = content.get("services") or []
    cards = "".join(
        f'<div class="card"><h3>{s.get("name", "")}</h3><p>{s.get("description", "")}</p></div>'
        for s in services
    )
    contact = content.get("contact") or {}
    contact_bits = [f'{k}: {v}' for k, v in contact.items()]
    html = TEMPLATE.format(
        title=title,
        tagline=content.get("tagline", ""),
        about=content.get("about", ""),
        cards=cards,
        contact_text=" — ".join(contact_bits),
        accent=content.get("accent", "#7c5cff"),
    )
    site = Path(files.ensure_workspace()) / SITE_DIRNAME / _clean(title)
    site.mkdir(parents=True, exist_ok=True)
    (site / "index.html").write_text(html, encoding="utf-8")
    (site / "content.json").write_text(json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8")
    return f"website built at workspace:{SITE_DIRNAME}/{_clean(title)}/index.html — open it in a browser, or upload the folder to any host (Netlify, GitHub Pages, cPanel)"
