# The signing key and the release build

An Android app must be signed. **You** sign the upload with your *upload key*. Google signs what people install with the
*app signing key*, which it keeps for you (Play App Signing). If you lose the upload key, Google can reset it, but that takes
time. Official page: https://developer.android.com/studio/publish/app-signing

## 1. Protect it first
Check that `.gitignore` has these lines, and add what is missing **before** the key exists:
```
*.jks
*.keystore
keystore.properties
play-publisher*.json
```

## 2. Make the key (the person does this in their own terminal, not in the chat)
Keep it outside the project, for example in a folder `keys` in the home folder. Replace `myapp`.
`keytool` comes with Android Studio:

Windows (PowerShell):
```
mkdir "$env:USERPROFILE\keys" -Force
& "C:\Program Files\Android\Android Studio\jbr\bin\keytool.exe" -genkeypair -v -keystore "$env:USERPROFILE\keys\myapp-upload.jks" -alias upload -keyalg RSA -keysize 2048 -validity 10000
```
Mac:
```
mkdir -p ~/keys
"/Applications/Android Studio.app/Contents/jbr/Contents/Home/bin/keytool" -genkeypair -v -keystore ~/keys/myapp-upload.jks -alias upload -keyalg RSA -keysize 2048 -validity 10000
```
It asks for a password (nothing shows while typing, that is normal) and a name. Then: save the password in a password manager,
and copy the `.jks` file to a second place. **Never make a new key when one exists.** Play refuses another key.

## 3. Tell Gradle where it is
Claude creates `keystore.properties` in the project's main folder **with empty passwords**. The person opens it and fills them in.
Use forward slashes, also on Windows:
```
storeFile=C:/Users/you/keys/myapp-upload.jks
storePassword=
keyAlias=upload
keyPassword=
```
(With the command above both passwords are the same.)

In `app/build.gradle.kts`:
```kotlin
import java.util.Properties

val keystoreFile = rootProject.file("keystore.properties")
val keystore = Properties().apply { if (keystoreFile.exists()) keystoreFile.inputStream().use { load(it) } }

android {
    signingConfigs {
        if (keystoreFile.exists()) {
            create("release") {
                storeFile = file(keystore.getProperty("storeFile"))
                storePassword = keystore.getProperty("storePassword")
                keyAlias = keystore.getProperty("keyAlias")
                keyPassword = keystore.getProperty("keyPassword")
            }
        }
    }
    buildTypes {
        debug { applicationIdSuffix = ".debug" }        // test version and store version live side by side on the phone
        release {
            signingConfig = signingConfigs.findByName("release")
            isMinifyEnabled = true                      // smaller app, unused code removed
            isShrinkResources = true                    // unused pictures and texts removed
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
        }
    }
}
```
Claude never prints, reads out or logs the contents of `keystore.properties`. The debug suffix changes the package name of the
test version: if the app uses Firebase or another service, that name must be registered there too.

## 4. Build and check
```
./gradlew bundleRelease          (Windows: .\gradlew.bat bundleRelease)
```
- The file is `app/build/outputs/bundle/release/app-release.aab`.
- Is it signed? `keytool -printcert -jarfile app/build/outputs/bundle/release/app-release.aab` must show the name from step 2.
  "Not a signed jar file" means that Gradle did not find `keystore.properties`.
- Is anything secret in git? `git ls-files | grep -iE "jks|keystore|play-publisher"` must print nothing.
- Target API level: Google raises the minimum every year. https://developer.android.com/google/play/requirements/target-sdk

An `.aab` cannot be opened on a phone. To test the shrunk version, use `./gradlew installRelease`, then open every screen.

## 5. Only the release version crashes?
Shrinking removed something that is looked up by name. Read the crash (`adb logcat -d -b crash -t 100`):
- `ClassNotFoundException`, `NoSuchMethodException`, broken saved data: add a keep rule in `app/proguard-rules.pro`.
- `Resources$NotFoundException` or `Resource ID #0x0`: the picture or text was removed. Keep it in `app/src/main/res/raw/keep.xml`.

Real example. In Flapu the Licences page was dead in the release version only. This file fixed it:
```xml
<?xml version="1.0" encoding="utf-8"?>
<resources xmlns:tools="http://schemas.android.com/tools"
    tools:keep="@layout/libraries_social_licenses_*,@layout/license_menu_*,@string/license_*" />
```
Keep only what the crash names. Do not switch shrinking off to make the crash go away.
