"""
WhatsApp Outreach Module
- Sends WhatsApp messages via WhatsApp Cloud API / Twilio
- Uses templates with {{name}} and {{company}} placeholders
- Logs all sent messages
"""

import os
import logging
from datetime import datetime

import requests
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
LEADS_FILE = os.path.join(DATA_DIR, "leads.csv")
LOGS_FILE = os.path.join(DATA_DIR, "logs.csv")
LOG_DIR = os.path.join(BASE_DIR, "logs")

os.makedirs(LOG_DIR, exist_ok=True)
logging.basicConfig(
    filename=os.path.join(LOG_DIR, "whatsapp.log"),
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# WhatsApp message templates
WA_TEMPLATES = {
    "intro": (
        "Hi {{name}}! I'm from Our Agency. "
        "We help businesses like {{company}} grow with digital marketing "
        "and branding. Would you be open to a quick chat?"
    ),
    "followup_1": (
        "Hi {{name}}, just following up! "
        "I'd love to share a few ideas that could help {{company}} "
        "reach more customers. Let me know if you're free for a call!"
    ),
    "followup_2": (
        "Hi {{name}}, last message from me! "
        "If {{company}} ever needs help with marketing or branding, "
        "feel free to reach out. Wishing you the best!"
    ),
}


def fill_template(template_str, name, company):
    """Replace {{name}} and {{company}} placeholders."""
    result = template_str.replace("{{name}}", name)
    result = result.replace("{{company}}", company)
    return result


def send_whatsapp_cloud_api(phone, message):
    """
    Send WhatsApp message using Meta's WhatsApp Cloud API.
    Requires WHATSAPP_PHONE_ID and WHATSAPP_TOKEN in .env.
    """
    phone_id = os.getenv("WHATSAPP_PHONE_ID", "")
    token = os.getenv("WHATSAPP_TOKEN", "")

    if not phone_id or not token:
        logger.error("WhatsApp Cloud API credentials not set")
        return False

    url = f"https://graph.facebook.com/v18.0/{phone_id}/messages"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    # Ensure phone has country code
    clean_phone = phone.strip().replace(" ", "").replace("-", "")
    if not clean_phone.startswith("+"):
        clean_phone = "+91" + clean_phone  # Default to India

    payload = {
        "messaging_product": "whatsapp",
        "to": clean_phone.replace("+", ""),
        "type": "text",
        "text": {"body": message},
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=30)
        if resp.status_code == 200:
            logger.info(f"WhatsApp sent to {phone}")
            return True
        else:
            logger.error(
                f"WhatsApp API error {resp.status_code}: {resp.text}"
            )
            return False
    except requests.RequestException as e:
        logger.error(f"WhatsApp send failed for {phone}: {e}")
        return False


def send_whatsapp_twilio(phone, message):
    """
    Send WhatsApp message using Twilio API.
    Requires TWILIO_SID, TWILIO_TOKEN, TWILIO_WHATSAPP_FROM in .env.
    """
    account_sid = os.getenv("TWILIO_SID", "")
    auth_token = os.getenv("TWILIO_TOKEN", "")
    from_number = os.getenv("TWILIO_WHATSAPP_FROM", "")

    if not account_sid or not auth_token or not from_number:
        logger.error("Twilio credentials not set")
        return False

    clean_phone = phone.strip().replace(" ", "").replace("-", "")
    if not clean_phone.startswith("+"):
        clean_phone = "+91" + clean_phone

    url = (
        f"https://api.twilio.com/2010-04-01/"
        f"Accounts/{account_sid}/Messages.json"
    )

    data = {
        "From": f"whatsapp:{from_number}",
        "To": f"whatsapp:{clean_phone}",
        "Body": message,
    }

    try:
        resp = requests.post(
            url, data=data, auth=(account_sid, auth_token), timeout=30
        )
        if resp.status_code in (200, 201):
            logger.info(f"Twilio WhatsApp sent to {phone}")
            return True
        else:
            logger.error(f"Twilio error {resp.status_code}: {resp.text}")
            return False
    except requests.RequestException as e:
        logger.error(f"Twilio send failed for {phone}: {e}")
        return False


def send_whatsapp(phone, message):
    """
    Send WhatsApp message using the configured provider.
    Checks WHATSAPP_PROVIDER env var (cloud_api or twilio).
    """
    provider = os.getenv("WHATSAPP_PROVIDER", "cloud_api").lower()

    if provider == "twilio":
        return send_whatsapp_twilio(phone, message)
    else:
        return send_whatsapp_cloud_api(phone, message)


def log_whatsapp(lead_id, recipient, status, msg_type="intro"):
    """Log WhatsApp outreach to logs.csv."""
    from outreach.email_sender import init_logs_file, get_next_log_id

    init_logs_file()
    log_entry = {
        "id": get_next_log_id(),
        "lead_id": lead_id,
        "channel": "whatsapp",
        "recipient": recipient,
        "subject": f"WhatsApp {msg_type}",
        "status": status,
        "sent_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "message_type": msg_type,
    }
    df = pd.read_csv(LOGS_FILE)
    new_df = pd.concat([df, pd.DataFrame([log_entry])], ignore_index=True)
    new_df.to_csv(LOGS_FILE, index=False)


def send_outreach_whatsapp(template_name="intro"):
    """
    Send WhatsApp outreach to leads with phone numbers.
    """
    if template_name not in WA_TEMPLATES:
        print(f"[ERROR] Template '{template_name}' not found.")
        return

    template = WA_TEMPLATES[template_name]

    if not os.path.exists(LEADS_FILE):
        print("[ERROR] No leads file found. Run the scraper first.")
        return

    df = pd.read_csv(LEADS_FILE)

    # Filter leads based on template type
    if template_name == "intro":
        targets = df[(df["status"] == "New") & (df["phone"].notna()) & (df["phone"] != "")]
    else:
        targets = df[(df["status"] == "Contacted") & (df["phone"].notna()) & (df["phone"] != "")]

    if targets.empty:
        print(f"[!] No leads with phone numbers found for '{template_name}'.")
        return

    sent_count = 0
    failed_count = 0

    for _, lead in targets.iterrows():
        phone = str(lead.get("phone", "")).strip()
        if not phone or phone == "nan":
            continue

        company = str(lead.get("company", "Unknown"))
        name = company.split()[0] if company != "Unknown" else "there"

        message = fill_template(template, name, company)
        success = send_whatsapp(phone, message)

        if success:
            sent_count += 1
            log_whatsapp(lead["id"], phone, "sent", template_name)
            if template_name == "intro":
                df.loc[df["id"] == lead["id"], "status"] = "Contacted"
        else:
            failed_count += 1
            log_whatsapp(lead["id"], phone, "failed", template_name)

    df.to_csv(LEADS_FILE, index=False)
    print(f"\n[OK] WhatsApp sent: {sent_count} | Failed: {failed_count}")


def run_whatsapp_outreach():
    """Interactive CLI for WhatsApp outreach."""
    print("\n" + "=" * 50)
    print("  OutreachPilot | WhatsApp Outreach")
    print("=" * 50)
    print("\n[1] Send intro messages (New leads)")
    print("[2] Send follow-up 1 (Contacted leads)")
    print("[3] Send follow-up 2 (Contacted leads)")
    print("[4] Send custom message")
    print("[5] View WhatsApp logs")
    print("[6] Back to main menu")

    choice = input("\nSelect option: ").strip()

    if choice == "1":
        send_outreach_whatsapp("intro")
    elif choice == "2":
        send_outreach_whatsapp("followup_1")
    elif choice == "3":
        send_outreach_whatsapp("followup_2")
    elif choice == "4":
        phone = input("Recipient phone (with country code): ").strip()
        message = input("Message: ").strip()
        success = send_whatsapp(phone, message)
        if success:
            print("[OK] WhatsApp message sent!")
        else:
            print("[FAIL] Message could not be sent.")
    elif choice == "5":
        if os.path.exists(LOGS_FILE):
            df = pd.read_csv(LOGS_FILE)
            wa_logs = df[df["channel"] == "whatsapp"]
            if wa_logs.empty:
                print("\n[!] No WhatsApp logs yet.")
            else:
                print(f"\nWhatsApp logs ({len(wa_logs)} entries):")
                print("-" * 80)
                print(wa_logs.to_string(index=False))
        else:
            print("\n[!] No logs file found.")
    elif choice == "6":
        return


if __name__ == "__main__":
    run_whatsapp_outreach()
