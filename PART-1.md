# Part 1: follow along

This is everything you type in the video, in order. Do one step, check "done when", then go on.
It takes days, not minutes. Stop anywhere: next time open Claude Code in the same folder and type `resume`.

## Before you start
- Claude Code (it needs a paid Claude plan). Not ready to pay? Steps 1 and 2 work on the free Claude: use [PROMPTS.md](PROMPTS.md).
- This folder, unzipped and renamed to your app's name. Open Claude Code **in this folder**, or the commands below are not found.

## Step 1: say what annoys you
Type (with your own problem):
```
/app-playbook I always forget which plants I watered
```
You get four ideas, drawn as phone screens. Pick the **smallest** one.

**Done when** you can say your app in one sentence. The one from the video: "An app where I tap a plant when I water it, so I can see when I last did."

## Step 2: attack the drawings
Type these one at a time:
```
Draw every screen
```
```
Don't be nice. Review every screen as three people: a designer, someone who only looks at spacing and colour,
and someone who does not care about productivity. Number every problem.
```
```
/design-flow-review
```
Let Claude fix what it finds. There is no code yet, so every fix is cheap. (`/design-flow-review` uses Python 3.8 or newer for its button check. It is free.)

**Done when** every button leads to a screen, also Cancel. Real complaints about my app: [examples/1-review.md](examples/1-review.md).

## Step 3: write it down, then wipe it away
```
Write the plan and CLAUDE.md
```
**Before you clear, open `CLAUDE.md` and check these four things:**
- [ ] What the app is
- [ ] The rules
- [ ] What is done
- [ ] The next step

Something missing? Type: `CLAUDE.md is missing [the rules]. Add it, short and in plain words.`

All four there? Then:
```
/clear
```
```
resume
```
**Done when** Claude says where you are and what comes next, without you explaining anything.
See mine: [examples/2-CLAUDE.md](examples/2-CLAUDE.md) and [examples/3-PLAN.md](examples/3-PLAN.md).

## Step 4: build, one small piece at a time
You need [Android Studio](https://developer.android.com/studio) (free). Then:
```
resume
```
Claude builds one piece, saves it and tells you what you should see. When the chat gets long: `/clear`, then `resume`.

**Done when** your main screens open.

## Step 5: don't believe it, test it on your phone
Once, on the phone:
1. Settings > About phone > tap **Build number** seven times.
2. Settings > Developer options > switch on **USB debugging**. (On some phones it is under Settings > System.)
3. Plug in the cable and tap **Allow**.

Then, after every piece:
```
/test-on-phone
```
Claude taps through the app and looks at the screenshots. Then **you** look too. "No crash" does not mean it looks right.

**Now try to kill it:**
```
For every step that saves something: what happens if the app is killed right here? Test it on the phone.
```
**Done when** you tried to break it and could not. What that question found in my app: [examples/4-kill-test.md](examples/4-kill-test.md).

## One more habit: read the options you did not pick
When Claude gives you A, B and C with a recommendation, type this before you answer:
```
Before I pick: explain each option in one plain sentence, say what a normal user would notice, and tell me what goes wrong if I pick the one you recommend.
```
I picked A. The right answer was C. That story is in Part 2.

## Stuck?
Comment under the video:
```
Step 3: I see ... , I wanted ...
```
