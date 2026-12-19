# Flow file format (arrow format)

Plain text or markdown. Arrow lines may sit inside ``` fences or not. One arrow per line:

```
from_id "Optional title" --(what the user does or what happens)--> to_id "Optional title"
```

- **Ids** are the screen ids from `screens.txt` (the doc's own anchors, or `<section>-<n>` when the doc has none).
  Other node kinds by prefix:
  - `SYS:name` — outside the app or not a screen: Android/iOS dialogs, Play billing, the browser, a background job,
    an alarm firing, "time passes". Amber box.
  - `NEW:name` — a screen the flow needs but the design doc does not have yet. Dashed box. The audit lists them.
  - `END:name` — the flow stops here on purpose (app closed, user leaves). Never reported as stuck.
  - `ALL_CAPS` — a state in a state machine (`PENDING`, `TAKEN`). States named like MISSED/FAILED/ERROR draw red.
  - Anything else that is not a known screen id is reported as **UNKNOWN** (usually a typo).
- **Titles** in quotes are optional; the first title given for an id in a flow is used in that flow. Screens fall back
  to their title from the doc.
- **Label**: the exact button text when it is a tap (`--(Save medicine)-->`), else a short condition or event
  (`--(no internet)-->`, `--(T+30, no answer)-->`). Put extra conditions after a comma or colon:
  `--(Add, at 5 of 5 on Free)-->`. Generic list taps start with "tap a …" (`--(tap a medicine)-->`); the audit then
  treats that screen's list rows as covered.
- `-->` without a label is allowed (automatic step). `-.->` or the word `(proposal)` anywhere on the line draws the
  arrow dashed: an idea, not yet decided.
- Lines starting with `//` are notes and are ignored. Prose lines outside fences are ignored.

## Blocks

```
FLOW Overview · The whole app on one page
FLOW v1.0 · First launch & onboarding
STATES · One order
```

- `FLOW <group> · <title>` starts a flow. The group (text before the first `·` or `:`, up to 16 characters) becomes
  the sidebar group and filter chip ("Overview", "v1.0", "Checkout", "Admin"). Without a group the flow lands in "Flows".
- A group named **Overview** is shown first and opens by default: make one flow that shows the whole app at a glance
  (entry → main screens → tabs), 30–50 arrows at most.
- `STATES <title>` (or `STATE MACHINE <title>`) starts a state machine; it goes into the "States" group.
- Inside a fence, a plain line that is not an arrow (e.g. `(a) One order`) also starts a new block, named by that line;
  under a markdown heading containing "state" those blocks are state machines.
- Markdown headings outside fences name the following arrows if no FLOW line is given.

## Example

```
FLOW Overview · From install to the first order
SYS:install "Install from the store" --(open app)--> splash "Splash"
splash --(first launch)--> onb-1 "Welcome"
splash --(signed in)--> home "Home"
onb-1 --(Get started)--> signin "Sign in"
signin --(Continue with Google)--> SYS:google "Google sign-in"
SYS:google --(signed in)--> home
SYS:google --(cancelled)--> signin
SYS:google --(no internet)--> NEW:offline "Couldn't connect"
home --(tap a product)--> product "Product"
product --(Add to cart)--> cart "Cart"
cart --(Pay)--> SYS:pay "Payment sheet"
SYS:pay --(paid)--> done "Order placed"
SYS:pay --(failed)--> pay-failed "Payment failed"
pay-failed --(Try again)--> SYS:pay
done --(Back to shop)--> home

STATES · One order
NEW_ORDER --(Pay)--> PAID
NEW_ORDER --(payment failed)--> FAILED
PAID --(shipped)--> SHIPPED
SHIPPED --(delivered)--> END:delivered "Delivered"
```

## Where flows can live
- A dedicated `flows.md` next to the config (default), or
- inside a bigger review document: list it in `flows` and set `flows_region` to two line regexes that bracket the
  flow section (e.g. `["^##\\s*5\\b", "^##\\s*6\\b"]`). The same file can also be a `pages` tab.
