# Example: what if the app dies right here? (step 5)

**The question**
```
For every step that saves something: what happens if the app is killed right here? Test it on the phone.
```

**What it found in Flapu.** You close your first list, and the app shows you a welcome letter. At that moment the app already
thought "setup is finished". So if it was killed while the letter was on the screen, the next start went straight to the main
screen, and the letter was gone forever. Every test was passing.

**The fix.** The app remembers that the letter was not opened yet, and starts on it again.

**The proof, on a real phone.** Close the list, see the letter, kill the app, open it again: the letter is back.

## Try it by hand
1. Do something that saves (add a plant, tick a thing).
2. At once, swipe the app away in the recent apps view.
3. Open it again. Is everything still there? Are you on a screen that makes sense?

Do this for the first start, for adding something, for changing something and for deleting something.
