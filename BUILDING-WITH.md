# Checking a release with nijatva-qa

This repository holds the **checks**. Nothing here ships on a phone; everything here decides whether
an APK is allowed to.

## What is here

```
njqa.py                 scans an APK: permissions, banned SDKs, signature, index rules
njqa_crash.py           groups crashes from ApplicationExitInfo
check_ui.py             token drift: a colour or radius that is not in the design
check_interop.py        cross-app contract tests
DEVICE-CHECKLIST.md     what to check by hand on a real phone
```

## Running it on an APK

```bash
python3 njqa.py --apk path/to/app-release.apk --class utility --strict-index
```

`--class` must match the app's declared class. `--strict-index` refuses an APK that is not in
`index-v1.json` — use it for releases, never for a fresh CI build.

## What it catches

| Check | Why it matters |
|---|---|
| banned SDKs | an ad or analytics library slipped in |
| permission outside the class | the app asks for more than its job needs |
| debug-signed release | an APK signed with the wrong key |
| certificate pin mismatch | the APK is not signed with the key the app pins |
| targetSdk below policy | the APK would be refused by the index |

## The one rule for a new check

**A check that can be argued with is not a check.** If a failing build can be merged by editing a
comment or adding a suppression, the check does not exist. Make it fail on the artefact, not on the
source.

## Adding a check

```
1. put it in njqa.py as a named check with a clear message
2. make the message say what to do, not just what is wrong
3. run it against a known-good APK and a known-bad one before committing
```

A check that has never failed on a real file is a check nobody has tested.
