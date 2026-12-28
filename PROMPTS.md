# The prompts

Copy them one at a time. With the skills installed you only need the short ones in the README.
Without the skills, these full ones work in any Claude chat. Steps 1 and 2 work on the free plan.
Watching the video? [PART-1.md](PART-1.md) has steps 1 to 5 in the same order, [PART-2.md](PART-2.md) steps 6 and 7.

## Step 1: ideas, not code
```
Here is my problem (or a transcript). Give me four different app ideas from it: one big, three small.
For each, draw the key screens as phone mockups on one HTML page I can open. No app code yet.
```

## Step 2a: draw everything
```
I pick idea [name]. Draw every screen, including empty, error and first-time screens. Ask me when you are unsure.
```

## Step 2b: pretend users
```
Don't be nice. Start 3 agents: a designer, a spacing checker, and a user who does not care about my app.
Review every screen. Number every problem. Say which ones you are guessing.
```

## Step 2c: every button
```
List every button on every screen and where it goes. Show me dead ends, screens nobody can reach,
and what happens on Cancel, on failure and offline.
```

## Step 3: the plan and the memory file
```
Write a build plan in small pieces, in order. Then write a CLAUDE.md: what the app is, what to read first, the rules,
what is done, and a last section called "Next step: resume here". Update it and commit after every piece.
```

## Step 3b: before you clear the chat
```
Read CLAUDE.md as if you had never seen this project. Does it say what the app is, the rules, what is done and the next step?
Add what is missing, then tell me if it is safe to clear.
```
Then `/clear`, then `resume`.

## Step 4: build small
```
Resume. Build only the next piece. Explain in plain words what you did and what I should see.
```

## Step 5a: test like a person
```
Install it on my connected phone. Tap through the flow yourself with adb, take screenshots, look at them,
and tell me what is wrong before you tell me it is finished.
```

## Step 5b: what if it dies
```
For every step that saves something: what happens if the app is killed right here? Test it on the phone.
```

## Step 6: publish
```
List everything the Play Store needs from me, in order, in plain words. Build the release version, install it,
and open every screen. Do not send anything to the public without my yes.
```

## Step 6b: the signing key
```
Set up signing for the release build. Give me the command to make the key, I type the password in my own terminal, never here.
Turn on shrinking, build it, check that it is signed, and check that no key or password is in git.
```

## Step 6c: an update
```
Release a new version: raise the version code, build it, tell me how to put it on the internal test first.
Do not send it to production before I say yes to this version.
```

## Step 7a: messy list
```
I will dump everything that bothers me. Turn it into a numbered table, one row for each thing I said.
Tick a row only after it works on the phone.
```

## Step 7b: options first
```
Give me four options for this screen as a page I can open, and show each one on the other screens too.
Do not build yet.
```

## Step 7c: say no
```
Why do we need this? What happens if we leave it out?
```

## Any time you get options A, B and C
```
Before I pick: explain each option in one plain sentence, say what a normal user would notice, and tell me what goes wrong
if I pick the one you recommend.
```

## Any time Claude says "that's normal"
```
Prove it. Check the whole setup step by step against the official docs, and show me what you found for each step.
```
