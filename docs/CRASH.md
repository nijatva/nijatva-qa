# njqa crash — crash dashboard, bina server

Nijatva apps `Diagnostics` se jo crash file banati hain (`crash-*.txt`), unhe ye tool
group karta hai. Wahi kaam jo Crashlytics ka dashboard karta hai — par aapke laptop pe,
aur bina kisi ka data kahin bheje.

## Chalana

```bash
python njqa_crash.py reports/
python njqa_crash.py reports/ --json > crashes.json
python njqa_crash.py reports/ --min 3        # sirf 3+ baar dikhne wale
python njqa_crash.py reports/ --strict       # top 5 frames pe group karo
```

## Output

```
4 report(s), 3 distinct crash(es)

fp          n  first seen        last seen         top frame                             app
a1e8914f    2  2026-12-01 10:11  2026-12-03 09:02  ...VaultCrypto.master                 com.nijatva.vault
84794e95    1  2026-12-02 21:15  2026-12-02 21:15  ...NoteStore.cacheAll                 com.nijatva.notes
f574440e    1  2026-12-02 18:30  2026-12-02 18:30  ...NoteStore.load                     com.nijatva.notes
```

- **fp** — fingerprint: exception type + top frame
- **n** — kitne reports
- **first seen** — naya crash (yahi "velocity alert" hai)
- **last seen** — ab bhi aa raha hai ya nahi

## Fingerprint ka faisla

Default: **exception + top frame**. Line numbers hata diye jaate hain, isliye ek hi bug do
builds me ek row me aata hai.

`--strict`: top 5 frames. Zyada precise, par stack ki depth badalne pe ek bug do rows me
toot jaata hai. Isliye default strict nahi hai — grouping ka poora point yahi hai.

## Kya nahi karta

- koi network call nahi, koi upload nahi
- koi account nahi
- symbolication nahi (obfuscated names ke liye `mapping.txt` se `retrace` chalao)

## Files

| File | Kahan |
|---|---|
| `njqa_crash.py` | `nijatva-qa/` |
| `README.md` | `nijatva-qa/docs/CRASH.md` |
| `crash-report.yml` | `.github/ISSUE_TEMPLATE/` (org repo) |
