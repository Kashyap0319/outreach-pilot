"""
Follow-Up Scheduler Module
- Auto-sends follow-ups after 3 and 7 days
- Skips leads who have replied
- Logs all follow-up activity
- Can run as a scheduled job
"""

import os
import logging
from datetime import datetime, timedelta

import pandas as pd
import schedule
import time
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
LEADS_FILE = os.path.join(DATA_DIR, "leads.csv")
LOGS_FILE = os.path.join(DATA_DIR, "logs.csv")
LOG_DIR = os.path.join(BASE_DIR, "logs")

os.makedirs(LOG_DIR, exist_ok=True)
logging.basicConfig(
    filename=os.path.join(LOG_DIR, "scheduler.log"),
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Follow-up schedule config
FOLLOWUP_1_DAYS = 3
FOLLOWUP_2_DAYS = 7


def get_leads_for_followup():
    """
    Get leads that need follow-ups.
    Returns dict with 'followup_1' and 'followup_2' lead lists.
    """
    if not os.path.exists(LEADS_FILE) or not os.path.exists(LOGS_FILE):
        return {"followup_1": [], "followup_2": []}

    leads_df = pd.read_csv(LEADS_FILE)
    logs_df = pd.read_csv(LOGS_FILE)

    # Only consider leads with status "Contacted"
    contacted = leads_df[leads_df["status"] == "Contacted"]

    followup_1_leads = []
    followup_2_leads = []

    for _, lead in contacted.iterrows():
        lead_id = lead["id"]

        # Get logs for this lead
        lead_logs = logs_df[logs_df["lead_id"] == lead_id]

        if lead_logs.empty:
            continue

        # Check what has been sent already
        sent_types = set(lead_logs["message_type"].values)

        # Get the last sent timestamp
        last_sent = pd.to_datetime(lead_logs["sent_at"]).max()
        days_since = (datetime.now() - last_sent).days

        # Determine follow-up needed
        if "followup_2" in sent_types:
            continue  # All follow-ups done
        elif "followup_1" in sent_types:
            if days_since >= FOLLOWUP_2_DAYS - FOLLOWUP_1_DAYS:
                followup_2_leads.append(lead.to_dict())
        elif "intro" in sent_types:
            if days_since >= FOLLOWUP_1_DAYS:
                followup_1_leads.append(lead.to_dict())

    return {
        "followup_1": followup_1_leads,
        "followup_2": followup_2_leads,
    }


def run_followups():
    """Execute pending follow-ups for email and WhatsApp."""
    import sys
    sys.path.insert(0, BASE_DIR)

    from outreach.email_sender import (
        send_email, log_outreach, EMAIL_TEMPLATES, fill_template,
    )
    from outreach.whatsapp_sender import (
        send_whatsapp, log_whatsapp, WA_TEMPLATES, fill_template as wa_fill,
    )

    pending = get_leads_for_followup()

    total_sent = 0

    # Follow-up 1
    if pending["followup_1"]:
        print(f"\n[*] Processing {len(pending['followup_1'])} follow-up #1...")
        email_tmpl = EMAIL_TEMPLATES["followup_1"]
        wa_tmpl = WA_TEMPLATES["followup_1"]

        for lead in pending["followup_1"]:
            company = str(lead.get("company", "Unknown"))
            name = company.split()[0] if company != "Unknown" else "there"
            email = str(lead.get("email", "")).strip()
            phone = str(lead.get("phone", "")).strip()
            lead_id = lead["id"]

            # Send email follow-up
            if email and email != "nan":
                subject = fill_template(email_tmpl["subject"], name, company)
                body = fill_template(email_tmpl["body"], name, company)
                success = send_email(email, subject, body, name, company)
                status = "sent" if success else "failed"
                log_outreach(lead_id, "email", email, subject, status, "followup_1")
                if success:
                    total_sent += 1

            # Send WhatsApp follow-up
            if phone and phone != "nan":
                message = wa_fill(wa_tmpl, name, company)
                success = send_whatsapp(phone, message)
                status = "sent" if success else "failed"
                log_whatsapp(lead_id, phone, status, "followup_1")
                if success:
                    total_sent += 1

    # Follow-up 2
    if pending["followup_2"]:
        print(f"\n[*] Processing {len(pending['followup_2'])} follow-up #2...")
        email_tmpl = EMAIL_TEMPLATES["followup_2"]
        wa_tmpl = WA_TEMPLATES["followup_2"]

        for lead in pending["followup_2"]:
            company = str(lead.get("company", "Unknown"))
            name = company.split()[0] if company != "Unknown" else "there"
            email = str(lead.get("email", "")).strip()
            phone = str(lead.get("phone", "")).strip()
            lead_id = lead["id"]

            if email and email != "nan":
                subject = fill_template(email_tmpl["subject"], name, company)
                body = fill_template(email_tmpl["body"], name, company)
                success = send_email(email, subject, body, name, company)
                status = "sent" if success else "failed"
                log_outreach(lead_id, "email", email, subject, status, "followup_2")
                if success:
                    total_sent += 1

            if phone and phone != "nan":
                message = wa_fill(wa_tmpl, name, company)
                success = send_whatsapp(phone, message)
                status = "sent" if success else "failed"
                log_whatsapp(lead_id, phone, status, "followup_2")
                if success:
                    total_sent += 1

    if total_sent == 0 and not pending["followup_1"] and not pending["followup_2"]:
        print("\n[!] No follow-ups pending at this time.")
    else:
        print(f"\n[OK] Follow-ups complete. Total messages sent: {total_sent}")

    logger.info(f"Follow-up cycle complete. Messages sent: {total_sent}")
    return total_sent


def start_scheduler():
    """Start the automated follow-up scheduler."""
    print("\n" + "=" * 50)
    print("  OutreachPilot | Follow-Up Scheduler")
    print("=" * 50)
    print(f"\nFollow-up #1: {FOLLOWUP_1_DAYS} days after initial outreach")
    print(f"Follow-up #2: {FOLLOWUP_2_DAYS} days after initial outreach")
    print("\nScheduler running... (Press Ctrl+C to stop)")
    print("-" * 50)

    # Run immediately on start
    run_followups()

    # Schedule to run every day at 10:00 AM
    schedule.every().day.at("10:00").do(run_followups)

    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    except KeyboardInterrupt:
        print("\n[!] Scheduler stopped.")
        logger.info("Scheduler stopped by user")


def run_scheduler_menu():
    """Interactive CLI for scheduler."""
    print("\n" + "=" * 50)
    print("  OutreachPilot | Follow-Up Scheduler")
    print("=" * 50)
    print("\n[1] Check pending follow-ups")
    print("[2] Run follow-ups now")
    print("[3] Start auto-scheduler (daily at 10:00 AM)")
    print("[4] Back to main menu")

    choice = input("\nSelect option: ").strip()

    if choice == "1":
        pending = get_leads_for_followup()
        f1 = len(pending["followup_1"])
        f2 = len(pending["followup_2"])
        print(f"\nPending follow-ups:")
        print(f"  Follow-up #1 (after {FOLLOWUP_1_DAYS} days): {f1} leads")
        print(f"  Follow-up #2 (after {FOLLOWUP_2_DAYS} days): {f2} leads")

        if f1 > 0:
            print(f"\n  Follow-up #1 leads:")
            for lead in pending["followup_1"]:
                print(f"    - {lead['company']} ({lead['email']})")

        if f2 > 0:
            print(f"\n  Follow-up #2 leads:")
            for lead in pending["followup_2"]:
                print(f"    - {lead['company']} ({lead['email']})")

    elif choice == "2":
        run_followups()

    elif choice == "3":
        start_scheduler()

    elif choice == "4":
        return


if __name__ == "__main__":
    run_scheduler_menu()
