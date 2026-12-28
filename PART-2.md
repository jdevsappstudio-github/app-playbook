# Part 2: follow along

Your app works on your phone. Now you put it on the Play Store. This is everything you type in the video, in order.
Stop anywhere: next time open Claude Code in the same folder and type `resume`.

Not that far yet? Start with [PART-1.md](PART-1.md).

## Before anything else: 12 friends
If your personal Play Console account was made after 13 November 2023, Google wants
[12 testers for 14 days in a row](https://support.google.com/googleplay/android-developer/answer/14151465) before your app can go public.
So send this today, to 15 people, because some will forget:
```
Can you test my app for 14 days? Join with this link and keep it installed.
```
(The link comes in step 6. First ask who wants to help, and collect the email addresses they use on their phone.)

## Step 6: publish it
```
/play-store-ready
```
Claude makes a checklist in `docs/RELEASE.md` and goes through it with you, one row at a time.

| | Claude does | You do |
|---|---|---|
| Account | tells you what you need | sign up, pay once, identity check |
| Signing key | gives you the command, sets up the build | type the password yourself, keep two copies of the key |
| Release build | makes it small, signs it, checks it | open every screen on your phone |
| Store page | writes the texts, prepares the pictures | read them: is all of it true today? |
| Forms | works the answers out from your code | check them, they are in your name |
| Internal test | tells you where to click | upload, add your testers, install it from the Play Store |
| 12 testers | writes the messages, counts the days | ask them what annoyed them |
| Everyone | prepares the release | **say yes** |

**Never type a password or key into the chat.** Claude does not need them.

**Four things that went wrong for me. Check them in your app:**
- [ ] **Buy your own app, and cancel it.** Read every word afterwards. Mine promised a reminder that nobody had built.
- [ ] **Test the exact version from the Play Store,** every page. My Licences page was dead only there.
- [ ] **"That's normal, give it time."** Ask again:
  ```
  Prove it. Check the whole setup step by step against the official docs, and show me what you found for each step.
  ```
- [ ] **Look at your app at night.** At 9:37 PM on a Wednesday, mine said Thursday.
  ```
  What does my app show just before midnight, just after midnight, and in another time zone? Test it.
  ```

**Done when** a stranger can install it.

## Step 7: use it like a stranger
Use your app for two days, for real things. Then type everything that bothers you, as messy as you like:
```
Here is everything that bothers me: ...
```
Claude turns it into a numbered list and ticks a row only when it works on the phone. My first list had 28 rows. A day later it had 63.

**Then say no.** Before you add anything new, ask:
```
Why do we need this? What happens if we leave it out?
```
**Done when** the list is closed.

## An update, later
```
Release a new version
```
Same checklist, much shorter. Want Claude to upload it for you, without clicking? Type `Set up the Play API`. It takes about 10 minutes, once.

## The whole loop
| | Step | Type |
|---|---|---|
| 1 | Ideas | `/app-playbook` and what annoys you |
| 2 | Drawings | `Draw every screen`, then `/design-flow-review` |
| 3 | The file | `Write the plan and CLAUDE.md`, then `/clear` |
| 4 | Build | `resume` |
| 5 | Phone test | `/test-on-phone` |
| 6 | Play Store | `/play-store-ready` |
| 7 | Use it | `Here is everything that bothers me:` |

## Stuck?
Comment under the video:
```
Step 6: I see ... , I wanted ...
```
