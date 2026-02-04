"""
Lead Collection Module
- Scrapes company name, email, phone, website from given URLs
- Supports CSV import
- Removes duplicates
- Saves cleaned data to data/leads.csv
"""

import os
import re
import csv
import logging
from datetime import datetime

import requests
from bs4 import BeautifulSoup
import pandas as pd

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
LEADS_FILE = os.path.join(DATA_DIR, "leads.csv")
LOG_DIR = os.path.join(BASE_DIR, "logs")

# Setup logging
os.makedirs(LOG_DIR, exist_ok=True)
logging.basicConfig(
    filename=os.path.join(LOG_DIR, "scraper.log"),
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# CSV headers for leads
LEAD_COLUMNS = [
    "id", "company", "email", "phone", "website",
    "source", "status", "created_at",
]


def init_leads_file():
    """Initialize leads.csv with headers if it doesn't exist."""
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(LEADS_FILE):
        pd.DataFrame(columns=LEAD_COLUMNS).to_csv(LEADS_FILE, index=False)
        logger.info("Initialized leads.csv")


def get_next_id():
    """Get the next lead ID."""
    init_leads_file()
    df = pd.read_csv(LEADS_FILE)
    if df.empty:
        return 1
    return int(df["id"].max()) + 1


def extract_emails(text):
    """Extract email addresses from text."""
    pattern = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
    return list(set(re.findall(pattern, text)))


def extract_phones(text):
    """Extract phone numbers from text."""
    pattern = r"[\+]?[1-9]?[0-9\s\-\(\)]{7,15}"
    matches = re.findall(pattern, text)
    # Clean up matches
    cleaned = []
    for m in matches:
        phone = re.sub(r"[\s\-\(\)]", "", m).strip()
        if len(phone) >= 7:
            cleaned.append(phone)
    return list(set(cleaned))


def scrape_url(url):
    """
    Scrape a single URL for lead info.
    Returns a dict with company, email, phone, website.
    """
    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        # Extract page text
        page_text = soup.get_text(separator=" ", strip=True)

        # Company name: try <title> or <meta name="og:site_name">
        company = ""
        og_tag = soup.find("meta", property="og:site_name")
        if og_tag and og_tag.get("content"):
            company = og_tag["content"].strip()
        elif soup.title and soup.title.string:
            company = soup.title.string.strip().split("|")[0].split("-")[0].strip()

        # Extract emails and phones from page text
        emails = extract_emails(page_text)
        phones = extract_phones(page_text)

        # Also check mailto: links
        for a_tag in soup.find_all("a", href=True):
            href = a_tag["href"]
            if href.startswith("mailto:"):
                email = href.replace("mailto:", "").split("?")[0].strip()
                if email and email not in emails:
                    emails.append(email)
            elif href.startswith("tel:"):
                phone = href.replace("tel:", "").strip()
                if phone:
                    phones.append(phone)

        lead = {
            "company": company or "Unknown",
            "email": emails[0] if emails else "",
            "phone": phones[0] if phones else "",
            "website": url,
            "source": "scraper",
        }

        logger.info(f"Scraped lead from {url}: {lead['company']}")
        return lead

    except requests.RequestException as e:
        logger.error(f"Failed to scrape {url}: {e}")
        return None


def scrape_multiple_urls(urls):
    """Scrape multiple URLs and return list of leads."""
    leads = []
    for url in urls:
        url = url.strip()
        if not url:
            continue
        if not url.startswith("http"):
            url = "https://" + url
        lead = scrape_url(url)
        if lead:
            leads.append(lead)
    return leads


def import_from_csv(csv_path):
    """
    Import leads from an external CSV file.
    Expected columns: company, email, phone, website
    """
    try:
        df = pd.read_csv(csv_path)
        required = {"company", "email"}
        if not required.issubset(set(df.columns)):
            logger.error(
                f"CSV missing required columns. Found: {list(df.columns)}"
            )
            print(f"[ERROR] CSV must have at least columns: {required}")
            return []

        leads = []
        for _, row in df.iterrows():
            lead = {
                "company": str(row.get("company", "Unknown")).strip(),
                "email": str(row.get("email", "")).strip(),
                "phone": str(row.get("phone", "")).strip(),
                "website": str(row.get("website", "")).strip(),
                "source": "csv_import",
            }
            if lead["email"]:
                leads.append(lead)

        logger.info(f"Imported {len(leads)} leads from {csv_path}")
        return leads

    except Exception as e:
        logger.error(f"CSV import failed: {e}")
        print(f"[ERROR] CSV import failed: {e}")
        return []


def save_leads(leads):
    """
    Save leads to leads.csv, removing duplicates by email.
    Returns count of new leads added.
    """
    init_leads_file()
    existing_df = pd.read_csv(LEADS_FILE)
    existing_emails = set(existing_df["email"].dropna().str.lower())

    new_leads = []
    next_id = get_next_id()

    for lead in leads:
        email = lead.get("email", "").lower().strip()
        if not email or email in existing_emails:
            continue
        existing_emails.add(email)
        new_leads.append({
            "id": next_id,
            "company": lead["company"],
            "email": lead["email"],
            "phone": lead.get("phone", ""),
            "website": lead.get("website", ""),
            "source": lead.get("source", "manual"),
            "status": "New",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })
        next_id += 1

    if new_leads:
        new_df = pd.DataFrame(new_leads)
        combined = pd.concat([existing_df, new_df], ignore_index=True)
        combined.to_csv(LEADS_FILE, index=False)
        logger.info(f"Saved {len(new_leads)} new leads (duplicates removed)")

    return len(new_leads)


def run_scraper():
    """Interactive CLI for the scraper module."""
    init_leads_file()
    print("\n" + "=" * 50)
    print("  OutreachPilot | Lead Scraper")
    print("=" * 50)
    print("\n[1] Scrape URLs")
    print("[2] Import from CSV")
    print("[3] View current leads")
    print("[4] Back to main menu")

    choice = input("\nSelect option: ").strip()

    if choice == "1":
        print("\nEnter URLs to scrape (comma-separated):")
        urls_input = input("> ").strip()
        urls = [u.strip() for u in urls_input.split(",")]
        print(f"\nScraping {len(urls)} URL(s)...")
        leads = scrape_multiple_urls(urls)
        if leads:
            count = save_leads(leads)
            print(f"\n[OK] {count} new leads added to database.")
        else:
            print("\n[!] No leads found from the provided URLs.")

    elif choice == "2":
        csv_path = input("\nEnter CSV file path: ").strip()
        if os.path.exists(csv_path):
            leads = import_from_csv(csv_path)
            if leads:
                count = save_leads(leads)
                print(f"\n[OK] {count} new leads imported.")
            else:
                print("\n[!] No valid leads found in CSV.")
        else:
            print(f"\n[ERROR] File not found: {csv_path}")

    elif choice == "3":
        df = pd.read_csv(LEADS_FILE)
        if df.empty:
            print("\n[!] No leads in database yet.")
        else:
            print(f"\nTotal leads: {len(df)}")
            print("-" * 80)
            print(df.to_string(index=False))

    elif choice == "4":
        return


if __name__ == "__main__":
    run_scraper()
