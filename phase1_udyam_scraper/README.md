# Phase 1 — Udyam Form Scraper (Steps 1 & 2)

This scraper extracts **form fields, labels, validation patterns, and UI structure** from the first two steps of the official Udyam Registration portal (`/UdyamRegistration.aspx`). It outputs a normalized JSON schema you can feed into your frontend to render the form dynamically.

> Note: This scraper does **not** collect any personal data. It only extracts field metadata (names, IDs, labels, types, patterns).

## Quick Start

```bash
# 1) Create virtual env (optional, recommended)
python -m venv .venv && . .venv/bin/activate  # on Windows: .venv\Scripts\activate

# 2) Install deps
pip install -r requirements.txt

# 3) Run static scraper first (fast)
python scrape_udyam.py --mode static

# 4) If some fields are dynamically injected by JS, run dynamic mode (needs Chrome/Chromedriver)
python scrape_udyam.py --mode dynamic

# 5) Output
cat output/form_schema.json
```

## What it extracts

- **Fields**: tag (`input|select|textarea`), `id`, `name`, `type`, `maxlength`, `pattern`, `placeholder`, `required`
- **Labels** matched to fields (by `for` attribute or DOM proximity)
- **Buttons** and key UI actions (`Validate & Generate OTP`, `Validate PAN`)
- **Validation** patterns discovered in attributes or inline scripts (PAN regex etc.)

## Notes

- The script tries static HTTP parse first. If parts are dynamic (e.g., OTP modal), use `--mode dynamic`.
- Make sure you have a **Chrome** browser and a compatible **chromedriver** on PATH for dynamic mode.
- The scraper is limited to **Step 1 (Aadhaar + OTP)** and **Step 2 (PAN validation)** only, per assignment.

## Legal/Ethical

- Respect the portal’s Terms of Use, robots.txt, and do not overload servers.
- Use low frequency and only for form metadata extraction required for UI replication.