"""Audit flows against the mockups: what is missing, stuck or wrong.

  python audit.py path/to/flowmap.json [--stage main] [--groups "v1.0,Overview,States"] [--all] [--labels] [--screen ID]

Checks (all are CANDIDATES: read each one and decide; matching is by words):
  UNKNOWN  a flow uses an id that is not a screen, SYS:, NEW: or an ALL_CAPS state (typo or missing screen)
  NEW      a flow uses a screen that is not designed yet (NEW:…)
  STUCK    a node that can be entered but never left (except END: nodes and `returns` in the config: share sheets etc.)
  NO-IN    a screen no arrow reaches            NO-OUT  a screen no arrow leaves        UNUSED  a screen in no flow
  DEAD     a control on a screen (button, link, row) with no arrow leaving that screen with a matching label
  LABEL    (--labels) an arrow whose label is not visible on its source screen
Scope: screens of --stage (default: config audit_stage or main_stage); STUCK/NEW/UNKNOWN use flows of --groups
(default: config audit_groups or all). DEAD looks at arrows from ALL flows. --all also lists in-place controls
(toggles, segments, Back) and screens whose note says one of `ignore_note`.
Writes the report to the config's audit_out (shown as the "Audit" tab after the next build) and prints it.
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import flowlib as fl  # noqa: E402

STOP = {"the", "a", "an", "to", "of", "and", "or", "my", "it", "on", "in", "for", "is", "this", "your", "you", "at", "i", "i'm", "with", "be", "by", "from"}


def words(s):
    return {w for w in re.findall(r"[a-z0-9₹$€£']+", (s or "").lower().replace("’", "'")) if w not in STOP and len(w) > 1}


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def label_match(control, label):
    cw, lw = words(control), words(re.sub(r"\(.*?\)", "", label))
    if not cw or not lw:
        return False
    c, l_ = control.lower(), label.lower()
    return len(cw & lw) >= min(2, len(cw)) or c in l_ or (len(l_) > 3 and l_.split(":")[0].strip() in c)


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    cfg = fl.load_config(sys.argv[1])
    screens, sections, _ = fl.extract(cfg)
    flows = fl.load_flows(cfg)
    stage = arg("--stage", cfg["audit_stage"] or cfg["main_stage"])
    groups = arg("--groups")
    groups = [g.strip() for g in groups.split(",")] if groups else cfg["audit_groups"]
    only = arg("--screen")
    show_all = "--all" in sys.argv
    scope_flows = [f for f in flows if not groups or f["group"] in groups]
    ignored = {k for k, v in screens.items() if not show_all and any(x.lower() in fl.to_text(v["note"]).lower() for x in cfg["ignore_note"])}
    in_scope = [k for k, v in screens.items() if (stage == "all" or v["st"] == stage) and k not in ignored and (not only or k == only)]

    out_all, in_all = {}, {}
    for f in flows:
        for a, lbl, b, _p in f["edges"]:
            out_all.setdefault(a, []).append((lbl, b, f))
            in_all.setdefault(b, []).append((lbl, a, f))
    titles = {}
    for f in flows:
        for k, t in f["titles"].items():
            titles.setdefault(k, t)
    nodes_scope = {r for f in scope_flows for e in f["edges"] for r in (e[0], e[2])}
    ins = {e[2] for f in scope_flows for e in f["edges"]}
    outs = {e[0] for f in scope_flows for e in f["edges"]}

    rep = [f"# Flow audit · {cfg['title']}", "",
           f"Screens in scope: **{len(in_scope)}** (stage `{stage}`) · flows in scope: **{len(scope_flows)}**"
           f"{' (groups: ' + ', '.join(groups) + ')' if groups else ''} · all flows: {len(flows)}. "
           "Every line is a candidate: check it by hand (see the skill's completeness checklist for what the script can't see).", ""]
    counts = {}

    def section(title, rows, why):
        counts[title] = len(rows)
        rep.append(f"## {title} · {len(rows)}")
        rep.append(f"_{why}_")
        rep.append("")
        rep.extend(rows or ["None."])
        rep.append("")

    unknown = sorted(r for r in nodes_scope if fl.node_kind(r, screens) == "unknown")
    section("UNKNOWN ids", [f"- `{r}` {titles.get(r, '')} — used in: {', '.join(sorted({f['title'] for f in flows for e in f['edges'] if r in (e[0], e[2])}))}" for r in unknown],
            "Not a screen id, SYS:, NEW: or an ALL_CAPS state. Usually a typo, or a screen that still needs drawing (then use NEW:).")
    new = sorted(r for r in nodes_scope if r.startswith("NEW:"))
    section("NEW (not designed yet)", [f"- `{r}` {titles.get(r, '')}" for r in new], "Screens the flows need but the design doc does not have.")
    stuck = sorted(r for r in ins - outs if not re.fullmatch(r"[A-Z][A-Z0-9_]*", r) and not r.startswith("END:") and r not in cfg["returns"])
    section("STUCK (entered, never left)", [f"- `{r}` {titles.get(r) or screens.get(r, {}).get('t', '')}" for r in stuck],
            "The user can get here but no arrow says what happens next. Add the exit (Back, Done, Close, success/failure) or the next step.")
    unused = [k for k in in_scope if k not in in_all and k not in out_all]
    no_in = [k for k in in_scope if k not in in_all and k in out_all]
    no_out = [k for k in in_scope if k in in_all and k not in out_all]
    section("UNUSED screens (in no flow)", [f"- `{k}` {screens[k]['t']}" for k in unused], "Either a flow is missing, or the screen is a variant/obsolete (say so in its note).")
    section("NO-IN (no arrow reaches it)", [f"- `{k}` {screens[k]['t']}" for k in no_in], "How does the user get here? Add the entry point.")
    section("NO-OUT (no arrow leaves it)", [f"- `{k}` {screens[k]['t']}" for k in no_out], "Where does every button go? Tabs/Back count too if they are the only way out.")

    dead = []
    generic = re.compile(r"^\s*(tap|click|pick|choose|select|open)\s+(a|an|any|one|the|each)\b", re.I)
    for k in in_scope:
        outs_k = out_all.get(k, [])
        has_generic = any(generic.match(o[0]) for o in outs_k)
        kinds = {}
        for c in screens[k]["controls"]:
            kinds[c[0]] = kinds.get(c[0], 0) + 1
        rows = []
        for kind, label, in_place in screens[k]["controls"]:
            if in_place and not show_all:
                continue
            if has_generic and not show_all and (kind == "row›" or kinds[kind] >= 3):
                continue  # list rows / repeated buttons covered by a generic "tap a …" arrow
            if not any(label_match(label, o[0]) for o in outs_k):
                rows.append(f"  - [{kind}{' · in place' if in_place else ''}] {label}")
        if rows:
            dead.append(f"- `{k}` {screens[k]['t']}")
            dead.extend(rows)
    section("DEAD controls (no matching arrow)", dead,
            "A button/link/row whose result is not drawn. Generic arrows (\"tap a row\") and value pickers show up here too: skip those.")

    if "--labels" in sys.argv:
        bad = []
        for f in flows:
            for a, lbl, b, _p in f["edges"]:
                if a not in screens or not lbl or a not in in_scope:
                    continue
                parts = [x.strip() for x in re.split(r"\s*/\s*|\s+or\s+|,|·|:", re.sub(r"\(.*?\)", "", lbl)) if len(x.strip()) >= 3]
                txt = screens[a]["text"].lower()
                if parts and not any(x.lower() in txt for x in parts):
                    bad.append(f"- {f['title']}: `{a}` --({lbl})--> `{b}`")
        section("LABEL not visible on the source screen", bad, "Either the arrow starts from the wrong screen, the label is a condition (fine), or the screen lacks the control.")

    text = "\n".join(rep)
    out = fl.p(cfg, cfg["audit_out"])
    out.write_text(text, encoding="utf-8")
    print(text if "--quiet" not in sys.argv else "")
    print("SUMMARY: " + " · ".join(f"{k.split(' ')[0]} {v}" for k, v in counts.items()) + f"  → {out}")


if __name__ == "__main__":
    main()
