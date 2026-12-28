# Upload without clicking: the Play API (optional)

With a *service account* (a robot user with its own key file) Claude can upload versions, move them between tracks and read
reviews and crash rates. Official page: https://developers.google.com/android-publisher/getting_started

**What it cannot do:** create the app, the first upload, the forms (data safety, content rating ...), and testers by email
list. Do those in Play Console.

## Set it up once (the person clicks, about 10 minutes)
1. https://console.cloud.google.com > create a project, for example "play-publisher".
2. APIs & Services > Library > enable **Google Play Android Developer API** and **Google Play Developer Reporting API**.
3. IAM & Admin > Service Accounts > create one. It needs no roles here. Open it > Keys > Add key > JSON. A file downloads.
4. Move that file to a folder `.secrets` in the home folder and name it `play-publisher.json`. **It is a password.** Never put
   it in the project, in git, in the chat or in a cloud folder.
5. Play Console > Users and permissions > Invite new users > the service account's email (ends in `gserviceaccount.com`).
   Give it only: view app information, view app quality information, release to testing tracks, manage testing tracks, release to production. No admin,
   no money.
6. Test it (this only reads):
```
node .claude/skills/play-store-ready/scripts/play.mjs status com.example.myapp
```
`403 The caller does not have permission`: step 5 is missing, or not active yet (minutes, sometimes hours).
Needs [Node.js](https://nodejs.org) 18 or newer.

## Use it
`P=.claude/skills/play-store-ready/scripts/play.mjs`. **Without `--commit` nothing changes:** Google checks the upload and it is
thrown away. Always do that first and show the person the "will be" lines.
```
node $P upload  com.example.myapp --aab app/build/outputs/bundle/release/app-release.aab --track internal --notes "What is new"
node $P upload  ... --commit                                            for real, to the internal testers
node $P promote com.example.myapp --from internal --to alpha --commit   to the closed test
node $P promote com.example.myapp --from internal --to production --rollout 0.2       to 20 % (dry run)
node $P promote ... --commit --yes-production                           for real
node $P rollout com.example.myapp --track production --complete --commit --yes-production      20 % -> everyone
node $P halt    com.example.myapp --track production --commit --yes-production                 stop a bad update
node $P vitals  com.example.myapp          crash rate        node $P reviews com.example.myapp
```
**`--yes-production` may only be added after the person said yes to this exact version, in this chat.** The yes for the last
version does not count.

## When it says no
| Message | Meaning |
|---|---|
| Package not found | The app does not exist in Play Console yet, or never had a first upload |
| Only releases with status draft may be created on draft app | The app was never published. Add `--status draft`, or do the first production release in Play Console |
| Version code has already been used | Raise `versionCode` and build again |
| Changes cannot be sent for review automatically | Add `--not-for-review`, then press "Send for review" in Play Console > Publishing overview |
| APK/bundle signed with the wrong key | Another key was used. Find the first one, do not make a new one |
