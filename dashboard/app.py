"""
Analytics Dashboard Module (Flask)
- Shows: Total leads, Emails sent, WhatsApp sent, Replies, Conversions, Active projects
- Clean, responsive UI
- Real-time data from CSV files
- Weekly report generation
"""

import os
import sys
import logging
from datetime import datetime, timedelta

import pandas as pd
from flask import Flask, render_template, jsonify, request, send_file
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

DATA_DIR = os.path.join(BASE_DIR, "data")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
LEADS_FILE = os.path.join(DATA_DIR, "leads.csv")
CLIENTS_FILE = os.path.join(DATA_DIR, "clients.csv")
LOGS_FILE = os.path.join(DATA_DIR, "logs.csv")

os.makedirs(REPORTS_DIR, exist_ok=True)

logging.basicConfig(
    filename=os.path.join(BASE_DIR, "logs", "dashboard.log"),
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

app = Flask(
    __name__,
    template_folder=os.path.join(os.path.dirname(__file__), "templates"),
    static_folder=os.path.join(os.path.dirname(__file__), "static"),
)


def safe_read_csv(filepath, default_cols=None):
    """Safely read a CSV file, return empty DataFrame if not found."""
    try:
        if os.path.exists(filepath):
            return pd.read_csv(filepath)
    except Exception as e:
        logger.error(f"Error reading {filepath}: {e}")
    if default_cols:
        return pd.DataFrame(columns=default_cols)
    return pd.DataFrame()


def get_dashboard_stats():
    """Gather all statistics for the dashboard."""
    leads_df = safe_read_csv(LEADS_FILE)
    clients_df = safe_read_csv(CLIENTS_FILE)
    logs_df = safe_read_csv(LOGS_FILE)

    # Lead stats
    total_leads = len(leads_df)
    new_leads = len(leads_df[leads_df["status"] == "New"]) if not leads_df.empty else 0
    contacted = len(leads_df[leads_df["status"] == "Contacted"]) if not leads_df.empty else 0
    replied = len(leads_df[leads_df["status"] == "Replied"]) if not leads_df.empty else 0
    converted = len(leads_df[leads_df["status"] == "Converted"]) if not leads_df.empty else 0
    lost = len(leads_df[leads_df["status"] == "Lost"]) if not leads_df.empty else 0

    # Outreach stats
    emails_sent = 0
    whatsapp_sent = 0
    if not logs_df.empty:
        sent_logs = logs_df[logs_df["status"] == "sent"]
        emails_sent = len(sent_logs[sent_logs["channel"] == "email"])
        whatsapp_sent = len(sent_logs[sent_logs["channel"] == "whatsapp"])

    # Project stats
    total_clients = len(clients_df)
    active_projects = 0
    delivered = 0
    pending_projects = 0
    if not clients_df.empty:
        active_projects = len(clients_df[clients_df["project_status"] == "In Progress"])
        delivered = len(clients_df[clients_df["project_status"] == "Delivered"])
        pending_projects = len(clients_df[clients_df["project_status"] == "Pending"])

    # Conversion rate
    conversion_rate = 0
    if total_leads > 0:
        conversion_rate = round((converted / total_leads) * 100, 1)

    return {
        "total_leads": total_leads,
        "new_leads": new_leads,
        "contacted": contacted,
        "replied": replied,
        "converted": converted,
        "lost": lost,
        "emails_sent": emails_sent,
        "whatsapp_sent": whatsapp_sent,
        "total_outreach": emails_sent + whatsapp_sent,
        "total_clients": total_clients,
        "active_projects": active_projects,
        "delivered_projects": delivered,
        "pending_projects": pending_projects,
        "conversion_rate": conversion_rate,
    }


def generate_weekly_report():
    """Generate a weekly CSV report with performance metrics."""
    stats = get_dashboard_stats()
    leads_df = safe_read_csv(LEADS_FILE)
    logs_df = safe_read_csv(LOGS_FILE)
    clients_df = safe_read_csv(CLIENTS_FILE)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    report_file = os.path.join(REPORTS_DIR, f"report_{timestamp}.csv")

    # Summary report
    report_data = {
        "Metric": [
            "Total Leads",
            "New Leads",
            "Contacted",
            "Replied",
            "Converted",
            "Lost",
            "Emails Sent",
            "WhatsApp Sent",
            "Total Outreach",
            "Conversion Rate (%)",
            "Active Projects",
            "Delivered Projects",
            "Pending Projects",
        ],
        "Value": [
            stats["total_leads"],
            stats["new_leads"],
            stats["contacted"],
            stats["replied"],
            stats["converted"],
            stats["lost"],
            stats["emails_sent"],
            stats["whatsapp_sent"],
            stats["total_outreach"],
            stats["conversion_rate"],
            stats["active_projects"],
            stats["delivered_projects"],
            stats["pending_projects"],
        ],
    }

    report_df = pd.DataFrame(report_data)
    report_df.to_csv(report_file, index=False)

    logger.info(f"Weekly report generated: {report_file}")
    return report_file


@app.route("/")
def dashboard():
    """Main dashboard page."""
    stats = get_dashboard_stats()
    leads_df = safe_read_csv(LEADS_FILE)
    clients_df = safe_read_csv(CLIENTS_FILE)
    logs_df = safe_read_csv(LOGS_FILE)

    recent_leads = leads_df.tail(10).to_dict("records") if not leads_df.empty else []
    recent_logs = logs_df.tail(10).to_dict("records") if not logs_df.empty else []
    clients = clients_df.to_dict("records") if not clients_df.empty else []

    return render_template(
        "dashboard.html",
        stats=stats,
        recent_leads=recent_leads,
        recent_logs=recent_logs,
        clients=clients,
    )


@app.route("/api/stats")
def api_stats():
    """API endpoint for dashboard stats."""
    return jsonify(get_dashboard_stats())


@app.route("/api/leads")
def api_leads():
    """API endpoint for all leads."""
    df = safe_read_csv(LEADS_FILE)
    return jsonify(df.to_dict("records"))


@app.route("/api/clients")
def api_clients():
    """API endpoint for all clients."""
    df = safe_read_csv(CLIENTS_FILE)
    return jsonify(df.to_dict("records"))


@app.route("/api/logs")
def api_logs():
    """API endpoint for outreach logs."""
    df = safe_read_csv(LOGS_FILE)
    return jsonify(df.to_dict("records"))


@app.route("/api/report", methods=["POST"])
def api_generate_report():
    """Generate and download weekly report."""
    report_file = generate_weekly_report()
    return send_file(report_file, as_attachment=True)


@app.route("/report")
def download_report():
    """Generate and serve the weekly report."""
    report_file = generate_weekly_report()
    return send_file(report_file, as_attachment=True)


def run_dashboard():
    """Start the Flask dashboard."""
    host = os.getenv("DASHBOARD_HOST", "127.0.0.1")
    port = int(os.getenv("DASHBOARD_PORT", "5000"))
    debug = os.getenv("DASHBOARD_DEBUG", "True").lower() == "true"

    print("\n" + "=" * 50)
    print("  OutreachPilot | Analytics Dashboard")
    print("=" * 50)
    print(f"\n  Dashboard: http://{host}:{port}")
    print(f"  API Stats: http://{host}:{port}/api/stats")
    print(f"  Report:    http://{host}:{port}/report")
    print("\n  Press Ctrl+C to stop")
    print("=" * 50)

    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    run_dashboard()
