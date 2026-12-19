---
name: play-store-ready
description: Takes a finished Android app to the Google Play Store in plain steps - account, the 12-tester rule, release build, store page, forms, upload and first checks. Use when someone says "publish my app", "put it on the Play Store", "release it", or asks what Google needs.
---

# Play Store ready

Google changes its rules. Open the linked page and check each rule before you rely on it. Read forms and answers out in
plain words. The person signs in, pays and accepts terms themselves, and their name is on every answer.

## 1. Start early: the account
- A Play Console account has a one-time fee and an identity check, which can take days.
- **Personal accounts created after 13 November 2023:** at least 12 testers, opted in for 14 days in a row, before the app
  can go public. https://support.google.com/googleplay/android-developer/answer/14151465
  Ask about this during step 2 of the playbook, not at the end.

## 2. The release build
1. Create an upload key. Keep the file and its passwords out of git, and back them up in two places.
2. Build the bundle: `./gradlew bundleRelease`.
3. **Install the release version on a phone and open every screen.** It is shrunk, so it can crash where the test version did
   not. If only the release version crashes, look at the R8 and resource-shrinking keep rules.

## 3. The store page
Title (30 characters), short description (80), full description (4,000), icon 512 x 512, feature graphic 1024 x 500, and
real phone screenshots. Only promise what the app does today.

## 4. The forms
Go through them one at a time: privacy policy (a public web page), ads, app access, content rating, target audience, data
safety, and any permission that needs a reason or a video. Work out the data-safety answers from the app's real code and
libraries, and show the person where each answer comes from. Do not guess.

## 5. Test, then go public
1. Upload to internal testing first. Install it from the Play Store and use it.
2. If the 12-tester rule applies: closed test, 12 people, 14 days. Ask them to really use it.
3. If the app sells something, buy it as a licence tester. Cancel it too, and read what the screen says afterwards.
4. **Before production, ask: "Do you want to release version X to everyone?"** Wait for a clear yes, every time.

## 6. After it is live
Check crashes and reviews in the Play Console during the first days. Then go to step 7 of the playbook: use it yourself.
