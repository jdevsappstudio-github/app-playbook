"""Shared code for the design-flow-review scripts: config, screen extraction, flow parsing, CSS for sandboxed mockups.

Config: a JSON file (see references/config.md). Every path in it is relative to the config file's folder.
"""
import html as _html
import json
import os
import pathlib
import re

from htmlmap import Doc, to_text

DEFAULTS = {
    "title": "Design flows",
    "doc": None,                      # the design HTML doc (required)
    "out": "flow-viewer.html",        # viewer output
    "flows": ["flows.md"],            # arrow-format flow files (missing files are skipped)
    "flows_region": None,             # optional [start_regex, end_regex] on lines, e.g. ["^##\\s*5\\b", "^##\\s*6\\b"]
    "pages": [],                      # extra markdown tabs: [{"title": "Review", "file": "review.md"}]
    "screens_json": "screens.json",
    "screens_txt": "screens.txt",
    "audit_out": "audit.md",
    # how screens are found
    "screen": None,                   # one element per screen (mockup + its label), e.g. ".phone-wrap"
    "mockup": None,                   # part drawn as the picture, inside `screen` (default: the screen element itself)
    "title_sel": None,                # where the screen title is, inside `screen`
    "title_exclude": [".badge", "i", "em", "small"],
    "note": None,                     # optional note/annotation, inside `screen` (kept as HTML)
    "tags": None,                     # optional tag/badge elements, inside `screen`
    "id_attr": "id",                  # screen id attribute on `screen` or `mockup`; missing → <section>-<n>
    "section": "h2",                  # elements that start a section, in document order
    "section_name": None,             # optional: take the section name from this element inside `section`
    "stages": [],                     # [{"match": "regex on section name/id", "stage": "v2"}] first match wins
    "main_stage": "main",
    # controls on a mockup (for the dead-end audit)
    "controls": ["button", "a", "[role=button]", ".btn", ".button", ".cta", ".fab", ".link-btn", ".mini-btn", ".icon-btn"],
    "rows": [],                       # [{"sel": ".row", "if": ".chev", "text": ".row-t"}] rows that open something
    "back": None,                     # back-arrow selector → control "Back"
    "in_place": [],                   # selectors for controls that change a value in place (toggles, segments, chips)
    # audit
    "audit_stage": None,              # default screen stage to audit (default: main_stage)
    "audit_groups": None,             # flow groups whose arrows count for STUCK/NEW (default: all)
    "ignore_note": ["superseded"],    # screens whose note contains one of these are skipped by the audit
    "returns": ["SYS:share", "SYS:tts", "SYS:dialer", "SYS:camera", "SYS:browser"],  # system UI that hands back to its caller
    "wrap_ancestors": True,           # re-create the mockup's ancestors (display:contents) so descendant CSS still matches
}


def load_config(path):
    path = pathlib.Path(path).resolve()
    cfg = dict(DEFAULTS)
    cfg.update(json.loads(path.read_text(encoding="utf-8")))
    cfg["_dir"] = path.parent
    cfg["_path"] = path
    if not cfg["doc"]:
        raise SystemExit("config: 'doc' (the design HTML file) is required")
    return cfg


def p(cfg, rel):
    """Absolute path for a config-relative path."""
    return (cfg["_dir"] / rel).resolve() if rel else None


def slug(s, n=24):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s[:n].strip("-") or "sec"


def sec_slug(name, el_id):
    if el_id:
        return el_id
    first = re.split(r"[\s·:—–-]+", name.strip())[0] if name.strip() else ""
    return first.lower() if re.fullmatch(r"[A-Za-z]{0,3}\d{1,3}|[A-Za-z]\d?", first) else slug(name, 16)


# ───────────────────────── screens ─────────────────────────
def extract(cfg, doc=None):
    """→ (screens dict, sections list, doc). Screen: t, s, st, note(HTML), tags, html, controls, wrap, anchor, text."""
    src_path = p(cfg, cfg["doc"])
    doc = doc or Doc(src_path.read_text(encoding="utf-8"))
    if not cfg["screen"]:
        raise SystemExit("config: 'screen' selector is required (run detect.py for suggestions)")
    secs = []
    for el in doc.select(cfg["section"]):
        name_el = doc.first(cfg["section_name"], el) if cfg["section_name"] else None
        name = doc.text(name_el or el)
        sid = el.get("id") or (name_el.get("id") if name_el else None)
        secs.append({"start": el.start, "id": sec_slug(name, sid), "name": name, "anchor": bool(sid)})
    seen_ids = {}
    for s in secs:  # unique section ids
        k = s["id"]
        seen_ids[k] = seen_ids.get(k, 0) + 1
        if seen_ids[k] > 1:
            s["id"] = f"{k}-{seen_ids[k]}"

    def section_of(pos):
        cur = None
        for s in secs:
            if s["start"] <= pos:
                cur = s
            else:
                break
        return cur

    def stage_of(sec):
        for r in cfg["stages"]:
            if sec and (re.search(r["match"], sec["name"], re.I) or re.search(r["match"], sec["id"], re.I)):
                return r["stage"]
        return cfg["main_stage"]

    screens, counter, used_secs = {}, {}, []
    containers = doc.select(cfg["screen"])
    containers = [c for c in containers if not any(a in containers for a in c.ancestors())]  # outermost only
    for c in containers:
        mock = doc.first(cfg["mockup"], c) if cfg["mockup"] else c
        if mock is None:
            continue
        sec = section_of(c.start)
        sid_sec = sec["id"] if sec else "top"
        rid = c.get(cfg["id_attr"]) or mock.get(cfg["id_attr"])
        anchor = bool(rid)
        if not rid:
            counter[sid_sec] = counter.get(sid_sec, 0) + 1
            rid = f"{sid_sec}-{counter[sid_sec]}"
        while rid in screens:
            rid += "x"
        title_el = doc.first(cfg["title_sel"], c) if cfg["title_sel"] else None
        note_el = doc.first(cfg["note"], c) if cfg["note"] else None
        tag_els = doc.select(cfg["tags"], c) if cfg["tags"] else []
        title = ""
        if title_el is not None:
            excl = [e for sel in cfg["title_exclude"] for e in doc.select(sel, title_el)]
            title = doc.text(title_el, excl)
        if not title:  # fall back to the first heading-like text inside the mockup
            h = doc.first("h1, h2, h3, h4, .title, .s-title, .ttl", mock)
            title = doc.text(h) if h else rid
        wrap = []
        if cfg["wrap_ancestors"]:
            for a in reversed(list(mock.ancestors())):
                if a.tag in ("html", "body"):
                    continue
                wrap.append([a.tag, a.get("class", "")])
        if sec and sec not in used_secs:
            used_secs.append(sec)
        screens[rid] = {
            "t": title, "s": sid_sec, "st": stage_of(sec), "anchor": anchor,
            "note": doc.inner(note_el).strip() if note_el is not None else "",
            "tags": [doc.text(t) for t in tag_els if doc.text(t)],
            "html": doc.outer(mock), "wrap": wrap,
            "controls": controls(cfg, doc, mock),
            "text": doc.text(mock, sep=" | "),
        }
    sections = [{"id": s["id"], "name": s["name"], "anchor": s["anchor"], "stage": stage_of(s)} for s in used_secs]
    if any(v["s"] == "top" for v in screens.values()):
        sections.insert(0, {"id": "top", "name": "(before the first section)", "anchor": False, "stage": cfg["main_stage"]})
    return screens, sections, doc


def controls(cfg, doc, mock):
    """[[kind, label, in_place]] for the tappable things on a mockup."""
    found = []
    def add(el, kind, label, in_place):
        if not label:
            label = el.get("aria-label") or el.get("title") or ""
        if label:
            found.append((el, kind, label[:80], in_place))
    ctl = doc.select(", ".join(cfg["controls"]), mock) if cfg["controls"] else []
    inpl = doc.select(", ".join(cfg["in_place"]), mock) if cfg["in_place"] else []
    inpl_set = set(id(e) for e in inpl)
    every = ctl + inpl
    for el in every:
        if any(o is not el and el.start < o.start and o.end <= el.end for o in every):
            continue  # holds other controls (e.g. a button row): a container, not a control
        kind = sorted(el.classes)[0] if el.classes else el.tag
        add(el, kind, doc.text(el), id(el) in inpl_set)
    for r in cfg["rows"]:
        for el in doc.select(r["sel"], mock):
            if r.get("if") and not doc.first(r["if"], el):
                continue
            t_el = doc.first(r["text"], el) if r.get("text") else None
            add(el, "row›", doc.text(t_el or el), False)
    if cfg["back"]:
        for el in doc.select(cfg["back"], mock):
            add(el, "back", doc.text(el) or "Back", True)
    out, seen = [], set()
    for el, kind, label, inp in sorted(found, key=lambda x: x[0].start):
        if (kind, label) not in seen:
            seen.add((kind, label))
            out.append([kind, label, inp])
    return out


def write_screen_files(cfg, screens, sections):
    js = p(cfg, cfg["screens_json"])
    js.write_text(json.dumps({"sections": sections, "screens": screens}, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = []
    for sec in sections:
        ids = [k for k, v in screens.items() if v["s"] == sec["id"]]
        if not ids:
            continue
        lines.append(f"\n######## {sec['name']}  [section {sec['id']} · stage {sec['stage']}]\n")
        for k in ids:
            v = screens[k]
            lines.append(f"## {k} · {v['t']}" + (f"   [{', '.join(v['tags'])}]" if v["tags"] else ""))
            if v["note"]:
                lines.append("NOTE: " + to_text(v["note"]))
            lines.append("UI: " + v["text"])
            if v["controls"]:
                lines.append("CONTROLS: " + " · ".join(f"[{c[0]}{'·in place' if c[2] else ''}] {c[1]}" for c in v["controls"]))
            lines.append("")
    p(cfg, cfg["screens_txt"]).write_text("\n".join(lines), encoding="utf-8")
    return js


# ───────────────────────── flows (arrow format, see references/flow-format.md) ─────────────────────────
NODE = r'(?P<{0}>[A-Za-z0-9_:.\-/]+)(?:\s+"(?P<{0}t>[^"]*)")?'
EDGE = re.compile(r"^\s*(?:[-*]\s+)?" + NODE.format("a") + r"\s*(?:--\((?P<lbl>.*)\)-->|-\.->|-->)\s*" + NODE.format("b") + r"(?P<rest>.*)$")
HEAD = re.compile(r"^\s*(?:#+\s*)?(STATE MACHINE|FLOW|STATES?)\b\s*[:·\-]?\s*(.*)$", re.I)


def split_group(title, states):
    m = re.match(r"^(\S[^·:]{0,15}?)\s*[·:]\s+(.+)$", title)
    if m:
        return m[1].strip(), m[2].strip()
    return ("States" if states else "Flows"), title.strip() or ("States" if states else "Flow")


def parse_flows(text, region=None, start_n=0, warn=None):
    if region:
        lines = text.splitlines()
        a = next((i for i, l in enumerate(lines) if re.search(region[0], l)), None)
        b = next((i for i, l in enumerate(lines) if a is not None and i > a and re.search(region[1], l)), None)
        text = "\n".join(lines[a + 1:b] if a is not None else lines)
    blocks, cur, heading, in_fence, states_ctx = [], None, "", False, False

    def new(title, states):
        g, t = split_group(title, states)
        b = {"id": f"f{start_n + len(blocks)}", "title": t, "group": g, "states": states, "edges": [], "titles": {}}
        blocks.append(b)
        return b

    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            continue
        if not s or s.startswith("//") or s.startswith("<!--"):
            continue
        h = HEAD.match(s)
        if h:
            states = h[1].lower().startswith("state")
            cur = new(h[2], states or states_ctx and not h[1].upper() == "FLOW")
            continue
        if not in_fence and s.startswith("#"):
            heading = s.lstrip("#").strip()
            states_ctx = "state" in heading.lower()
            cur = None
            continue
        m = EDGE.match(ln)
        if m:
            if cur is None:
                cur = new(heading or "Flow", states_ctx)
            cur["edges"].append([m["a"], (m["lbl"] or "").strip(), m["b"], "proposal" in ln.lower() or "-.->" in ln])
            for raw, t in ((m["a"], m["at"]), (m["b"], m["bt"])):
                if t and raw not in cur["titles"]:
                    cur["titles"][raw] = t
        elif in_fence:
            if "-->" in s and warn is not None:
                warn.append(s[:120])
            else:  # a plain line inside a fence names the next block
                cur = new(s.rstrip(":"), states_ctx)
    return [b for b in blocks if b["edges"]]


def load_flows(cfg, warn=None):
    flows = []
    for rel in cfg["flows"]:
        f = p(cfg, rel)
        if f and f.exists():
            flows += parse_flows(f.read_text(encoding="utf-8"), cfg["flows_region"], len(flows), warn)
    return flows


def node_kind(raw, screens):
    if raw.startswith("SYS:"):
        return "sys"
    if raw.startswith("NEW:"):
        return "new"
    if raw.startswith("END:"):
        return "end"
    if raw in screens:
        return "scr"
    return "state" if re.fullmatch(r"[A-Z][A-Z0-9_]*", raw) else "unknown"


# ───────────────────────── CSS + markup for sandboxed (shadow DOM) mockups ─────────────────────────
def css_rules(css):
    """Top-level rules → [(prelude, block or None)]; respects strings and comments."""
    out, i, n, buf = [], 0, len(css), ""
    while i < n:
        ch = css[i]
        if css.startswith("/*", i):
            j = css.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if ch in "\"'":
            j = i + 1
            while j < n and css[j] != ch:
                j += 2 if css[j] == "\\" else 1
            buf += css[i:j + 1]
            i = j + 1
            continue
        if ch == ";":
            if buf.strip():
                out.append((buf.strip(), None))
            buf, i = "", i + 1
            continue
        if ch == "{":
            depth, j = 1, i + 1
            while j < n and depth:
                if css.startswith("/*", j):
                    k = css.find("*/", j + 2)
                    j = n if k < 0 else k + 2
                    continue
                if css[j] in "\"'":
                    q, j = css[j], j + 1
                    while j < n and css[j] != q:
                        j += 2 if css[j] == "\\" else 1
                elif css[j] == "{":
                    depth += 1
                elif css[j] == "}":
                    depth -= 1
                j += 1
            out.append((buf.strip(), css[i + 1:j - 1]))
            buf, i = "", j
            continue
        buf += ch
        i += 1
    return out


def host_selector(sel):
    """:root / html / body at the start of a selector → :host (the mockup's shadow host)."""
    s, hit, compound = sel.strip(), False, ""
    for pat in (r":root", r"html", r"body"):
        m = re.match(pat + r"(?![\w-])", s)
        if m:
            hit = True
            s = s[m.end():]
            m2 = re.match(r"^((?:[.#][\w-]+|\[[^\]]+\]|:[\w-]+(?:\([^)]*\))?)+)", s)  # e.g. body.dark → :host(.dark)
            if m2:
                compound += m2[1]
                s = s[m2.end():]
            s = s.lstrip()
    if not hit:
        return sel.strip()
    return (f":host({compound})" if compound else ":host") + (" " + s if s else "")


def split_css(css, url_fix):
    """→ (head_css, shadow_css). @import/@font-face go to the page head (fonts must be declared at document level)."""
    head, shadow = [], []
    for pre, block in css_rules(css):
        low = pre.lower()
        if block is None:
            if low.startswith("@import"):
                head.append(url_fix(pre) + ";")
            elif not low.startswith("@charset"):
                shadow.append(pre + ";")
        elif low.startswith("@font-face"):
            head.append(f"{pre}{{{url_fix(block)}}}")
        elif low.startswith(("@media", "@supports", "@layer", "@container", "@document")):
            h2, s2 = split_css(block, url_fix)
            head.append(f"{pre}{{{h2}}}" if h2.strip() else "")
            shadow.append(f"{pre}{{{s2}}}")
        elif low.startswith("@"):
            shadow.append(f"{pre}{{{block}}}")
        else:
            sels = ", ".join(host_selector(x) for x in _split_sel(pre))
            shadow.append(f"{sels}{{{url_fix(block)}}}")
    return "\n".join(x for x in head if x), "\n".join(shadow)


def _split_sel(pre):
    out, depth, buf = [], 0, ""
    for ch in pre:
        depth += 1 if ch in "([" else -1 if ch in ")]" else 0
        if ch == "," and depth == 0:
            out.append(buf)
            buf = ""
        else:
            buf += ch
    out.append(buf)
    return [x for x in out if x.strip()]


def rel_prefix(from_dir, to_dir):
    r = os.path.relpath(to_dir, from_dir).replace("\\", "/")
    return "" if r == "." else r + "/"


def is_relative(u):
    return u and not re.match(r"^(?:[a-z][a-z0-9+.-]*:|//|#|/)", u, re.I)


def css_url_fixer(prefix):
    def fix(text):
        return re.sub(r"url\(\s*(['\"]?)([^'\")]+)\1\s*\)", lambda m: f"url({m[1]}{prefix + m[2] if is_relative(m[2]) else m[2]}{m[1]})", text) \
            if prefix else text
    return fix


def html_url_fix(markup, prefix):
    if not prefix:
        return markup
    return re.sub(r'\b(src|poster)=(["\'])(.*?)\2', lambda m: f'{m[1]}={m[2]}{prefix + m[3] if is_relative(m[3]) else m[3]}{m[2]}', markup)


def doc_styles(cfg, doc, out_dir):
    """→ (head_css, shadow_css, head_links, shadow_links) for the viewer page at out_dir."""
    doc_path = p(cfg, cfg["doc"])
    pre_doc = rel_prefix(out_dir, doc_path.parent)
    head, shadow, head_links, shadow_links = [], [], [], []
    for el in doc.els:
        if el.tag == "style":
            h, s = split_css(doc.inner(el), css_url_fixer(pre_doc))
            head.append(h)
            shadow.append(s)
        elif el.tag == "link" and "stylesheet" in el.get("rel", "").lower() and el.get("href"):
            href = el.get("href")
            if "font" in href.lower():
                head_links.append(href if not is_relative(href) else pre_doc + href)
            elif is_relative(href) and (doc_path.parent / href).exists():  # local stylesheet: inline it
                css_file = (doc_path.parent / href).resolve()
                h, s = split_css(css_file.read_text(encoding="utf-8"), css_url_fixer(rel_prefix(out_dir, css_file.parent)))
                head.append(h)
                shadow.append(s)
            else:
                shadow_links.append(href if not is_relative(href) else pre_doc + href)
    return "\n".join(head), "\n".join(shadow), head_links, shadow_links


def sprite(doc):
    """{id: (attrs, inner)} for every <symbol> in the doc (so <use href="#id"> can be inlined into shadow roots)."""
    out = {}
    for el in doc.els:
        if el.tag == "symbol" and el.get("id"):
            attrs = " ".join(f'{"viewBox" if k == "viewbox" else k}="{_html.escape(v, quote=True)}"' for k, v in el.attrs.items() if k != "id")
            out[el.get("id")] = (attrs, doc.inner(el))
    return out


USE = re.compile(r'<use\b[^>]*?(?:xlink:)?href=["\']#([^"\']+)["\'][^>]*?(?:/>|>\s*</use>)')


def inline_uses(markup, syms):
    if not syms:
        return markup
    return USE.sub(lambda m: f'<svg {syms[m[1]][0]} width="100%" height="100%">{syms[m[1]][1]}</svg>' if m[1] in syms else m[0], markup)
