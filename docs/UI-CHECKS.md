# UI checks — lint.xml + check_ui.py

Do cheezein: Android Lint ka config (jo build me chalta hai) aur ek chhota script
(jo bina build chalta hai, aur wo pakadta hai jo lint nahi pakadta).

## 1. lint.xml — har app me

Copy karo: `app/lint.xml`

Gradle me fail karne ke liye (`app/build.gradle`):

```groovy
android {
    lint {
        abortOnError true
        checkReleaseBuilds true
        lintConfig file("lint.xml")
    }
}
```

Kotlin DSL (`build.gradle.kts`):

```kotlin
android {
    lint {
        abortOnError = true
        checkReleaseBuilds = true
        lintConfig = file("lint.xml")
    }
}
```

Jo checks chalu hote hain: `TouchTargetSizeCheck`, `ContentDescription`, `HardcodedText`,
`HardcodedColor`, `SmallSp`, `RtlHardcoded`, `TextContrastCheck`.

## 2. check_ui.py — jo lint nahi dekhta

```bash
python check_ui.py app/src/main/res --src app/src/main/java
python check_ui.py --json app/src/main/res --src app/src/main/java
python check_ui.py --strict app/src/main/res --src app/src/main/java
```

| Rule | Kya pakadta hai | Level |
|---|---|---|
| `hex` | layout me `#RRGGBB`, ya Java me `0xFF...` / `Color.parseColor` | FAIL |
| `a11y` | ImageView/ImageButton bina `contentDescription` | FAIL |
| `dimen` | padding/margin literal dp me (token ki jagah) | WARN |
| `type` | `setTextSize(..., 14)` ya `android:textSize="14sp"` literal | WARN |

## 3. Kyun dono chahiye

Nijatva apps UI **do tarah** se banate hain:

- `nijatva-dialer` — 33 XML layouts
- `nijatva-notes`, `contacts`, `messages`, `gallery` — **0 layouts**, sab Java/Kotlin code me

Sirf lint chalaoge to programmatic UI wale apps "clean" dikhenge, jabki unme poora
palette hardcoded hai. Isliye `--src` ke bina script adhoora hai.

## 4. Pehla result (6 December 2026)

| App | Layouts | Source files | Errors | Warnings |
|---|---|---|---|---|
| nijatva-dialer | 33 | 50 | 98 | 353 |
| nijatva-gallery | 0 | 36 | 66 | 37 |
| nijatva-contacts | 0 | 22 | 39 | 24 |
| nijatva-messages | 0 | 19 | 38 | 17 |
| nijatva-notes | 0 | 10 | 10 | 0 |

Sabse bada shared karan: `com/nijatva/signature/SignatureViews.java` **har app me copy**
hua pada hai (dialer, contacts, messages) — usme hardcoded colours aur literal text sizes hain.
Yani `:signature` module dependency ke roop me use nahi ho raha, copy ho raha hai.
