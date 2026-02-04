"""
Delivery Tracking Module
- Creates client projects after conversion
- Tracks status: Pending / In Progress / Delivered
- Manages deadlines
- Stores project data in clients.csv
"""

import os
import logging
from datetime import datetime, timedelta

import pandas as pd
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
CLIENTS_FILE = os.path.join(DATA_DIR, "clients.csv")
LOG_DIR = os.path.join(BASE_DIR, "logs")

os.makedirs(LOG_DIR, exist_ok=True)
logging.basicConfig(
    filename=os.path.join(LOG_DIR, "delivery.log"),
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Valid project statuses
PROJECT_STATUSES = ["Pending", "In Progress", "Delivered"]


def get_clients():
    """Load clients data."""
    if not os.path.exists(CLIENTS_FILE):
        print("[ERROR] No clients file found. Convert some leads first.")
        return pd.DataFrame()
    return pd.read_csv(CLIENTS_FILE)


def create_project(client_id, project_name, deadline_days=30):
    """
    Create a project for a client.
    Sets project name, deadline, and status.
    """
    df = get_clients()
    if df.empty:
        return False

    mask = df["id"] == client_id
    if not mask.any():
        print(f"[ERROR] Client ID {client_id} not found.")
        return False

    deadline = (datetime.now() + timedelta(days=deadline_days)).strftime(
        "%Y-%m-%d"
    )

    df.loc[mask, "project_name"] = project_name
    df.loc[mask, "project_status"] = "Pending"
    df.loc[mask, "deadline"] = deadline

    df.to_csv(CLIENTS_FILE, index=False)

    client_name = df.loc[mask, "company"].values[0]
    logger.info(
        f"Project '{project_name}' created for {client_name} "
        f"(deadline: {deadline})"
    )
    print(f"\n[OK] Project created:")
    print(f"  Client: {client_name}")
    print(f"  Project: {project_name}")
    print(f"  Deadline: {deadline}")
    print(f"  Status: Pending")
    return True


def update_project_status(client_id, new_status):
    """Update the project status for a client."""
    if new_status not in PROJECT_STATUSES:
        print(f"[ERROR] Invalid status. Choose from: {PROJECT_STATUSES}")
        return False

    df = get_clients()
    if df.empty:
        return False

    mask = df["id"] == client_id
    if not mask.any():
        print(f"[ERROR] Client ID {client_id} not found.")
        return False

    old_status = df.loc[mask, "project_status"].values[0]
    df.loc[mask, "project_status"] = new_status
    df.to_csv(CLIENTS_FILE, index=False)

    client_name = df.loc[mask, "company"].values[0]
    logger.info(
        f"Project for {client_name}: {old_status} -> {new_status}"
    )
    print(f"[OK] {client_name}: {old_status} -> {new_status}")
    return True


def update_deadline(client_id, new_deadline):
    """Update the project deadline for a client."""
    df = get_clients()
    if df.empty:
        return False

    mask = df["id"] == client_id
    if not mask.any():
        print(f"[ERROR] Client ID {client_id} not found.")
        return False

    # Validate date format
    try:
        datetime.strptime(new_deadline, "%Y-%m-%d")
    except ValueError:
        print("[ERROR] Invalid date format. Use YYYY-MM-DD.")
        return False

    df.loc[mask, "deadline"] = new_deadline
    df.to_csv(CLIENTS_FILE, index=False)

    client_name = df.loc[mask, "company"].values[0]
    logger.info(f"Deadline updated for {client_name}: {new_deadline}")
    print(f"[OK] Deadline for {client_name} updated to {new_deadline}")
    return True


def add_notes(client_id, note):
    """Add notes to a client project."""
    df = get_clients()
    if df.empty:
        return False

    mask = df["id"] == client_id
    if not mask.any():
        print(f"[ERROR] Client ID {client_id} not found.")
        return False

    existing_notes = str(df.loc[mask, "notes"].values[0])
    if existing_notes == "nan":
        existing_notes = ""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    new_notes = f"{existing_notes}[{timestamp}] {note}\n"
    df.loc[mask, "notes"] = new_notes
    df.to_csv(CLIENTS_FILE, index=False)

    print(f"[OK] Note added.")
    return True


def get_overdue_projects():
    """Get projects that are past their deadline."""
    df = get_clients()
    if df.empty:
        return pd.DataFrame()

    today = datetime.now().strftime("%Y-%m-%d")
    overdue = df[
        (df["deadline"].notna())
        & (df["deadline"] != "")
        & (df["deadline"] < today)
        & (df["project_status"] != "Delivered")
    ]
    return overdue


def get_project_stats():
    """Get delivery statistics."""
    df = get_clients()
    if df.empty:
        return {"total_clients": 0}

    stats = {
        "total_clients": len(df),
        "pending": len(df[df["project_status"] == "Pending"]),
        "in_progress": len(df[df["project_status"] == "In Progress"]),
        "delivered": len(df[df["project_status"] == "Delivered"]),
        "overdue": len(get_overdue_projects()),
    }
    return stats


def run_delivery_tracker():
    """Interactive CLI for delivery tracking."""
    print("\n" + "=" * 50)
    print("  OutreachPilot | Delivery Tracker")
    print("=" * 50)
    print("\n[1] View all projects")
    print("[2] Create new project")
    print("[3] Update project status")
    print("[4] Update deadline")
    print("[5] Add project notes")
    print("[6] View overdue projects")
    print("[7] Project statistics")
    print("[8] Back to main menu")

    choice = input("\nSelect option: ").strip()

    if choice == "1":
        df = get_clients()
        if df.empty:
            print("\n[!] No clients/projects yet.")
        else:
            print(f"\nProjects ({len(df)} total):")
            print("-" * 100)
            display_cols = [
                "id", "company", "project_name", "project_status",
                "deadline", "notes",
            ]
            available = [c for c in display_cols if c in df.columns]
            print(df[available].to_string(index=False))

    elif choice == "2":
        client_id = input("Client ID: ").strip()
        if not client_id.isdigit():
            print("[ERROR] Invalid client ID.")
            return
        project_name = input("Project name: ").strip()
        deadline_input = input("Deadline in days (default 30): ").strip()
        deadline_days = int(deadline_input) if deadline_input.isdigit() else 30
        create_project(int(client_id), project_name, deadline_days)

    elif choice == "3":
        client_id = input("Client ID: ").strip()
        if not client_id.isdigit():
            print("[ERROR] Invalid client ID.")
            return
        print(f"\nStatuses: {PROJECT_STATUSES}")
        new_status = input("New status: ").strip()
        update_project_status(int(client_id), new_status)

    elif choice == "4":
        client_id = input("Client ID: ").strip()
        if not client_id.isdigit():
            print("[ERROR] Invalid client ID.")
            return
        new_deadline = input("New deadline (YYYY-MM-DD): ").strip()
        update_deadline(int(client_id), new_deadline)

    elif choice == "5":
        client_id = input("Client ID: ").strip()
        if not client_id.isdigit():
            print("[ERROR] Invalid client ID.")
            return
        note = input("Note: ").strip()
        add_notes(int(client_id), note)

    elif choice == "6":
        overdue = get_overdue_projects()
        if overdue.empty:
            print("\n[OK] No overdue projects!")
        else:
            print(f"\n[!] Overdue projects ({len(overdue)}):")
            print("-" * 80)
            print(overdue[["id", "company", "project_name", "deadline"]].to_string(index=False))

    elif choice == "7":
        stats = get_project_stats()
        print("\n" + "=" * 40)
        print("  Delivery Statistics")
        print("=" * 40)
        for key, val in stats.items():
            label = key.replace("_", " ").capitalize()
            print(f"  {label:>15}: {val}")
        print("=" * 40)

    elif choice == "8":
        return


if __name__ == "__main__":
    run_delivery_tracker()
