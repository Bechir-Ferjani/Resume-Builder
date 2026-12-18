"""Layout previews (PDF + PNG thumbnail) and the HTML picker gallery."""

from __future__ import annotations

import html
import json
import shutil
import subprocess
import sys
from pathlib import Path

from . import tex
from .layouts import Layout
from .paths import GALLERY, PYLIBS_DIR


def build_preview(layout: Layout, engine: tex.Engine, offline: bool = False) -> tex.Result:
    build_dir = layout.dir / ".preview-build"
    res = tex.compile_tex(layout.dir, layout.main, build_dir, engine, offline=offline)
    if res.ok and res.pdf:
        shutil.copyfile(res.pdf, layout.preview_pdf)
        shutil.rmtree(build_dir, ignore_errors=True)
        make_png(layout.preview_pdf, layout.preview_png)
    return res


def make_png(pdf: Path, png: Path, width: int = 900) -> bool:
    """Render page 1 of `pdf` to `png` with whatever tool is available."""
    if str(PYLIBS_DIR) not in sys.path and PYLIBS_DIR.exists():
        sys.path.insert(0, str(PYLIBS_DIR))
    try:
        try:
            import pymupdf
        except ImportError:
            import fitz as pymupdf  # older PyMuPDF

        with pymupdf.open(pdf) as doc:
            page = doc[0]
            zoom = width / page.rect.width
            page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom)).save(png)
        return True
    except Exception:  # noqa: BLE001 - optional dependency
        pass
    tools = [
        ("pdftoppm", lambda exe: [exe, "-png", "-f", "1", "-l", "1", "-scale-to-x", str(width),
                                  "-scale-to-y", "-1", "-singlefile", str(pdf), str(png.with_suffix(""))]),
        ("mutool", lambda exe: [exe, "draw", "-o", str(png), "-w", str(width), str(pdf), "1"]),
        ("magick", lambda exe: [exe, "-density", "150", f"{pdf}[0]", "-resize", f"{width}x", str(png)]),
    ]
    for name, build in tools:
        exe = shutil.which(name)
        if exe and subprocess.run(build(exe), capture_output=True).returncode == 0 and png.exists():
            return True
    return False


def write_gallery(layouts: list[Layout]) -> Path:
    cards = []
    for lay in layouts:
        if lay.preview_png.exists():
            media = f'<img src="{lay.id}/preview.png" alt="{html.escape(lay.name)} preview" loading="lazy">'
        elif lay.preview_pdf.exists():
            media = (f'<iframe src="{lay.id}/preview.pdf#toolbar=0&navpanes=0&scrollbar=0&view=FitH" '
                     f'title="{html.escape(lay.name)} preview" tabindex="-1"></iframe>')
        else:
            media = '<div class="empty">No preview yet<br><code>python resume.py previews</code></div>'
        tags = "".join(f"<span class=tag>{html.escape(t)}</span>" for t in lay.tags)
        if lay.photo:
            tags = "<span class='tag photo'>photo</span>" + tags
        problems = "".join(f"<p class=problem>⚠ {html.escape(p)}</p>" for p in lay.problems)
        cards.append(f"""
      <article class="card" data-id="{html.escape(lay.id)}" tabindex="0">
        <div class="media">{media}<div class="shield"></div></div>
        <div class="body">
          <h2>{html.escape(lay.name)}</h2>
          <div class="tags">{tags}</div>
          <p>{html.escape(lay.description) or '&nbsp;'}</p>{problems}
          <div class="pick"><code>{html.escape(lay.id)}</code><button type="button">Use this layout</button></div>
        </div>
      </article>""")

    page = TEMPLATE.replace("{{CARDS}}", "".join(cards) or "<p>No layouts found in layouts/.</p>")
    page = page.replace("{{COUNT}}", str(len(layouts)))
    page = page.replace("{{IDS}}", json.dumps([l.id for l in layouts]))
    GALLERY.write_text(page, encoding="utf-8")
    return GALLERY


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Choose a resume layout</title>
<style>
  :root { --bg:#f4f4f1; --card:#fff; --ink:#1d1d1b; --muted:#6b6b66; --line:#e2e1dc; --accent:#1f4e79; }
  * { box-sizing: border-box; }
  body { margin:0; font:15px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; background:var(--bg); color:var(--ink); }
  header { padding:32px 40px 8px; max-width:1400px; margin:auto; }
  h1 { margin:0 0 4px; font-size:26px; letter-spacing:-.01em; }
  header p { margin:0; color:var(--muted); }
  main { display:grid; grid-template-columns:repeat(auto-fill, minmax(280px, 1fr)); gap:24px; padding:24px 40px 48px; max-width:1400px; margin:auto; }
  .card { background:var(--card); border:1px solid var(--line); border-radius:12px; overflow:hidden; display:flex; flex-direction:column;
          cursor:pointer; transition:transform .15s, box-shadow .15s, border-color .15s; outline:none; }
  .card:hover, .card:focus-visible { transform:translateY(-3px); box-shadow:0 10px 28px rgba(0,0,0,.09); }
  .card.selected { border-color:var(--accent); box-shadow:0 0 0 3px var(--accent); }
  .media { position:relative; aspect-ratio:210/297; background:#eceae4; border-bottom:1px solid var(--line); overflow:hidden; }
  .media img, .media iframe { width:100%; height:100%; border:0; display:block; object-fit:cover; object-position:top; }
  .media iframe { pointer-events:none; }
  .shield { position:absolute; inset:0; }
  .empty { height:100%; display:flex; flex-direction:column; align-items:center; justify-content:center; color:var(--muted); text-align:center; gap:6px; }
  .body { padding:14px 16px 16px; display:flex; flex-direction:column; gap:6px; flex:1; }
  h2 { margin:0; font-size:17px; }
  .body p { margin:0; color:var(--muted); font-size:14px; flex:1; }
  .body p.problem { color:#a4361f; flex:0; }
  .tags { display:flex; flex-wrap:wrap; gap:6px; }
  .tag { font-size:12px; padding:1px 8px; border-radius:99px; background:#efeee9; color:#4a4a45; }
  .tag.photo { background:#e3edf6; color:var(--accent); }
  .pick { display:flex; align-items:center; justify-content:space-between; gap:8px; margin-top:6px; }
  code { font:13px ui-monospace, Consolas, monospace; background:#f1f0ec; padding:2px 6px; border-radius:6px; }
  button { font:inherit; font-size:13px; border:0; border-radius:8px; padding:6px 12px; background:var(--ink); color:#fff; cursor:pointer; }
  .card.selected button { background:var(--accent); }
  #toast { position:fixed; left:50%; bottom:24px; transform:translateX(-50%) translateY(120%); background:var(--ink); color:#fff;
           padding:12px 18px; border-radius:10px; transition:transform .2s, opacity .2s; max-width:90vw; opacity:0; pointer-events:none; }
  #toast.show { transform:translateX(-50%) translateY(0); opacity:1; }
</style>
</head>
<body>
<header>
  <h1>Choose a resume layout</h1>
  <p>{{COUNT}} layout(s) in <code>layouts/</code>. Click one, then tell the agent its id (it is copied to your clipboard).</p>
</header>
<main>{{CARDS}}
</main>
<div id="toast" role="status"></div>
<script>
  const toast = document.getElementById('toast');
  function choose(card) {
    document.querySelectorAll('.card.selected').forEach(c => c.classList.remove('selected'));
    card.classList.add('selected');
    const id = card.dataset.id;
    const msg = 'Use the "' + id + '" layout';
    (navigator.clipboard ? navigator.clipboard.writeText(msg) : Promise.reject()).then(
      () => show('Copied: ' + msg + ' — paste it to the agent'),
      () => show('Tell the agent: ' + msg));
  }
  function show(text) { toast.textContent = text; toast.classList.add('show'); clearTimeout(show.t); show.t = setTimeout(() => toast.classList.remove('show'), 4000); }
  document.querySelectorAll('.card').forEach(card => {
    card.addEventListener('click', () => choose(card));
    card.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); choose(card); } });
  });
</script>
</body>
</html>
"""
