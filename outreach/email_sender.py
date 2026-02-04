"""
Email Outreach Module
- Sends personalized emails via SMTP
- Uses templates with {{name}} and {{company}} placeholders
- Maintains sent logs in data/logs.csv
- Supports HTML and plain text emails
"""

import os
import csv
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from string import Template

import pandas as pd
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
LEADS_FILE = os.path.join(DATA_DIR, "leads.csv")
LOGS_FILE = os.path.join(DATA_DIR, "logs.csv")
LOG_DIR = os.path.join(BASE_DIR, "logs")

# Setup logging
os.makedirs(LOG_DIR, exist_ok=True)
logging.basicConfig(
    filename=os.path.join(LOG_DIR, "email.log"),
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Log CSV headers
LOG_COLUMNS = [
    "id", "lead_id", "channel", "recipient", "subject",
    "status", "sent_at", "message_type",
]

# Email templates
EMAIL_TEMPLATES = {
    "intro": {
        "subject": "Quick Intro - {{company}} x Our Agency",
        "body": """Hi {{name}},

I came across {{company}} and was really impressed by what you're building.

At Our Agency, we specialize in helping businesses like yours scale through
digital marketing, branding, and content strategies that actually convert.

Would you be open to a quick 15-min call this week to explore how we can
help {{company}} grow?

Looking forward to hearing from you!

Best regards,
Our Agency Team
""",
    },
    "followup_1": {
        "subject": "Following up - {{company}} x Our Agency",
        "body": """Hi {{name}},

Just following up on my previous email. I understand things get busy!

I'd love to share a few ideas that could help {{company}} reach more
customers and boost your online presence.

No strings attached - just a quick conversation to see if there's a fit.

Would this week work for a brief call?

Best,
Our Agency Team
""",
    },
    "followup_2": {
        "subject": "Last follow-up - {{company}}",
        "body": """Hi {{name}},

I don't want to be a bother, so this will be my last email.

If you ever need help with digital marketing, social media, or branding
for {{company}}, feel free to reach out. We're always happy to help.

Wishing you all the best!

Regards,
Our Agency Team
""",
    },
}


def init_logs_file():
    """Initialize logs.csv with headers if it doesn't exist."""
    if not os.path.exists(LOGS_FILE):
        pd.DataFrame(columns=LOG_COLUMNS).to_csv(LOGS_FILE, index=False)


def get_next_log_id():
    """Get the next log entry ID."""
    init_logs_file()
    df = pd.read_csv(LOGS_FILE)
    if df.empty:
        return 1
    return int(df["id"].max()) + 1


def fill_template(template_str, name, company):
    """Replace {{name}} and {{company}} placeholders in template."""
    result = template_str.replace("{{name}}", name)
    result = result.replace("{{company}}", company)
    return result


def send_email(to_email, subject, body, name="", company=""):
    """
    Send a single email via SMTP.
    Returns True on success, False on failure.
    """
    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_pass = os.getenv("SMTP_PASSWORD", "")
    from_name = os.getenv("FROM_NAME", "Our Agency")

    if not smtp_user or not smtp_pass:
        logger.error("SMTP credentials not set in .env file")
        print("[ERROR] SMTP credentials not configured. Check your .env file.")
        return False

    # Fill placeholders
    subject = fill_template(subject, name, company)
    body = fill_template(body, name, company)

    try:
        msg = MIMEMultipart("alternative")
        msg["From"] = f"{from_name} <{smtp_user}>"
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)

        logger.info(f"Email sent to {to_email}: {subject}")
        return True

    except smtplib.SMTPException as e:
        logger.error(f"SMTP error sending to {to_email}: {e}")
        return False
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {e}")
        return False


def log_outreach(lead_id, channel, recipient, subject, status, msg_type="intro"):
    """Log outreach activity to logs.csv."""
    init_logs_file()
    log_entry = {
        "id": get_next_log_id(),
        "lead_id": lead_id,
        "channel": channel,
        "recipient": recipient,
        "subject": subject,
        "status": status,
        "sent_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "message_type": msg_type,
    }
    df = pd.read_csv(LOGS_FILE)
    new_df = pd.concat([df, pd.DataFrame([log_entry])], ignore_index=True)
    new_df.to_csv(LOGS_FILE, index=False)
    logger.info(f"Logged {channel} outreach to {recipient}: {status}")


def send_outreach_emails(template_name="intro"):
    """
    Send outreach emails to all leads with status 'New'.
    Uses the specified template.
    """
    if template_name not in EMAIL_TEMPLATES:
        print(f"[ERROR] Template '{template_name}' not found.")
        return

    template = EMAIL_TEMPLATES[template_name]

    if not os.path.exists(LEADS_FILE):
        print("[ERROR] No leads file found. Run the scraper first.")
        return

    df = pd.read_csv(LEADS_FILE)
    # Filter leads with status New (for intro) or Contacted (for follow-ups)
    if template_name == "intro":
        targets = df[df["status"] == "New"]
    else:
        targets = df[df["status"] == "Contacted"]

    if targets.empty:
        print(f"[!] No leads found for template '{template_name}'.")
        return

    sent_count = 0
    failed_count = 0

    for _, lead in targets.iterrows():
        email = str(lead.get("email", "")).strip()
        if not email or email == "nan":
            continue

        company = str(lead.get("company", "Unknown"))
        # Use company name as contact name if no name field
        name = company.split()[0] if company != "Unknown" else "there"

        subject = template["subject"]
        body = template["body"]

        success = send_email(email, subject, body, name, company)

        if success:
            sent_count += 1
            log_outreach(
                lead["id"], "email", email, subject, "sent", template_name
            )
            # Update lead status to Contacted
            if template_name == "intro":
                df.loc[df["id"] == lead["id"], "status"] = "Contacted"
        else:
            failed_count += 1
            log_outreach(
                lead["id"], "email", email, subject, "failed", template_name
            )

    # Save updated statuses
    df.to_csv(LEADS_FILE, index=False)

    print(f"\n[OK] Emails sent: {sent_count} | Failed: {failed_count}")
    logger.info(
        f"Outreach batch complete - Sent: {sent_count}, Failed: {failed_count}"
    )


def run_email_outreach():
    """Interactive CLI for email outreach."""
    print("\n" + "=" * 50)
    print("  OutreachPilot | Email Outreach")
    print("=" * 50)
    print("\n[1] Send intro emails (New leads)")
    print("[2] Send follow-up 1 (Contacted leads)")
    print("[3] Send follow-up 2 (Contacted leads)")
    print("[4] Send custom email")
    print("[5] View sent logs")
    print("[6] Back to main menu")

    choice = input("\nSelect option: ").strip()

    if choice == "1":
        send_outreach_emails("intro")
    elif choice == "2":
        send_outreach_emails("followup_1")
    elif choice == "3":
        send_outreach_emails("followup_2")
    elif choice == "4":
        to = input("Recipient email: ").strip()
        subject = input("Subject: ").strip()
        body = input("Message body: ").strip()
        success = send_email(to, subject, body)
        if success:
            print("[OK] Email sent!")
        else:
            print("[FAIL] Email could not be sent.")
    elif choice == "5":
        init_logs_file()
        df = pd.read_csv(LOGS_FILE)
        email_logs = df[df["channel"] == "email"]
        if email_logs.empty:
            print("\n[!] No email logs yet.")
        else:
            print(f"\nEmail logs ({len(email_logs)} entries):")
            print("-" * 80)
            print(email_logs.to_string(index=False))
    elif choice == "6":
        return


if __name__ == "__main__":
    run_email_outreach()
