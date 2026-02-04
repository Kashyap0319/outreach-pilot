# OutreachPilot

**End-to-End Outreach Automation System**

A modular Python-based automation tool built for agencies and businesses that handle client outreach at scale. It covers the entire pipeline — from scraping leads to sending personalized emails & WhatsApp messages, automated follow-ups, CRM tracking, project delivery management, and performance analytics via a live dashboard.

![Python](https://img.shields.io/badge/Python-3.8+-blue?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0-green?logo=flask&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## What It Does

Most agencies manage outreach manually — spreadsheets, copy-paste emails, no follow-up tracking. OutreachPilot automates this entire workflow:

```
Scrape Leads → Store & Deduplicate → Send Email/WhatsApp → Auto Follow-Up
     → Track Replies → Convert to Client → Track Delivery → Generate Reports
```

---

## Features

### 1. Lead Collection (`scraper/`)
- Scrapes **company name, email, phone, website** from any URL using BeautifulSoup
- Supports **bulk CSV import** with automatic deduplication
- Extracts data from `mailto:` links, `tel:` links, and page content

### 2. Email Outreach (`outreach/email_sender.py`)
- Sends personalized emails via **SMTP** (works with Gmail, Outlook, etc.)
- Pre-built templates with `{{name}}` and `{{company}}` placeholders
- Intro email + 2 follow-up templates included
- All activity logged to `data/logs.csv`

### 3. WhatsApp Outreach (`outreach/whatsapp_sender.py`)
- Integrates with **Meta WhatsApp Cloud API** or **Twilio**
- Same template system as email — personalized bulk messaging
- Configurable via `.env` (switch providers with one variable)

### 4. Automated Follow-Ups (`scheduler/`)
- Auto-sends **follow-up #1 after 3 days**, **follow-up #2 after 7 days**
- Skips leads who already replied
- Can run as a **daily scheduled job** (10:00 AM default) or triggered manually

### 5. CRM System (`crm/`)
- Full lead lifecycle management:
  ```
  New → Contacted → Replied → Converted → Client
                            ↘ Lost
  ```
- Auto-updates status after outreach
- Converts leads to clients automatically on status change
- All client data stored in `data/clients.csv`

### 6. Delivery Tracking (`delivery/`)
- Create projects for converted clients
- Track status: **Pending → In Progress → Delivered**
- Deadline management with overdue detection
- Add timestamped notes to each project

### 7. Analytics Dashboard (`dashboard/`)
- **Flask-powered web UI** at `http://127.0.0.1:5000`
- Real-time stats: leads, emails sent, WhatsApp sent, replies, conversions
- Visual **lead pipeline** (New → Contacted → Replied → Converted)
- Recent leads table, activity log, client projects view
- Auto-refreshes every 30 seconds

### 8. Reporting
- Generate **weekly CSV reports** with all performance metrics
- Download directly from dashboard or via CLI
- Tracks conversion rates, outreach volume, project status

---

## Project Structure

```
outreach-pilot/
├── scraper/
│   └── scrape_leads.py          # Web scraping & CSV import
├── outreach/
│   ├── email_sender.py          # SMTP email automation
│   └── whatsapp_sender.py       # WhatsApp Cloud API / Twilio
├── crm/
│   └── lead_manager.py          # Lead lifecycle & CRM
├── scheduler/
│   └── followups.py             # Auto follow-up engine
├── delivery/
│   └── project_tracker.py       # Client project tracking
├── dashboard/
│   ├── app.py                   # Flask web dashboard + API
│   └── templates/
│       └── dashboard.html       # Dashboard UI (dark theme)
├── data/
│   ├── leads.csv                # Lead database
│   ├── clients.csv              # Client database
│   └── logs.csv                 # Outreach activity logs
├── reports/                     # Generated CSV reports
├── logs/                        # Application logs
├── main.py                      # Unified CLI entry point
├── .env.example                 # Environment config template
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Quick Start

### 1. Clone the repo

```bash
git clone https://github.com/YOUR_USERNAME/outreach-pilot.git
cd outreach-pilot
```

### 2. Setup environment

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac

pip install -r requirements.txt
```

### 3. Configure credentials

```bash
cp .env.example .env
```

Edit `.env` with your actual credentials:

| Variable | What It Is |
|----------|-----------|
| `SMTP_USER` | Your Gmail address |
| `SMTP_PASSWORD` | Gmail App Password ([how to get](https://support.google.com/accounts/answer/185833)) |
| `WHATSAPP_PHONE_ID` | From Meta Business Suite |
| `WHATSAPP_TOKEN` | Meta Developer access token |
| `FROM_NAME` | Your agency/business name |

### 4. Run

```bash
python main.py              # Interactive menu
python main.py dashboard    # Launch web dashboard
```

All available commands:

| Command | Description |
|---------|-------------|
| `python main.py` | Interactive menu with all modules |
| `python main.py scrape` | Scrape leads from URLs or import CSV |
| `python main.py email` | Send email outreach |
| `python main.py whatsapp` | Send WhatsApp outreach |
| `python main.py crm` | Manage leads & clients |
| `python main.py followup` | Run or schedule follow-ups |
| `python main.py delivery` | Track client projects |
| `python main.py dashboard` | Web dashboard at localhost:5000 |
| `python main.py report` | Generate CSV report |

---

## Tech Stack

| Technology | Purpose |
|-----------|---------|
| Python 3.8+ | Core language |
| BeautifulSoup4 | Web scraping |
| Pandas | Data processing & CSV handling |
| Flask | Web dashboard & REST API |
| SMTP (smtplib) | Email automation |
| WhatsApp Cloud API | WhatsApp messaging |
| Twilio API | WhatsApp (alternative provider) |
| Schedule | Job scheduling for follow-ups |
| python-dotenv | Environment variable management |

---

## Dashboard API

The Flask dashboard exposes REST endpoints:

| Endpoint | Method | Response |
|----------|--------|----------|
| `/` | GET | Dashboard HTML |
| `/api/stats` | GET | JSON — all metrics |
| `/api/leads` | GET | JSON — all leads |
| `/api/clients` | GET | JSON — all clients |
| `/api/logs` | GET | JSON — outreach logs |
| `/report` | GET | Download CSV report |

---

## How the Pipeline Works

```
┌─────────────┐     ┌──────────────┐     ┌─────────────────┐
│  Scrape /    │────→│  Send Email  │────→│  Auto Follow-Up │
│  Import CSV  │     │  + WhatsApp  │     │  Day 3 & Day 7  │
└─────────────┘     └──────────────┘     └─────────────────┘
                           │                       │
                           ▼                       ▼
                    ┌──────────────┐     ┌─────────────────┐
                    │  CRM: Track  │────→│  Convert to     │
                    │  Lead Status │     │  Client Project  │
                    └──────────────┘     └─────────────────┘
                                                  │
                                                  ▼
                                         ┌─────────────────┐
                                         │  Track Delivery  │
                                         │  + Generate      │
                                         │  Reports         │
                                         └─────────────────┘
```

---

## License

MIT
