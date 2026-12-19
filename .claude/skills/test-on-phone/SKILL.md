---
name: test-on-phone
description: Installs an Android app on a phone connected by USB, opens it, taps through it, takes screenshots and looks at them, and checks for crashes. Use after every change to an Android app, or when someone says "run it on my phone", "test it", "does it work", or "adb not found".
---

# Test on a real phone

Building without errors is not proof that the app works. Open it, use it, look at it.

## 1. Connect (the person does this once)
1. Phone: Settings > About phone > tap "Build number" seven times. Then Settings > Developer options > turn on USB debugging.
2. Plug in the cable and tap "Allow" on the phone.

`adb` comes with Android Studio. If it is not found, use the full path:
- Windows: `%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe`
- Mac: `~/Library/Android/sdk/platform-tools/adb`
- Linux: `~/Android/Sdk/platform-tools/adb`

Run `adb devices`. Nothing listed or "unauthorized": stop and help with the steps above. More than one device: ask which
one, then add `-s <id>` to every command.

## 2. Install and open
`<package>` is the `applicationId` in `app/build.gradle.kts`, plus the debug suffix if there is one.
```
./gradlew installDebug                  (Windows: .\gradlew.bat installDebug)
adb shell monkey -p <package> -c android.intent.category.LAUNCHER 1
adb shell pidof <package>               (no number = it is not running)
adb logcat -d -b crash -t 100           (look for the package name)
```

## 3. Use it and look at it
```
adb shell screencap -p /sdcard/s.png
adb pull /sdcard/s.png
adb shell uiautomator dump /sdcard/ui.xml    (adb pull it to find buttons and their positions)
adb shell input tap <x> <y>
adb shell input text "hello%sworld"          (%s is a space)
adb shell input keyevent KEYCODE_BACK
```
- Do not send a screenshot with `>` from PowerShell. It breaks the picture. Use screencap and pull, as above.
- **Open and read every screenshot.** Look for cut-off text, hidden buttons, wrong colours and overlaps.
- The person may be using the phone. Check what is in front first, and never open their messages or photos. Delete the
  screenshots from the phone at the end (`adb shell rm /sdcard/s.png /sdcard/ui.xml`).

## 4. Try to break it
- Close the app right after something is saved: `adb shell am force-stop <package>`, open it again. Is it still there?
- Press Back on every screen. Turn on flight mode. Turn the phone sideways. Set the text size to the largest.
- Phone in dark mode: can you still read everything? Put every setting back afterwards.

Never clear the app's data or uninstall it without asking. That deletes what the person saved.

## 5. Report
Say what you tested, what you saw, and what you could not test. If something failed, show the picture.
