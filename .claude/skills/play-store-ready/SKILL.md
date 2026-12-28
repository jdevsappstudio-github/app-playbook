---
name: play-store-ready
description: Takes a finished Android app to the Google Play Store step by step - Play account, signing key, small release build, store page, forms, internal test, the 12-tester rule, production and updates, by hand or through the Play API. Use when someone says "publish my app", "put it on the Play Store", "release it", "upload a new version", "create a keystore", "add testers", or asks what Google needs.
---

# Play Store ready

You do the work. The person signs in, pays, types passwords, accepts terms, and says yes. Google changes its rules: open
the linked page and check a rule before you rely on it. Read forms out in plain words.

## Start here, every time
1. Read `docs/RELEASE.md`. If it is missing, create it from the list at the end of this file.
2. Look at what is already done, do not only ask: is there a signing setup in `app/build.gradle.kts`? a `keystore.properties`?
   which `versionCode`? is the Play API key set up?
3. Say in two lines where they are, then do the next open row. Tick a row only after you have checked it. After every row,
   update the file, so the word `resume` works here too.

Do one row at a time. If a row needs the person, say exactly where to click and what they should see, then wait.

## 1. The account (start early, it takes the longest)
- Ask: "Do you have a Play Console account? Personal or company? When was it made?"
- No account: https://play.google.com/console/signup. One-time fee and an identity check that can take days.
- **Personal account made after 13 November 2023:** 12 testers, opted in for 14 days in a row, before the app can go public.
  https://support.google.com/googleplay/android-developer/answer/14151465
  Tell them today, so they can ask friends now. Suggest 15 or more people, because some drop out.

## 2. The signing key and a small release build
Follow [references/signing.md](references/signing.md): the key, the Gradle setup, shrinking (minify), and how to check it.
- **The person types the passwords, never in this chat.** The key and `keystore.properties` stay out of git, with a backup
  in two places.
- **Install the release version and open every screen**, also the boring ones such as Licences. It is shrunk, so it can
  crash where the normal version did not. Use the `test-on-phone` skill.

## 3. The app in Play Console (the person clicks, you prepare)
1. Create app: name, language, app or game, free or paid. **The package name can never change after the first upload.** Show
   it to them (`applicationId`) and ask if it is right.
2. Store page: title (30 characters), short description (80), full description (4,000), icon 512 x 512, feature graphic
   1024 x 500, real phone screenshots. Only promise what the app does today. Write the texts into `docs/store/`.
3. Forms, one at a time: privacy policy (a public web page), ads, app access, content rating, target audience, data safety,
   and any permission that needs a reason or a video. Work the data-safety answers out from the app's real code and
   libraries, and show where each answer comes from. Do not guess. The answers are given in the person's name.

## 4. Internal test: from the Play Store to your own phone
1. Raise `versionCode` (every upload needs a new, higher number) and build: `./gradlew bundleRelease`.
2. **First upload: by hand.** Play Console > the app > Internal testing > Create new release > upload
   `app/build/outputs/bundle/release/app-release.aab`. Accept Play App Signing. The API cannot create an app.
3. Testers: Internal testing > Testers > create an email list, tick it, save. Copy the join link.
4. Each tester opens the link **with the same Google account that is on the list**, taps join, and installs from the Play Store.
   It can take a while before the store shows it.
5. Install it from the Play Store yourself and use it. This is the version everybody gets.
6. The app sells something? Add yourself under Settings > License testing, buy it, **cancel it too**, and read every word on
   the screen afterwards. Does everything it promises really happen?

Later uploads can go through the API, without clicking: [references/play-api.md](references/play-api.md). Worth it from the
second version on. Offer it, do not force it.

## 5. Closed test (only if the 12-tester rule applies)
1. Closed testing > create a release (you can reuse the internal one) > add the testers > send for review.
2. Send friends the join link: "Can you test my app for 14 days? Join with this link and keep it installed."
3. At least 12 people must stay joined for 14 days in a row. Someone who leaves and comes back starts again.
4. Ask them what annoyed them and write it down. Google asks what you learned when you apply.
5. After 14 days: Dashboard > Apply for production access. Google reviews it, usually within a week.

## 6. Production
1. Check: the store version was tested on a phone, all forms are done, countries are chosen, the notes are written.
2. **Ask: "Do you want to release version X to everyone in N countries?" Wait for a clear yes. Every time, for every version.**
3. Choose with them: everyone at once, or an update to 20 % first and more when no crashes show up. The first release of a new
   app always goes to everyone.
4. Google reviews it. That can take up to seven days, sometimes longer.

## 7. After it is live, and every update
- First days: crashes and reviews in Play Console. Then step 7 of the playbook: use it yourself.
- An update: fix > `/test-on-phone` > new `versionCode` > release build > internal > install from the store > their yes >
  production. A bug in an update that is only at 20 %: halt it.

## docs/RELEASE.md
```
# Release
Package name:            Version live:            Account: personal / company, made on:

- [ ] Play Console account, identity check done
- [ ] 12-tester rule: applies / does not apply. Friends asked: 0 of 12
- [ ] Upload key made, passwords typed by me, backup in two places
- [ ] keystore.properties and key are NOT in git (checked)
- [ ] Release build is signed and shrunk
- [ ] Release version on the phone: every screen opened
- [ ] App created in Play Console, package name confirmed
- [ ] Store page: texts, icon, feature graphic, screenshots
- [ ] Forms: privacy policy, ads, access, content rating, audience, data safety, permissions
- [ ] Internal test uploaded, testers added
- [ ] Installed from the Play Store and used
- [ ] Bought and cancelled (if it sells something)
- [ ] Closed test: 12 people, 14 days, from ... to ... (if the rule applies)
- [ ] Production access granted (if the rule applies)
- [ ] My yes for version ... to everyone
- [ ] Live, installed by a stranger
- [ ] Play API set up (optional)

## Next step: resume here
```
