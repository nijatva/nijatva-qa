# Pehla UI audit — 6 December 2026

## Numbers

```
dialer     33 layouts · 50 sources · 98 errors · 353 warnings
gallery     0 layouts · 36 sources · 66 errors ·  37 warnings
contacts    0 layouts · 22 sources · 39 errors ·  24 warnings
messages    0 layouts · 19 sources · 38 errors ·  17 warnings
notes       0 layouts · 10 sources · 10 errors ·   0 warnings
```

Total: **251 errors, 431 warnings** — 5 apps me.

## Teen asli problem (aur unka fix)

### 1. `:signature` copy ho raha hai, dependency nahi

```
dialer/app/src/main/java/com/nijatva/signature/SignatureViews.java
contacts/app/src/main/java/com/nijatva/signature/SignatureViews.java
messages/app/src/main/java/com/nijatva/signature/SignatureViews.java
```

Ek hi file teen apps me, aur wahi sabse zyada warnings de rahi hai.
Fix: `implementation(project(":signature"))` — ek jagah theek karo, teen apps sudhar jayengi.

### 2. Palette Java me hardcoded

`nijatva-notes/.../Ui.java`:

```java
public static int BG = 0xFF0E0E0E;
public static int CARD = 0xFF1C1C1C;
```

Yani design tokens ka koi asar nahi — 1.1.0 ka naya radius/colour in apps tak nahi pahuncha.
Fix: `Ui.java` ko `resources.getColor(R.color.nj_bg)` par shift karo, ya `:signature` se lo.

### 3. Text sizes literal

`setTextSize(TypedValue.COMPLEX_UNIT_SP, 12)` — token scale (56/40/28/22/17/15/13/12) se nahi aata.
Fix: `R.dimen.nj_text_caption` use karo.

## Agla kadam

1. `lint.xml` har app me daalo + Gradle me `abortOnError true`
2. `:signature` ko dependency banao (teen apps se copy hatao)
3. `check_ui.py` ko CI me chalao — pehle warning-only, phir fail
4. Ek app (notes) ka `Ui.java` tokens pe shift karo — pattern baaki apps ke liye
