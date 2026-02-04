"""
CRM Lead Manager Module
- Manages lead lifecycle: New -> Contacted -> Replied -> Converted -> Lost
- Auto-updates lead statuses
- Converts leads to clients (clients.csv)
- Provides lead analytics
"""

import os
import logging
from datetime import datetime

import pandas as pd
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
LEADS_FILE = os.path.join(DATA_DIR, "leads.csv")
CLIENTS_FILE = os.path.join(DATA_DIR, "clients.csv")
LOG_DIR = os.path.join(BASE_DIR, "logs")

os.makedirs(LOG_DIR, exist_ok=True)
logging.basicConfig(
    filename=os.path.join(LOG_DIR, "crm.log"),
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Valid lead statuses
VALID_STATUSES = ["New", "Contacted", "Replied", "Converted", "Lost"]

# Client CSV headers
CLIENT_COLUMNS = [
    "id", "company", "email", "phone", "website",
    "converted_at", "project_status", "project_name",
    "deadline", "notes",
]


def init_clients_file():
    """Initialize clients.csv if it doesn't exist."""
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(CLIENTS_FILE):
        pd.DataFrame(columns=CLIENT_COLUMNS).to_csv(CLIENTS_FILE, index=False)
        logger.info("Initialized clients.csv")


def get_leads():
    """Load and return all leads."""
    if not os.path.exists(LEADS_FILE):
        return pd.DataFrame()
    return pd.read_csv(LEADS_FILE)


def get_clients():
    """Load and return all clients."""
    init_clients_file()
    return pd.read_csv(CLIENTS_FILE)


def update_lead_status(lead_id, new_status):
    """
    Update the status of a lead.
    Valid statuses: New, Contacted, Replied, Converted, Lost
    """
    if new_status not in VALID_STATUSES:
        print(f"[ERROR] Invalid status. Choose from: {VALID_STATUSES}")
        return False

    df = get_leads()
    if df.empty:
        print("[ERROR] No leads found.")
        return False

    mask = df["id"] == lead_id
    if not mask.any():
        print(f"[ERROR] Lead ID {lead_id} not found.")
        return False

    old_status = df.loc[mask, "status"].values[0]
    df.loc[mask, "status"] = new_status
    df.to_csv(LEADS_FILE, index=False)

    logger.info(
        f"Lead {lead_id} status changed: {old_status} -> {new_status}"
    )
    print(f"[OK] Lead {lead_id}: {old_status} -> {new_status}")

    # Auto-convert if status is Converted
    if new_status == "Converted":
        convert_lead_to_client(lead_id)

    return True


def convert_lead_to_client(lead_id):
    """Convert a lead to a client entry in clients.csv."""
    init_clients_file()
    leads_df = get_leads()
    clients_df = get_clients()

    lead = leads_df[leads_df["id"] == lead_id]
    if lead.empty:
        print(f"[ERROR] Lead {lead_id} not found.")
        return False

    lead = lead.iloc[0]

    # Check if already a client
    if not clients_df.empty and lead["email"] in clients_df["email"].values:
        print(f"[!] {lead['company']} is already a client.")
        return False

    # Get next client ID
    next_id = 1 if clients_df.empty else int(clients_df["id"].max()) + 1

    client = {
        "id": next_id,
        "company": lead["company"],
        "email": lead["email"],
        "phone": lead.get("phone", ""),
        "website": lead.get("website", ""),
        "converted_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "project_status": "Pending",
        "project_name": "",
        "deadline": "",
        "notes": "",
    }

    new_df = pd.concat(
        [clients_df, pd.DataFrame([client])], ignore_index=True
    )
    new_df.to_csv(CLIENTS_FILE, index=False)

    logger.info(f"Lead {lead_id} ({lead['company']}) converted to client")
    print(f"[OK] {lead['company']} added to clients!")
    return True


def mark_replied(lead_id):
    """Mark a lead as having replied."""
    return update_lead_status(lead_id, "Replied")


def mark_lost(lead_id):
    """Mark a lead as lost."""
    return update_lead_status(lead_id, "Lost")


def get_lead_stats():
    """Get statistics about current leads."""
    df = get_leads()
    if df.empty:
        return {"total": 0}

    stats = {
        "total": len(df),
        "new": len(df[df["status"] == "New"]),
        "contacted": len(df[df["status"] == "Contacted"]),
        "replied": len(df[df["status"] == "Replied"]),
        "converted": len(df[df["status"] == "Converted"]),
        "lost": len(df[df["status"] == "Lost"]),
    }
    return stats


def view_leads_by_status(status=None):
    """View leads filtered by status."""
    df = get_leads()
    if df.empty:
        print("\n[!] No leads in database.")
        return

    if status and status in VALID_STATUSES:
        df = df[df["status"] == status]
        if df.empty:
            print(f"\n[!] No leads with status '{status}'.")
            return

    print(f"\nLeads ({len(df)} total):")
    print("-" * 90)
    print(df.to_string(index=False))


def run_crm():
    """Interactive CLI for CRM."""
    print("\n" + "=" * 50)
    print("  OutreachPilot | CRM - Lead Manager")
    print("=" * 50)
    print("\n[1] View all leads")
    print("[2] View leads by status")
    print("[3] Update lead status")
    print("[4] Mark lead as Replied")
    print("[5] Convert lead to Client")
    print("[6] Mark lead as Lost")
    print("[7] View all clients")
    print("[8] Lead statistics")
    print("[9] Back to main menu")

    choice = input("\nSelect option: ").strip()

    if choice == "1":
        view_leads_by_status()

    elif choice == "2":
        print(f"\nAvailable statuses: {VALID_STATUSES}")
        status = input("Enter status: ").strip()
        view_leads_by_status(status)

    elif choice == "3":
        lead_id = input("Enter lead ID: ").strip()
        if lead_id.isdigit():
            print(f"\nStatuses: {VALID_STATUSES}")
            new_status = input("New status: ").strip()
            update_lead_status(int(lead_id), new_status)
        else:
            print("[ERROR] Invalid lead ID.")

    elif choice == "4":
        lead_id = input("Enter lead ID: ").strip()
        if lead_id.isdigit():
            mark_replied(int(lead_id))
        else:
            print("[ERROR] Invalid lead ID.")

    elif choice == "5":
        lead_id = input("Enter lead ID to convert: ").strip()
        if lead_id.isdigit():
            update_lead_status(int(lead_id), "Converted")
        else:
            print("[ERROR] Invalid lead ID.")

    elif choice == "6":
        lead_id = input("Enter lead ID: ").strip()
        if lead_id.isdigit():
            mark_lost(int(lead_id))
        else:
            print("[ERROR] Invalid lead ID.")

    elif choice == "7":
        clients_df = get_clients()
        if clients_df.empty:
            print("\n[!] No clients yet.")
        else:
            print(f"\nClients ({len(clients_df)} total):")
            print("-" * 90)
            print(clients_df.to_string(index=False))

    elif choice == "8":
        stats = get_lead_stats()
        print("\n" + "=" * 40)
        print("  Lead Statistics")
        print("=" * 40)
        for key, val in stats.items():
            print(f"  {key.capitalize():>12}: {val}")
        print("=" * 40)

    elif choice == "9":
        return


if __name__ == "__main__":
    run_crm()
