# GunBazaar AI — Business Automation Assistant

**Codenixia Round-1 Practical Assessment (AI / LLM / Automation Internship Program)**

GunBazaar AI is a single-page, glassmorphic Streamlit web application for a recreational 6mm Airsoft marketplace and academy. It combines a floating Gemini AI chatbot grounded in live catalog/training/event data, a validated Lead & Registration form, SQLite storage, Gmail OAuth2 dual-email automation, and an inline Leads & Automation Activity view.

---

## 1. Mandatory Assessment Modules Coverage

| Module | Implementation | Files |
| :--- | :--- | :--- |
| **AI Assistant / Chatbot** | Floating bottom-right glassmorphic AI drawer powered by Google Gemini (`gemini-flash-latest`) grounded in `guns.csv`, training programs, and events, with suggested prompts, typing indicator, Lead Form handoff nudge, and offline fallback. | `assistant.py`, `app.py` |
| **Lead Capture System** | Validated & HTML-sanitized form (`Name`, `Email`, `Phone`, `Interest Type`, `Message`) with one-click pre-fill from product cards. | `app.py`, `storage.py` |
| **Data Storage** | Parameterized SQLite persistence (`data/gunbazaar.db`) with `leads` and `automation_logs` tables, plus CSV export. | `storage.py` |
| **Automation Workflow** | On form submission, logs `LEAD_SAVED`, refreshes Gmail OAuth2 access tokens cleanly in-memory (no local token files), and sends both an **Admin Notification** and a **Customer Confirmation** email with `SENT` / `CONFIG_PENDING` / `FAILED` logging. | `automation.py` |
| **Dashboard / Admin View** | Live homepage KPI stat cards (`Total Guns`, `Upcoming Events`, `Training Programs`, `Total Leads`) + collapsible `Recent Leads & Email Automation Activity` viewer. | `app.py`, `storage.py` |
| **Deployment** | Cloud-ready `requirements.txt`, `st.secrets` configuration, `.gitignore`, and zero local-only dependencies for Streamlit Community Cloud. | `requirements.txt`, `.streamlit/config.toml` |

---

## 2. Technology Stack

| Area | Technology |
| :--- | :--- |
| **Language** | Python 3.11+ |
| **Frontend / App Framework** | Streamlit (`st.form`, `st.container(key=...)`, `st.chat_message`, glassmorphic CSS) |
| **AI / LLM Integration** | Google Gemini REST API (`gemini-flash-latest`) with catalog RAG & fallback |
| **Data & Catalog** | Pandas + `guns.csv` (deterministic INR category pricing) |
| **Data Storage** | SQLite (`data/gunbazaar.db`) with parameterized queries |
| **Email Automation** | Gmail REST API (`messages/send`) + OAuth 2.0 `refresh_token` exchange |
| **Hosting** | Streamlit Community Cloud |

---

## 3. Project Architecture Diagram

> Also exported as a standalone image at [`architecture_diagram.png`](./architecture_diagram.png).

```mermaid
flowchart LR
    U["User (Browser)"] -->|"Floating Chat Drawer"| APP["app.py (Single Homepage Dashboard)"]
    U -->|"Lead & Registration Form"| APP
    APP -->|"Sanitized Prompt + History"| AI["assistant.py (Gemini REST + Fallback)"]
    CAT["catalog.py (guns.csv + Training + Events)"] --> AI
    CAT --> APP
    APP -->|"Validate & Sanitize"| DB["storage.py (SQLite: data/gunbazaar.db)"]
    DB -->|"Saved Lead Record"| AUTO["automation.py (Gmail OAuth2 Refresh)"]
    AUTO -->|"1. Refresh Access Token"| OAUTH["Google OAuth2 (token_uri)"]
    AUTO -->|"2. Admin Notification + Customer Confirmation"| GMAIL["Gmail REST API"]
    AUTO -->|"3. Log SENT / CONFIG_PENDING / FAILED"| DB
    DB -->|"Total Leads KPI + Activity View"| APP
```

---

## 4. Features & Usage Guidance

1. **Hero & Live KPI Cards:** Displays live counts for `Total Guns` (90 rows from `guns.csv`), `Upcoming Events` (4), `Training Programs` (4), and `Total Leads` (real-time from SQLite).
2. **Featured Airsoft Products (`guns.csv`):** Search by model/manufacturer or filter by category (`Pistol`, `SMG`, `Shotgun`, `Assault Rifle`, `Sniper Rifle`, `LMG`). Click **Inquire** on any card to pre-fill the Lead Form.
3. **Training Programs & Upcoming Events:** Browse training tracks (`Beginner Training`, `Tactical Training`, `Safety Workshop`, `Competitive Masterclass`) and events (`Airsoft Tournament`, `Team Deathmatch`, `Capture The Flag`, `Weekend Meetup`) with date, location, and INR fee.
4. **Floating Bottom-Right AI Chatbot:** Click **💬 Ask GunBazaar AI** in the bottom-right corner to test suggested prompts or ask custom questions. When inquiry/registration intent is detected, click **Complete the Lead Form ↓**.
5. **Lead Form & Gmail Automation:** Submit Name, Email, Phone, Interest Type, and Message to save the lead, increment `Total Leads`, and trigger dual Gmail OAuth emails.
6. **Recent Leads & Email Automation Activity:** Expand the panel below the Lead Form to inspect captured leads, export CSV, and audit Gmail automation logs.

---

## 5. Setup & Configuration

1. **Install dependencies:**
   ```bash
   python -m pip install -r requirements.txt
   ```

2. **Configure Streamlit Secrets:**
   Create `.streamlit/secrets.toml` locally (already in `.gitignore`) or paste into **Streamlit Community Cloud → App Settings → Secrets**:

   ```toml
   GEMINI_API_KEY = "your_gemini_api_key_here"
   GEMINI_MODEL = "gemini-flash-latest"

   [gmail]
   client_id = "your_google_oauth_client_id.apps.googleusercontent.com"
   client_secret = "your_google_oauth_client_secret"
   refresh_token = "your_google_oauth_refresh_token"
   token_uri = "https://oauth2.googleapis.com/token"
   sender_email = "your_sender@gmail.com"
   admin_email = "your_admin@gmail.com"
   ```

3. **Run locally:**
   ```bash
   python -m streamlit run app.py
   ```

---

## 6. Deploying to Streamlit Community Cloud

1. Push this repository to GitHub (`.gitignore` automatically excludes `.streamlit/secrets.toml`, `.env`, and `data/*.db`).
2. Go to [share.streamlit.io](https://share.streamlit.io/), select your repository, branch, and `app.py` as the main file.
3. Open **Advanced Settings → Secrets** and paste the TOML block from Section 5.
4. Click **Deploy** and copy the public app URL for your Codenixia submission.

---

## 7. 5–7 Minute Demo Video Walkthrough Guide

1. **0:00–1:00 — Problem & Architecture:** Introduce GunBazaar AI, show the 6 mandatory Codenixia modules, and walk through `architecture_diagram.png`.
2. **1:00–2:30 — Homepage & Catalog (`guns.csv`):** Show the 4 glass stat cards, search/filter Featured Guns (deterministic INR pricing), Training Programs, and Events.
3. **2:30–4:00 — Floating Gemini AI Chatbot:** Open the bottom-right glass drawer, click suggested prompts (`Recommend a beginner gun`, `Upcoming events`), show typing indicator, and demonstrate the Lead Form handoff nudge.
4. **4:00–5:30 — Lead Form & Gmail OAuth Automation:** Submit a real inquiry, show `Total Leads` incrementing immediately, show the status confirmation, and open `Recent Leads & Email Automation Activity` to inspect SQLite rows and automation logs.
5. **5:30–6:30 — Code & Security Highlights:** Briefly walk through `storage.py` (parameterized SQLite + validation), `automation.py` (OAuth refresh token flow via `st.secrets`), and `.gitignore` protecting secrets.
