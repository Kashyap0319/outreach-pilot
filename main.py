"""
OutreachPilot: End-to-End Outreach Automation System
====================================================
Main entry point - unified CLI for all modules.

Usage:
    python main.py           - Interactive menu
    python main.py scrape    - Run lead scraper
    python main.py email     - Run email outreach
    python main.py whatsapp  - Run WhatsApp outreach
    python main.py crm       - Run CRM manager
    python main.py followup  - Run follow-up scheduler
    python main.py delivery  - Run delivery tracker
    python main.py dashboard - Launch web dashboard
    python main.py report    - Generate weekly report
"""

import os
import sys

# Ensure project root is in path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from dotenv import load_dotenv
load_dotenv(os.path.join(BASE_DIR, ".env"))


BANNER = """
=====================================================
     OutreachPilot
     End-to-End Outreach Automation System
=====================================================
"""


def main_menu():
    """Display the main interactive menu."""
    while True:
        print(BANNER)
        print("  [1] Lead Scraper       - Scrape / Import leads")
        print("  [2] Email Outreach     - Send personalized emails")
        print("  [3] WhatsApp Outreach  - Send WhatsApp messages")
        print("  [4] CRM Manager        - Manage lead lifecycle")
        print("  [5] Follow-Up Scheduler- Auto follow-ups")
        print("  [6] Delivery Tracker   - Track client projects")
        print("  [7] Dashboard          - Launch analytics UI")
        print("  [8] Generate Report    - Weekly CSV report")
        print("  [0] Exit")
        print("=" * 53)

        choice = input("\n  Select module: ").strip()

        if choice == "1":
            from scraper.scrape_leads import run_scraper
            run_scraper()
        elif choice == "2":
            from outreach.email_sender import run_email_outreach
            run_email_outreach()
        elif choice == "3":
            from outreach.whatsapp_sender import run_whatsapp_outreach
            run_whatsapp_outreach()
        elif choice == "4":
            from crm.lead_manager import run_crm
            run_crm()
        elif choice == "5":
            from scheduler.followups import run_scheduler_menu
            run_scheduler_menu()
        elif choice == "6":
            from delivery.project_tracker import run_delivery_tracker
            run_delivery_tracker()
        elif choice == "7":
            from dashboard.app import run_dashboard
            run_dashboard()
        elif choice == "8":
            from dashboard.app import generate_weekly_report
            report = generate_weekly_report()
            print(f"\n[OK] Report saved to: {report}")
        elif choice == "0":
            print("\nGoodbye!\n")
            sys.exit(0)
        else:
            print("\n[!] Invalid option. Try again.")


def main():
    """Handle CLI arguments or launch interactive menu."""
    if len(sys.argv) > 1:
        cmd = sys.argv[1].lower()

        if cmd == "scrape":
            from scraper.scrape_leads import run_scraper
            run_scraper()
        elif cmd == "email":
            from outreach.email_sender import run_email_outreach
            run_email_outreach()
        elif cmd == "whatsapp":
            from outreach.whatsapp_sender import run_whatsapp_outreach
            run_whatsapp_outreach()
        elif cmd == "crm":
            from crm.lead_manager import run_crm
            run_crm()
        elif cmd in ("followup", "scheduler"):
            from scheduler.followups import run_scheduler_menu
            run_scheduler_menu()
        elif cmd == "delivery":
            from delivery.project_tracker import run_delivery_tracker
            run_delivery_tracker()
        elif cmd == "dashboard":
            from dashboard.app import run_dashboard
            run_dashboard()
        elif cmd == "report":
            from dashboard.app import generate_weekly_report
            report = generate_weekly_report()
            print(f"\n[OK] Report saved to: {report}")
        else:
            print(f"[ERROR] Unknown command: {cmd}")
            print(__doc__)
    else:
        main_menu()


if __name__ == "__main__":
    main()
