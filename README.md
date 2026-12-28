# App playbook

Build your own Android app with Claude Code, from an idea to the Play Store, in seven steps. You don't need to read code.
You need a problem you care about.

These are the steps behind [Flapu](https://play.google.com/store/apps/details?id=com.jdevsappstudio.flapu), a to-do list that closes.

![The seven steps, what to type, and when each step is done](playbook.png)

## Start in 5 minutes
1. Install [Claude Code](https://claude.com/claude-code). It needs a paid Claude plan.
   Not ready to pay? Do steps 1 and 2 on the free [Claude](https://claude.ai) with the prompts in [PROMPTS.md](PROMPTS.md).
2. On this page: **Code > Download ZIP**, and unzip it. (If you know git: clone it.)
3. Rename the folder to your app's name. Your app will be built inside it.
4. Open Claude Code in that folder and type:
   ```
   /app-playbook I always forget which plants I watered
   ```
   Use your own problem, of course.

Come back any time and type `resume`.

**Watching the videos?** [PART-1.md](PART-1.md) (steps 1 to 5) and [PART-2.md](PART-2.md) (steps 6 and 7) have everything you type,
in order, with a check for each step.

Real examples from Flapu: [the review](examples/1-review.md), [CLAUDE.md](examples/2-CLAUDE.md),
[the plan](examples/3-PLAN.md), [the kill test](examples/4-kill-test.md).

## The seven steps
| Step | What to type | Skill it uses |
|---|---|---|
| 1. Ideas, not an app | `/app-playbook` and your problem | app-playbook |
| 2. Draw every screen | `Draw every screen`, then `/design-flow-review` | app-playbook, design-flow-review |
| 3. Write the plan | `Write the plan and CLAUDE.md` | app-playbook |
| 4. Build small | `resume` | app-playbook |
| 5. Test on a real phone | `/test-on-phone` | test-on-phone |
| 6. Publish it | `/play-store-ready` | play-store-ready |
| 7. Use it yourself | `Here is everything that bothers me:` and a messy list | app-playbook |

One-page version to print: [app-playbook.pdf](app-playbook.pdf). Full prompts: [PROMPTS.md](PROMPTS.md).

## What you need
- A computer, and an Android phone with a cable (step 5)
- [Android Studio](https://developer.android.com/studio) (free, step 4) and Python 3.8+ (free, only for the button checker in step 2)
- A Play Console account (one-time fee, step 6). New personal account?
  [Google wants 12 testers for 14 days](https://support.google.com/googleplay/android-developer/answer/14151465), so look for them early.

## Stuck?
Comment under the video (or open an issue here): the step number, what you see, and what you wanted. The most common one becomes the next video.

## Going deeper
[Android skills from Google](https://github.com/android/skills) and [from PL Coding](https://github.com/PL-Coding-GmbH/Skills).

Skills are instructions that Claude follows, so read them before you use any, including these.

## License
[MIT](LICENSE). Use it, change it, share it. Your app is yours.
