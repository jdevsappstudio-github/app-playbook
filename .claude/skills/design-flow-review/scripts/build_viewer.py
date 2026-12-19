"""Build the interactive flow viewer (one HTML file) for a design doc.

  python build_viewer.py path/to/flowmap.json [--open]

Reads the config, extracts every screen mockup from the design doc (also writes screens.json + screens.txt),
parses the flow files (arrow format), adds the audit report and extra markdown pages as tabs, and writes `out`.
Mockups render inside shadow roots with the doc's own CSS, so the doc can never break the viewer chrome.
Layout uses dagre and markdown uses marked, both from jsDelivr at view time (offline: simple column layout, plain text).
"""
import html
import json
import os
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import flowlib as fl  # noqa: E402

ASSETS = pathlib.Path(__file__).resolve().parent.parent / "assets"


def build(cfg_path, open_after=False):
    cfg = fl.load_config(cfg_path)
    out = fl.p(cfg, cfg["out"])
    out.parent.mkdir(parents=True, exist_ok=True)
    screens, sections, doc = fl.extract(cfg)
    fl.write_screen_files(cfg, screens, sections)
    warn = []
    flows = fl.load_flows(cfg, warn)

    syms = fl.sprite(doc)
    pre_doc = fl.rel_prefix(out.parent, fl.p(cfg, cfg["doc"]).parent)
    doc_rel = os.path.relpath(fl.p(cfg, cfg["doc"]), out.parent).replace("\\", "/")
    for v in screens.values():
        v["html"] = fl.html_url_fix(fl.inline_uses(v["html"], syms), pre_doc)
        v["note"] = fl.inline_uses(v["note"], syms)
        v.pop("text", None)
    head_css, shadow_css, head_links, shadow_links = fl.doc_styles(cfg, doc, out.parent)

    pages = []
    for pg in cfg["pages"]:
        f = fl.p(cfg, pg["file"])
        if f.exists():
            pages.append({"title": pg["title"], "md": f.read_text(encoding="utf-8")})
    audit = fl.p(cfg, cfg["audit_out"])
    if audit and audit.exists():
        pages.append({"title": "Audit", "md": audit.read_text(encoding="utf-8")})

    stages = [cfg["main_stage"]] + sorted({v["st"] for v in screens.values()} - {cfg["main_stage"]})
    groups = []
    for f in flows:
        if f["group"] not in groups:
            groups.append(f["group"])
    groups.sort(key=lambda g: (g.lower() != "overview", g.lower().startswith("state")))
    unknown = sorted({r for f in flows for e in f["edges"] for r in (e[0], e[2]) if fl.node_kind(r, screens) == "unknown"})

    data = {"title": cfg["title"], "doc": doc_rel, "screens": screens, "sections": sections, "flows": flows, "groups": groups,
            "stages": stages, "main": cfg["main_stage"], "css": shadow_css, "cssLinks": shadow_links, "pages": pages}
    data_json = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    links = "\n".join(f'<link rel="stylesheet" href="{h}">' for h in head_links)
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{html.escape(cfg['title'])} · Flows</title>
{links}
<style>{head_css}</style>
<style>{(ASSETS / 'viewer.css').read_text(encoding='utf-8')}</style>
</head>
<body class="fv">
<header class="fv-top">
  <button id="fv-sidebtn" class="fv-iconbtn" title="Show or hide the side panel ( [ )" aria-label="Show or hide the side panel" aria-expanded="true">☰</button>
  <div class="fv-brand">{html.escape(cfg['title'])} <span>flows</span></div>
  <nav class="fv-tabs" id="fv-tabs" role="tablist"></nav>
  <input id="fv-q" type="search" placeholder="Search flows &amp; screens…" aria-label="Search">
  <a class="fv-doc" href="{html.escape(doc_rel)}" target="_blank">Design doc ↗</a>
</header>
<div class="fv-body">
  <aside class="fv-side" id="fv-side"></aside>
  <main class="fv-main" id="fv-main">
    <div class="fv-canvas" id="fv-canvas" tabindex="0" aria-label="Flow canvas: drag to move, wheel to zoom">
      <div class="fv-world" id="fv-world"></div>
      <div class="fv-tools">
        <button id="fv-zout" title="Zoom out (-)">−</button><span id="fv-zl">100%</span><button id="fv-zin" title="Zoom in (+)">+</button>
        <button id="fv-fit" title="Fit (0)">Fit</button><span class="sep"></span>
        <button id="fv-mode" title="Real mockups or simple boxes">Boxes</button>
        <button id="fv-dir" title="Left→right or top→bottom">↓ Top-down</button>
      </div>
      <div class="fv-flowtitle" id="fv-flowtitle"></div>
      <div class="fv-legend" id="fv-legend"></div>
    </div>
    <div class="fv-page" id="fv-page" hidden></div>
  </main>
  <aside class="fv-drawer" id="fv-drawer" hidden></aside>
</div>
<script id="fv-data" type="application/json">{data_json}</script>
<script src="https://cdn.jsdelivr.net/npm/dagre@0.8.5/dist/dagre.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/marked@12/marked.min.js"></script>
<script>
{(ASSETS / 'viewer.js').read_text(encoding='utf-8')}
</script>
</body></html>
"""
    out.write_text(page, encoding="utf-8")
    n_edges = sum(len(f["edges"]) for f in flows)
    print(f"screens: {len(screens)} in {len(sections)} sections | stages: {', '.join(stages)} | flows: {len(flows)} "
          f"({n_edges} arrows; groups: {', '.join(groups) or '-'}) | pages: {', '.join(x['title'] for x in pages) or '-'}")
    print(f"unknown ids in flows: {unknown or 'none'} | unparsed arrow-like lines: {len(warn)} | icons inlined: {len(syms)}")
    for w in warn[:10]:
        print("  unparsed:", w)
    print(f"→ {out}  ({out.stat().st_size // 1024} KB)")
    if open_after:
        if sys.platform.startswith("win"):
            os.startfile(out)  # noqa: S606
        else:
            subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", str(out)], check=False)
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    build(sys.argv[1], "--open" in sys.argv)
