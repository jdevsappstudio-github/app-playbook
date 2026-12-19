# flowmap.json · config reference

One JSON file per design doc. Every path is relative to the config file. Start from `detect.py`'s draft, then check
it against 3–4 real screens of the doc (open the HTML, look at one screen's markup).

| Key | Default | What it does |
|---|---|---|
| `title` | "Design flows" | Name in the viewer's top bar (also namespaces its saved settings). |
| `doc` | required | The design HTML doc. |
| `out` | `flow-viewer.html` | Viewer output. Put it next to the doc if people open both. |
| `flows` | `["flows.md"]` | Flow files in the arrow format (references/flow-format.md). Missing files are skipped. |
| `flows_region` | null | `[start_regex, end_regex]` on lines: read flows only between them (for flows inside a longer review doc). Use raw regex in JSON: `"^##\\s*5\\b"`. |
| `pages` | `[]` | Extra tabs rendered from markdown: `[{"title": "Review", "file": "review.md"}]`. `audit.md` becomes an "Audit" tab by itself. |
| `screen` | required | Selector for one element per screen that holds the mockup **and** its label (e.g. `.phone-wrap`). If the doc has no wrapper, use the mockup itself. Nested matches keep the outermost. |
| `mockup` | the screen itself | Selector inside `screen` for the part drawn as the picture (e.g. `.phone`). |
| `title_sel` | none | Selector inside `screen` for the title text. Fallback: first h1–h4/.title inside the mockup, else the id. |
| `title_exclude` | `[".badge","i","em","small"]` | Parts of the title element dropped from the title (badges, notes). |
| `note` | none | Selector inside `screen` for the annotation (kept as HTML; `href="#id"` links point into the doc). |
| `tags` | none | Selector inside `screen` for badges shown as pills ("New v0.3", "Pro"). |
| `id_attr` | `id` | Attribute read on `screen`, then `mockup`, for the screen id. Missing → `<section>-<n>` (stable only while the doc's order doesn't change; add ids to the doc when you edit it). |
| `section` | `h2` | Elements that start a section (document order). A wrapper like `.sec` works too. |
| `section_name` | none | Element inside `section` that holds its name (e.g. `h2` inside `.sec`). Section id = its id, else a code like "F0"/"P1" from the name, else a slug. |
| `stages` | `[]` | `[{"match": "^V2", "stage": "v2"}]`: regex on section name or id → stage. First match wins. |
| `main_stage` | `main` | Stage of every other screen. Non-main stages get their own colour and a filter chip. |
| `controls` | `button, a, [role=button], .btn, .button, .cta, .fab, .link-btn, .mini-btn, .icon-btn` | Tappable elements inside mockups (their text is the label). An element that contains other matches is a container (a button row) and is skipped. |
| `rows` | `[]` | `[{"sel": ".row", "if": ".chev", "text": ".row-t"}]`: list rows that open something (only those containing `if`), label from `text`. |
| `back` | none | Back-arrow selector → control "Back" (treated as in-place: hidden in audits unless `--all`). |
| `in_place` | `[]` | Controls that change a value where they are (toggles, segments, chips, steppers, radios). Listed, not audited. |
| `audit_stage` | `main_stage` | Default screen stage for `audit.py` (`all` = every stage). |
| `audit_groups` | all | Flow groups whose arrows count for STUCK / NEW / UNKNOWN (DEAD always uses all flows). |
| `ignore_note` | `["superseded"]` | Screens whose note contains one of these words are skipped by the audit. |
| `returns` | `SYS:share, SYS:tts, SYS:dialer, SYS:camera, SYS:browser` | System nodes that hand control back to their caller; never reported as stuck. |
| `wrap_ancestors` | true | Re-creates the mockup's ancestor elements (with `display:contents`) inside its sandbox, so CSS like `.phone-row .phone` still matches. |
| `screens_json`, `screens_txt`, `audit_out` | `screens.json`, `screens.txt`, `audit.md` | Output files. |

## How mockups are rendered
Each mockup is drawn inside its own shadow root with all of the doc's `<style>` CSS (and local stylesheets, inlined).
`:root`, `html` and `body` selectors are rewritten to `:host`; `@font-face`/`@import` go to the page head; `<use href="#icon">`
is replaced by the `<symbol>` it points to; relative `src`/`url()` paths are re-pointed from the viewer's folder.
So the doc's CSS can't leak into the viewer, and the viewer's CSS can't change the mockups.

If a mockup looks wrong in the viewer but right in the doc:
- it depends on CSS on an ancestor outside `mockup` → choose a wider `mockup`, or keep `wrap_ancestors` on;
- it depends on JavaScript (charts drawn by script, web components) → static only; screenshot the doc instead;
- fonts missing → the doc loads them from a relative path that moved; check the `<link>`/`@font-face` URLs;
- `position: fixed` inside a mockup → it pins to the canvas; acceptable for overlays.

## Example A · ids, sprite, notes, flows inside a review doc (a medicine reminder, Android app)

```json
{
  "title": "Medicine Reminder",
  "doc": "../docs/medicine-tracker-design-system.html",
  "out": "../docs/app-flow-viewer.html",
  "flows": ["../docs/review-v0.6.1-stages.md"],
  "flows_region": ["^##\\s*5\\b", "^##\\s*6\\b"],
  "pages": [{"title": "Review", "file": "../docs/review-v0.6.1-stages.md"}],
  "screen": ".phone-wrap", "mockup": ".phone", "title_sel": ".phone-lbl",
  "note": ".phone-lbl > i", "tags": ".phone-lbl .badge",
  "section": ".sec", "section_name": "h2",
  "controls": ["button", "a", ".btn", ".link-btn", ".mini-btn", ".icon-btn", ".fab"],
  "rows": [{"sel": ".row", "if": ".chev", "text": ".row-t"}],
  "back": ".back",
  "in_place": [".chip", ".seg", ".sbtn", ".tog", ".radio", ".stepper"],
  "stages": [{"match": "^V2", "stage": "v2"}], "main_stage": "v1",
  "audit_groups": ["Overview", "v1.0", "States"]
}
```

## Example B · no ids, inline-styled buttons, label is plain text (a budget app)

```json
{
  "title": "Budget App",
  "doc": "../docs/budget-app-design.html",
  "screen": ".phone-wrap", "mockup": ".phone", "title_sel": ".phone-lbl", "tags": ".phone-lbl .badge",
  "section": ".sec", "section_name": "h2",
  "controls": ["button", "a", ".cta"], "back": ".scr-back", "in_place": [".chip", ".toggle-on"]
}
```
Here most buttons are unclassed `<div>`s, so the audit sees few controls: read `screens.txt` (the UI line lists every
visible text) and treat the DEAD list as incomplete. Screens get ids like `f0-2` from the section code.
