# Example: the file that lets you clear the chat (step 3)

A shortened copy of Flapu's `CLAUDE.md`, as it was after the first night of building. Private parts are left out.
Do not copy it into your app: let Claude write yours, then compare.

---

```
# CLAUDE.md

## What this is
Flapu: a daily to-do list that closes. Pick 3 to 5 things in the morning, close the list, and nothing else gets in
until tomorrow. Offline, no account, no streaks, no guilt.

## Read in this order (the "Next step" below wins over all of them)
1. docs/DECISIONS.md: what was decided and why. Later rows win.
2. docs/design/: every screen, drawn. We build version 1 only.
3. docs/BUILD-SPEC.md: how it is built, piece by piece.
If two documents disagree, or one is unclear: stop and ask, don't guess.

## Rules
- A closed list never grows, except by Swap (one in, one out) or a free seat.
- What is left at the end of the day goes back to the waiting list. No guilt.
- Words we never use: "overdue", "missed", "streak". No exclamation marks.

## How we work
- Small pieces. After every piece: tick it below, rewrite "Next step", save it with a commit.
- After every piece that changes the app: install it on the phone and open it yourself first, then tell me what to try.
- Nothing goes public and nothing is bought without my yes.

## Status
- [x] M0 the empty app opens on the phone
- [x] M1 the day logic and saving, with tests
- [ ] M2 the buttons, rows and cards
- [ ] M3 the first start

## Next step: RESUME HERE
Build the components (M2). Start at BUILD-SPEC, chunk M2.
```

---

## Why it works
| Part | What happens without it |
|---|---|
| What this is | Claude builds a normal to-do list, not yours |
| Rules | You explain the same thing again after every clear |
| Status | Claude builds something twice |
| Next step | "resume" does not mean anything |

Keep it to about one page. When it grows, type: `Shorten CLAUDE.md. Move the history to docs/PROGRESS.md.`
