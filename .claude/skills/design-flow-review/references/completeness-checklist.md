# Completeness checklist (what the audit script cannot see)

The audit finds buttons without arrows and nodes without exits. It cannot tell that a flow only draws the happy
path. Walk every flow with these questions. For each "no", the fix is one of: an arrow, a state/variant written into
the screen's note, a new screen, or a question for the owner (see "When to ask" at the end).

Contents: 1 Branches · 2 Failure of the happy path · 3 Repeat failure · 4 Leaving and coming back · 5 Destructive
actions · 6 Duplicates and conflicts · 7 Detours and returns · 8 Time and system events · 9 Notifications ·
10 Entry points and first use · 11 Limits, gates, money · 12 Data in, data out · 13 State machines ·
14 Consistency · 15 When to ask the owner

## 1 · Every choice has every branch
- Yes / No, Allow / Don't allow, Found / Not found, Success / Failure, Online / Offline, Free / Paid, Empty / Has data.
  A screen that asks a question needs an arrow for **each** answer. Classic miss: "Did you hear it?" → only "Yes" drawn.
- A label like `--(No: checks volume, sound)-->` that loops back to the start is hiding a screen. If the arrow
  label describes UI ("checks…", "shows…", "asks…"), that UI needs drawing.
- Conditional arrows (`Add, under the cap` / `Add, at the limit`) come in pairs: draw both sides.

## 2 · The happy path fails
For every system step (SYS:) ask: what if it doesn't happen, happens late, or is refused?
- Permission prompt → denied, denied twice ("don't ask again"), revoked later in system settings.
- Sign-in → cancelled, no account on the device, no internet, wrong account, account has no data.
- Payment → cancelled (usually no dialog), failed, pending (UPI, cash), confirmed later while the app is closed, refunded.
- File import → not the right file, damaged, made by a newer app version, phone already has data.
- Scheduled things (alarms, jobs, reminders) → never fired, fired late, fired while the phone was off or in Do Not Disturb.
- Network calls → timeout, offline; say what still works offline.

## 3 · Repeated failure has an escape hatch
- A retry loop needs an exit after N failures ("Continue anyway", "Get help", "Share these steps with a helper"),
  and the app must remember the unresolved state (banner, badge) so nothing is silently lost.
- No dead end in onboarding: a phone that can't pass a test must still be able to finish setup.

## 4 · Leaving mid-task and coming back
- Back / ✕ / system back with unsaved input → "Stop adding? / Leave without saving?"; with nothing typed → leave at once.
- Process killed or app closed during a multi-step flow → resume at the saved step? (onboarding, wizards, payment).
- Where does "Leave" go? Back to where the task **started** (not always Home).
- Edit mode vs create mode: Save goes back to the detail screen, not to the list or Home.

## 5 · Destructive and irreversible actions
- Confirm with what will be lost, in numbers ("5 medicines, history since 1 October").
- Offer the gentler alternative (Pause instead of Delete, Keep both instead of Replace).
- Irreversible → second step or a short delay; or keep a safety copy automatically.
- After the action: where does the user land? (after "Delete everything" → first launch).
- Undo window, and what happens when it ends.

## 6 · Duplicates and conflicts
- Adding something that already exists (same name/same item) → warn, open the existing one, or allow on purpose.
- Two devices / two copies of the data → merge rules, "which one wins", ask when both sides changed.
- Restore onto a non-empty device → merge / replace / cancel, with a confirm before replacing.

## 7 · Detours return to the blocked step
- Gate → paywall → purchase → **back to the action that was blocked** (one arrow per entry point).
- Permission explainer → system settings → back: the row re-checks and updates.
- Help / external links / share sheets → back to the same place (mark these `SYS:` and list them in `returns`).

## 8 · Time passes and the system changes things
- Deadlines (T+30, expiry, end of trial/plan, end of a pause): what changes on screen, what notification, what state.
- Reboot, app update, time-zone change, clock change, low battery saver, OEM background killing.
- Data restored by the OS (Android Auto Backup, iCloud) before first launch: the app has data but no permissions.
- A timed pause ends while a limit is full → never block existing data.

## 9 · Notifications have a full lifecycle
- When posted, which actions, what tapping the body opens, what each action does without opening the app.
- What happens when it becomes stale (the event passed, the dose was missed, the sale ended): replaced, removed,
  or kept? Ongoing notifications must end somehow.
- Removed when the user answers elsewhere (in the app, on another screen).

## 10 · Entry points and first use
- Every screen is reachable (no orphans) and has a way out (no traps).
- First launch vs returning vs restored vs upgraded user: each lands somewhere designed.
- Empty states have one clear next action; loading and error-with-retry states exist for anything slow or online.
- Tabs: the tab bar itself is a way out; still draw where each tab lands with no data.

## 11 · Limits, gates and money
- At the limit, over the limit after a downgrade/lapse, over the limit after a restore or merge: what still works?
- Never gate existing data or safety features (a reminder must ring even if the plan lapsed).
- Restore purchase: found / not found / different account; refunds; plan ends; switching plans.

## 12 · Data in, data out
- Every input: blank, too long, invalid, duplicate (see 6), voice/paste.
- Exports and shares: privacy warning when the content is sensitive; what if the share is cancelled.

## 13 · State machines
- Every state has a way out unless it is truly final (mark finals with END: or as ALL_CAPS states with no exits on purpose).
- Every UI action maps to a transition; every transition is reachable from the UI or a system event.
- Undo and corrections are transitions too. Conflicting writes need a priority rule.

## 14 · Consistency
- Arrow labels use the button's exact words (the audit's `--labels` check helps).
- The same action has the same name on every screen; one primary button per screen.
- New screens follow the doc's own rules (type sizes, touch targets, colours, tone, pronouns, accessibility).
- Notes don't contradict the decision log or other notes (dates, limits, timings).

## 15 · When to ask the owner (and how)
Ask only when the answer changes the product: a rule (after how many failures?), a scope cut (drop/move a flow),
a policy (block or warn?), money (what is gated?), or a conflict with a locked decision. Mechanical gaps (a missing
confirm, a missing Back arrow, an error sheet whose wording follows existing copy) you just fix.
- Batch questions: at most 4 at a time, each with 2–4 options, the recommended one first with "(Recommended)",
  and one line on the trade-off of each option.
- Record each answer as a decision (the project's decision log if it has one), then apply it everywhere it touches:
  screens, notes, copy tables, flows, state machines.
