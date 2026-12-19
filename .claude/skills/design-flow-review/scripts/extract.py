"""Extract every screen mockup from the design doc.

  python extract.py path/to/flowmap.json

Writes screens.json (data for the viewer/audit) and screens.txt (one block per screen: id · title, NOTE, UI text,
CONTROLS) next to the config. Read screens.txt end to end before writing or reviewing flows: it is the fastest way
to know every screen, every button and every note.
"""
import pathlib
import sys
from collections import Counter

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import flowlib as fl  # noqa: E402

if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    cfg = fl.load_config(sys.argv[1])
    screens, sections, _ = fl.extract(cfg)
    js = fl.write_screen_files(cfg, screens, sections)
    st = Counter(v["st"] for v in screens.values())
    no_ctl = [k for k, v in screens.items() if not v["controls"]]
    no_title = [k for k, v in screens.items() if v["t"] == k]
    print(f"screens: {len(screens)} | sections with screens: {len(sections)} | stages: {dict(st)}")
    print(f"controls found: {sum(len(v['controls']) for v in screens.values())} | screens without controls: {len(no_ctl)} | without a title: {len(no_title)}")
    if len(no_ctl) > len(screens) / 3:
        print("  hint: many screens have no controls → check the `controls` selectors (detect.py lists likely classes)")
    if no_title:
        print("  hint: some screens have no title → check `title_sel` / `title_exclude`:", ", ".join(no_title[:8]))
    print(f"→ {js}\n→ {fl.p(cfg, cfg['screens_txt'])}")
