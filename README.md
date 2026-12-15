# Quantifying the Visual Downplaying of Reject Options in Cookie Consent Banners

A proof of concept (POC) that captures cookie consent banners, measures how visually prominent the **Accept** option is compared with the **Reject** option, and tests whether a simple mathematical score can flag a **visually downplayed rejection**.

> Research prototype. It reports *potential* patterns from observable features. It does not judge designer intent or legal compliance.

---

## What it does

1. Opens a web page in a fresh (private-style) browser with **Playwright**.
2. Finds the Accept control and the Reject (or settings) control, anywhere on the screen.
3. Measures each one: size, font size, contrast ratio, color saturation, and position.
4. Saves a screenshot and a crop of the banner for human labeling.
5. Compares a scoring model against simple baselines on the labeled banners.

```
web page -> capture.py -> features.csv + crops/ -> human labels -> model.py -> results
```

---

## Folder layout

```
poc/
├── README.md
├── requirements.txt
├── make_fixtures.py     # builds 15 test banners
├── capture.py           # captures pages and measures controls
├── kappa.py             # checks agreement between two annotators
├── model.py             # scores banners and compares methods
├── urls.txt             # your list of pages to capture
├── labels_a.csv         # Annotator A (you create this)
├── labels_b.csv         # Annotator B (you create this)
├── labels.csv           # final agreed labels (you create this)
├── fixtures/            # created by make_fixtures.py
├── shots/               # created by capture.py
├── crops/               # created by capture.py
├── features.csv         # created by capture.py
└── skipped.csv          # created by capture.py
```

---

## Setup (about 10 minutes)

### 1. Install Python

You need Python 3.9 or newer. Check with:

```bash
python --version
```

If the command is not found, install Python from python.org and tick **Add Python to PATH** during installation.

### 2. Get the project

```bash
git clone <your-repository-url>
cd poc
```

### 3. Create a virtual environment

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\activate
```

If activation is blocked, run this once and try again:

```powershell
Set-ExecutionPolicy -Scope Process RemoteSigned
```

**Mac or Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

You should see `(.venv)` at the start of your terminal line.

### 4. Install the packages

Create a file named `requirements.txt` containing:

```text
playwright
pillow
numpy
pandas
scikit-learn
```

Then run:

```bash
pip install -r requirements.txt
playwright install chromium
```

### 5. Check that it works

```bash
python -c "import playwright, pandas, sklearn; print('OK')"
```

It should print `OK`.

---

## How to run it

Run the steps in this order.

### Step 1. Build the test banners

```bash
python make_fixtures.py
```

This writes 15 HTML banners to `fixtures/`. Double-click `fixtures/fx_07.html` to see one: a bottom banner with a blue Accept button and a small gray Reject link.

> The `intended` column in `fixtures_meta.csv` is the designer's guess. It is **not** ground truth. Labels come from people in Step 4.

### Step 2. List the pages to capture

Edit `urls.txt`. One entry per line. Lines starting with `#` are ignored.

```text
# fixtures
fixtures/fx_01.html
fixtures/fx_07.html
# live pages
https://example-shop.com
```

Tips for live pages:

- Use public pages only. No logins.
- Check each site's terms of use.
- Open the page in a private window first, and keep it only if a cookie banner appears.
- Write down the date you captured it. Banners can differ by country.

### Step 3. Capture and measure

```bash
python capture.py
```

When it finishes, it prints how many banners were saved and how many were skipped. You now have:

| File or folder | What it holds |
|---|---|
| `features.csv` | One row per page with all measurements |
| `shots/` | Screenshot of each page |
| `crops/` | Image of the banner, with no numbers, for labeling |
| `skipped.csv` | Pages that failed, with the reason |

**Check every crop by hand.** The script takes the first control whose text matches, so it can pick the wrong one. Delete wrong rows from `features.csv`, or fix the word patterns at the top of `capture.py` and rerun.

The `alt_type` column in `features.csv` says what the alternative to Accept was:

| alt_type | Meaning |
|---|---|
| `reject` | A direct reject option, such as "Reject all" or "Essential cookies only" |
| `settings` | Only a settings or options button |
| `none` | No alternative found. These pages are left out of the model and counted separately |

### Step 4. Label the banners (humans, not code)

Two people label **separately**, looking only at the images in `crops/`.

Create `labels_a.csv` and `labels_b.csv`, one per person:

```text
id,label
000,0
001,1
002,1
```

- `1` = downplayed: the alternative looks clearly less noticeable than Accept.
- `0` = balanced: both look similarly noticeable.

Rules:

- Do not look at the other person's file or at `features.csv`.
- Use only `0` or `1`.
- Keep ids as three digits (`000`, not `0`). Edit the file in VS Code, not Excel, or format the id column as Text.
- Skip pages whose `alt_type` is `none`.

### Step 5. Check agreement

```bash
python kappa.py
```

It prints Cohen's kappa, the raw agreement, and the ids where you disagree.

- Target: kappa of 0.61 or higher.
- If it is lower, improve the labeling rubric and relabel.
- Do not edit `labels_a.csv` or `labels_b.csv` afterward.

A third person settles each disagreement. Save the final labels as `labels.csv` with the same two columns. If there were no disagreements, copy `labels_a.csv` to `labels.csv`.

### Step 6. Run the model

```bash
python model.py
```

It prints a table of precision, recall, F1, and false-positive rate for:

- the equal-weight downplay score (the ratio of Accept to Reject prominence)
- single-feature baselines (area, contrast, font size)
- a learned-weights version

It also prints the learned weights, which show which features mattered. Results use leave-one-out cross-validation, so no banner is used to tune and to test.

---

## How the score works

Each control gets a **prominence score**:

```
P(c) = w1*A + w2*CR + w3*F + w4*S + w5*Pos
```

| Symbol | Meaning |
|---|---|
| A | Relative area |
| CR | Contrast ratio (WCAG relative luminance) |
| F | Font size relative to the page median |
| S | Saturation minus the page median saturation |
| Pos | Position score on the screen |

The **downplay score** compares the two options:

```
D = P(accept) / P(reject)
```

A banner is flagged as a potential downplayed rejection when `D` is at or above a threshold chosen on the labeled data.

---

## Troubleshooting

| Problem | What to try |
|---|---|
| `python` not found | Reinstall Python and tick Add to PATH |
| Cannot activate `.venv` on Windows | Run `Set-ExecutionPolicy -Scope Process RemoteSigned` |
| Browser not found | Run `playwright install chromium` with `.venv` active |
| "no accept control found" | The banner may appear late, use other wording, or be blocked. Check `skipped.csv` |
| Wrong button in a crop | Make the patterns at the top of `capture.py` more specific |
| No rows after merging labels | The ids differ, for example `0` and `000`. Keep three digits in every file |
| Banner missing on a live site | It may depend on your country or IP address. Log it as skipped |
| Site shows a robot check | Skip the site and note it in `skipped.csv`. Do not try to get around it |

---

## Settings you can change

At the top of `capture.py`:

| Setting | Default | Use |
|---|---|---|
| `HEADLESS` | `True` | Set `False` to watch the browser |
| `CHANNEL` | `None` | Set `'chrome'` to use your installed Chrome |
| `LOCALE` | `'en-US'` | Browser language |
| `TIMEZONE` | `'Asia/Manila'` | Browser time zone |

Each page opens in a brand-new browser context, which behaves like a private window: no cookies or saved consent carry over. The banner a site shows depends mostly on your IP address, which these settings do not change.

---

## Limitations

- Desktop view only, one page state, no logins or multi-step flows.
- Small sample, so results are **preliminary**.
- Contrast is text against the control's own background. Gradient and image backgrounds need a manual check.
- Banner wording is matched by keywords, so unusual wording can be missed.
- Results apply to the sampled pages, not to all websites.

---

## Ethics and data

- Public pages and our own fixtures only. No logins and no personal data.
- Sites that block automation are skipped, not bypassed.
- Raw screenshots of commercial sites are kept for academic submission only and are not redistributed. If you publish this repository, add `shots/` and `crops/` from live sites to `.gitignore`.

Suggested `.gitignore`:

```text
.venv/
__pycache__/
shots/
crops/
```

---

## License

[Add a license before making the repository public.]
