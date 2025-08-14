import argparse, json, re, time, sys
from pathlib import Path

import requests
from bs4 import BeautifulSoup

# Dynamic scraping (optional)
try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
except Exception:
    webdriver = None

UDYAM_URL = "https://udyamregistration.gov.in/UdyamRegistration.aspx"

OUT_DIR = Path("output")
OUT_DIR.mkdir(parents=True, exist_ok=True)

def normalize_text(s):
    if not s:
        return None
    return re.sub(r"\s+", " ", s).strip()

def extract_fields_from_soup(soup):
    fields = []
    for el in soup.find_all(["input", "select", "textarea"]):
        # skip hidden inputs that are not relevant (we keep __VIEWSTATE-like for reference)
        field = {
            "tag": el.name,
            "id": el.get("id"),
            "name": el.get("name"),
            "type": el.get("type"),
            "maxlength": el.get("maxlength"),
            "pattern": el.get("pattern"),
            "placeholder": el.get("placeholder"),
            "required": True if el.get("required") is not None else False,
            "class": el.get("class"),
        }
        fields.append(field)
    return fields

def map_labels(soup, fields):
    # Build index of labels by 'for' attr
    label_for = {}
    for lab in soup.find_all("label"):
        _for = lab.get("for")
        text = normalize_text(lab.get_text(" ", strip=True))
        if _for and text:
            label_for[_for] = text

    # try attach labels by id or proximity
    for f in fields:
        lbl = None
        if f.get("id") and f["id"] in label_for:
            lbl = label_for[f["id"]]
        if not lbl:
            # proximity: check previous sibling text
            el = soup.find(id=f.get("id")) if f.get("id") else None
            if el:
                prev = el.find_previous(string=True)
                if prev:
                    txt = normalize_text(str(prev))
                    if txt and len(txt) < 120:
                        lbl = txt
        f["label"] = lbl
    return fields

def extract_buttons(soup):
    btns = []
    for el in soup.find_all(["button", "input"]):
        if el.name == "input" and el.get("type") not in ("submit", "button"):
            continue
        text = el.get_text(" ", strip=True) if el.name == "button" else el.get("value")
        text = normalize_text(text)
        if text:
            btns.append({
                "tag": el.name,
                "type": el.get("type"),
                "id": el.get("id"),
                "name": el.get("name"),
                "text": text
            })
    return btns

def sniff_validations(soup):
    validations = {}

    # PAN regex commonly used
    pan_regex = r"[A-Za-z]{5}[0-9]{4}[A-Za-z]{1}"
    validations["PAN"] = pan_regex

    # Aadhaar is 12 digits; do NOT validate via regex beyond digit length in UI
    aadhar_regex = r"\d{12}"
    validations["AADHAAR"] = aadhar_regex

    # Collect any pattern= attributes found on page
    patterns = []
    for el in soup.find_all(attrs={"pattern": True}):
        patterns.append({
            "for": el.get("id") or el.get("name"),
            "pattern": el.get("pattern")
        })
    validations["patterns_on_page"] = patterns
    return validations

def build_schema(step1_fields, step2_fields, buttons, validations):
    return {
        "source": UDYAM_URL,
        "scraped_at_epoch": int(time.time()),
        "steps": [
            {
                "step": 1,
                "title": "Aadhaar Verification with OTP",
                "fields": step1_fields,
            },
            {
                "step": 2,
                "title": "PAN Verification",
                "fields": step2_fields,
            }
        ],
        "ui": {
            "buttons": buttons
        },
        "validations": validations
    }

def static_scrape():
    # Fake browser headers to avoid bot-block
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/115.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.google.com/",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
    }

    # Fetch the page
    resp = requests.get(UDYAM_URL, headers=headers, timeout=20)
    if resp.status_code != 200:
        raise requests.HTTPError(
            f"Failed to fetch page: {resp.status_code} - {resp.reason}"
        )

    soup = BeautifulSoup(resp.text, "lxml")

    # Extract form fields
    all_fields = extract_fields_from_soup(soup)
    all_fields = map_labels(soup, all_fields)

    # Extract buttons
    btns = extract_buttons(soup)

    # Extract validation patterns
    validations = sniff_validations(soup)

    # Split into Step 1 and Step 2 based on keywords
    step1 = [f for f in all_fields if any(k in (f.get("id") or "") + (f.get("name") or "") for k in ["aadhaar", "aadhar", "otp", "Aadhaar"])]
    step2 = [f for f in all_fields if any(k in (f.get("id") or "") + (f.get("name") or "") for k in ["pan", "PAN", "Pan"])]

    # Build schema
    schema = build_schema(step1, step2, btns, validations)

    # Save to JSON
    OUT_DIR.joinpath("form_schema.json").write_text(
        json.dumps(schema, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Wrote {OUT_DIR/'form_schema.json'}")


def dynamic_scrape():
    if webdriver is None:
        raise SystemExit("Selenium not installed or import failed. Install and retry.")

    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-gpu")
    driver = webdriver.Chrome(options=opts)

    try:
        driver.get(UDYAM_URL)
        time.sleep(3)

        # capture initial DOM
        html = driver.page_source
        soup = BeautifulSoup(html, "lxml")

        all_fields = extract_fields_from_soup(soup)
        all_fields = map_labels(soup, all_fields)
        btns = extract_buttons(soup)
        validations = sniff_validations(soup)

        # Try to detect the Aadhaar section and PAN section by visible text/buttons
        # (Optionally, you can click "Validate & Generate OTP" after putting dummy value to reveal OTP field,
        # but DO NOT submit any real requests. We only map the UI elements present in DOM.)

        step1 = [f for f in all_fields if any(k in (f.get("id") or "") + (f.get("name") or "") for k in ["aadhaar", "aadhar", "otp", "Aadhaar"])]
        step2 = [f for f in all_fields if any(k in (f.get("id") or "") + (f.get("name") or "") for k in ["pan", "PAN", "Pan"])]

        schema = build_schema(step1, step2, btns, validations)
        OUT_DIR.joinpath("form_schema.json").write_text(json.dumps(schema, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {OUT_DIR/'form_schema.json'}")
    finally:
        driver.quit()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["static", "dynamic"], default="static", help="static=Requests+BS4 (fast), dynamic=Selenium (JS-rendered)")
    args = ap.parse_args()

    if args.mode == "static":
        static_scrape()
    else:
        dynamic_scrape()

if __name__ == "__main__":
    main()