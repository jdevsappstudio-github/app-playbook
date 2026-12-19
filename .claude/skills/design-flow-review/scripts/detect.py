"""Look at an unknown design doc and suggest a config.

  python detect.py path/to/design.html [path/to/write/flowmap.json]

Prints the repeated elements that look like screen mockups, labels, sections and controls, then writes a draft
config (only if the target file does not exist yet). Always check the draft against a few real screens in the doc:
the heuristics guess from class names and nesting.
"""
import json
import pathlib
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from htmlmap import Doc  # noqa: E402

SCREENISH = re.compile(r"phone|screen|device|mock|frame|artboard|canvas|shot", re.I)
LABELISH = re.compile(r"lbl|label|caption|title|name|desc|note", re.I)
CTRL = re.compile(r"btn|button|cta|link|fab|action|menu-item|tab\b|nav-item", re.I)
INPLACE = re.compile(r"tog|switch|seg|chip|radio|check|slider|stepper|sbtn|pill", re.I)
ROWISH = re.compile(r"(^|-)(row|item|cell|list-item|tile)$", re.I)
CHEV = re.compile(r"chev|caret|arrow|next|more", re.I)
BACK = re.compile(r"back", re.I)


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    src = pathlib.Path(sys.argv[1]).resolve()
    doc = Doc(src.read_text(encoding="utf-8"))
    by_cls = defaultdict(list)
    for e in doc.els:
        for c in e.classes:
            by_cls[c].append(e)

    # screen candidates: repeated classes whose elements are big-ish and contain controls/text
    cands = []
    for c, els in by_cls.items():
        if len(els) < 3:
            continue
        sizes = [e.end - e.start for e in els]
        avg = sum(sizes) / len(sizes)
        if avg < 600:
            continue
        score = len(els) * (3 if SCREENISH.search(c) else 1) * min(avg / 2000, 3)
        cands.append((score, c, len(els), int(avg)))
    cands.sort(reverse=True)
    print("SCREEN candidates (class · count · avg size):")
    for s, c, n, a in cands[:10]:
        print(f"  .{c:24} {n:4}  {a:6}")

    # wrapper + mockup + label pattern: class W whose children include a screenish class and a labelish class
    best = None
    for s, c, n, a in cands[:15]:
        kids = Counter(k for e in by_cls[c] for ch in e.children for k in ch.classes)
        mock = next((k for k, m in kids.most_common() if SCREENISH.search(k) and not LABELISH.search(k) and k != c and m >= n * 0.6), None)
        lbl = next((k for k, m in kids.most_common() if LABELISH.search(k) and m >= n * 0.6), None)
        if mock and lbl:
            best = (c, mock, lbl)
            break
    screen_cls = best[0] if best else (cands[0][1] if cands else None)
    mock_cls = best[1] if best else None
    lbl_cls = best[2] if best else None
    print(f"\nPROPOSED: screen=.{screen_cls}  mockup={'.' + mock_cls if mock_cls else '(the screen itself)'}  title_sel={'.' + lbl_cls if lbl_cls else '?'}")

    scope = by_cls.get(mock_cls or screen_cls or "", [])
    inside = Counter()
    for m in scope:
        for e in doc.els:
            if m.start < e.start and e.end <= m.end:
                for c in e.classes:
                    inside[c] += 1
    container = re.compile(r"(-|_)(row|group|bar|wrap|list|grid)$|s$")  # btn-row, chips, tabs … hold controls, aren't one
    ctl = [c for c, _ in inside.most_common() if CTRL.search(c) and not INPLACE.search(c) and not container.search(c)]
    inp = [c for c, _ in inside.most_common() if INPLACE.search(c) and not container.search(c) and not re.search(r"bg|dot|thumb|icon", c)]
    rows = [c for c, _ in inside.most_common() if ROWISH.search(c)]
    chev = [c for c, _ in inside.most_common() if CHEV.search(c)]
    back = [c for c, _ in inside.most_common() if BACK.search(c)]
    print("CONTROL classes inside mockups:", ", ".join(f".{c}({inside[c]})" for c in ctl[:14]) or "-")
    print("IN-PLACE classes:", ", ".join(f".{c}({inside[c]})" for c in inp[:12]) or "-")
    print("ROW classes:", ", ".join(f".{c}({inside[c]})" for c in rows[:8]) or "-", "| chevron-ish:", ", ".join("." + c for c in chev[:6]) or "-")
    print("BACK classes:", ", ".join("." + c for c in back[:4]) or "-")
    note = None
    if lbl_cls:
        sample = by_cls[lbl_cls][:20]
        tags = Counter(ch.tag for e in sample for ch in e.children)
        if tags.get("i"):
            note = f".{lbl_cls} > i"
        badge = [c for c in Counter(k for e in sample for ch in e.children for k in ch.classes) if "badge" in c]
        print(f"LABEL children tags: {dict(tags)} | badge classes: {badge}")
    h2 = len([e for e in doc.els if e.tag == "h2"])
    sec_cls = [c for c, els in by_cls.items() if re.fullmatch(r"sec|section|chapter|part", c) and any(ch.tag in ("h2", "h1") for e in els for ch in e.children)]
    print(f"SECTIONS: h2 × {h2}" + (f" · class .{sec_cls[0]} (contains h2)" if sec_cls else ""))
    syms = len([e for e in doc.els if e.tag == "symbol"])
    print(f"ICON SPRITE: {syms} <symbol> elements (inlined into mockups automatically)")
    ids = sum(1 for e in by_cls.get(screen_cls or "", []) if e.get("id"))
    print(f"SCREEN IDS: {ids} of {len(by_cls.get(screen_cls or '', []))} screens have an id (others get <section>-<n>; the doc's own links can't target them)")

    cfg = {
        "title": re.sub(r"\s+", " ", (doc.text(doc.first("title")) if doc.first("title") else src.stem)).strip(),
        "doc": None, "out": "flow-viewer.html", "flows": ["flows.md"],
        "screen": "." + screen_cls if screen_cls else None,
        "mockup": "." + mock_cls if mock_cls else None,
        "title_sel": "." + lbl_cls if lbl_cls else None,
        "note": note,
        "tags": f".{lbl_cls} .badge" if lbl_cls else None,
        "section": "." + sec_cls[0] if sec_cls else "h2",
        "section_name": "h2" if sec_cls else None,
        "controls": ["button", "a", "[role=button]"] + ["." + c for c in ctl[:10]],
        "rows": [{"sel": "." + rows[0], "if": "." + chev[0], "text": None}] if rows and chev else [],
        "back": "." + back[0] if back else None,
        "in_place": ["." + c for c in inp[:10]],
        "stages": [],
    }
    if len(sys.argv) > 2:
        out = pathlib.Path(sys.argv[2]).resolve()
        cfg["doc"] = str(pathlib.Path(__import__("os").path.relpath(src, out.parent))).replace("\\", "/")
        if out.exists():
            print(f"\n{out} exists: not overwritten. Draft:\n" + json.dumps(cfg, indent=2))
        else:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
            print(f"\ndraft config → {out}  (check it, then run extract.py)")
    else:
        print("\nDraft config:\n" + json.dumps(cfg, indent=2))


if __name__ == "__main__":
    main()
