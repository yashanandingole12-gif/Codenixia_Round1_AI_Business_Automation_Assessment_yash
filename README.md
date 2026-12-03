# GunBazaar AI — Business Automation Assistant

**Codenixia Round-1 Practical Assessment (AI / LLM / Automation Internship Program)**

GunBazaar AI is a Streamlit business assistant for a recreational 6mm Airsoft marketplace and academy. It combines a Gemini chatbot grounded in the product catalog, training programs, and events; a validated lead form; SQLite storage; email automation; and an admin-key-protected lead dashboard.

---

## 1. Mandatory Assessment Modules Coverage

| Module                     | Implementation                                                                                                                                                                                                                                | Files                                        |
| :------------------------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------- |
| **AI Assistant / Chatbot** | Floating bottom-right glassmorphic AI drawer powered by Google Gemini (`gemini-flash-latest`) grounded in `guns.csv`, training programs, and events, with suggested prompts, typing indicator, Lead Form handoff nudge, and offline fallback. | `assistant.py`, `app.py`                     |
| **Lead Capture System**    | Validated & HTML-sanitized form (`Name`, `Email`, `Phone`, `Interest Type`, `Message`) with one-click pre-fill from product cards.                                                                                                            | `app.py`, `storage.py`                       |
| **Data Storage**           | Parameterized SQLite persistence (`data/gunbazaar.db`) with `leads` and `automation_logs` tables, plus CSV export.                                                                                                                            | `storage.py`                                 |
| **Automation Workflow**    | On form submission, saves the lead, sends an admin notification and customer confirmation via configured SMTP (or Gmail OAuth when SMTP is unavailable), and logs each delivery outcome.                                                      | `automation.py`                              |
| **Dashboard / Admin View** | Admin-key-protected lead inbox, CSV export, automation logs, and lead count.                                                                                                                                                                  | `app.py`, `storage.py`                       |
| **Deployment**             | Cloud-ready `requirements.txt`, `st.secrets` configuration, `.gitignore`, and zero local-only dependencies for Streamlit Community Cloud.                                                                                                     | `requirements.txt`, `.streamlit/config.toml` |

---

## 2. Technology Stack

| Area                         | Technology                                                                                     |
| :--------------------------- | :--------------------------------------------------------------------------------------------- |
| **Language**                 | Python 3.11+                                                                                   |
| **Frontend / App Framework** | Streamlit (`st.form`, `st.container(key=...)`, `st.chat_message`, glassmorphic CSS)            |
| **AI / LLM Integration**     | Google Gemini REST API (`gemini-flash-latest`) with catalog RAG & fallback                     |
| **Data & Catalog**           | Pandas + `guns.csv` (deterministic INR category pricing)                                       |
| **Data Storage**             | SQLite (`data/gunbazaar.db`) with parameterized queries                                        |
| **Email Automation**         | SMTP with STARTTLS/SSL; Gmail REST API + OAuth 2.0 refresh token remains supported as fallback |
| **Hosting**                  | Streamlit Community Cloud                                                                      |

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
   DB -->|"Saved Lead Record"| AUTO["automation.py (SMTP-first)"]
   AUTO -->|"Admin Notification + Customer Confirmation"| MAIL["SMTP or Gmail OAuth"]
   AUTO -->|"Log SENT / CONFIG_PENDING / FAILED"| DB
   DB -->|"Admin-only Leads + Activity View"| APP
```

---

## 4. Features & Usage Guidance

1. **Hero & Live KPI Cards:** Displays live counts for `Total Guns` (from `guns.csv`), `Upcoming Events`, and `Training Programs`. The lead count is only shown after admin authentication.
2. **Featured Airsoft Products (`guns.csv`):** Search by model/manufacturer or filter by category (`Pistol`, `SMG`, `Shotgun`, `Assault Rifle`, `Sniper Rifle`, `LMG`). Click **Inquire** on any card to pre-fill the Lead Form.
3. **Training Programs & Upcoming Events:** Browse training tracks (`Beginner Training`, `Tactical Training`, `Safety Workshop`, `Competitive Masterclass`) and events (`Airsoft Tournament`, `Team Deathmatch`, `Capture The Flag`, `Weekend Meetup`) with date, location, and INR fee. Each event has a registration action that preselects it in the form.
4. **Floating Bottom-Right AI Chatbot:** Ask for product, training, or event information. Responses use Gemini, retry with `gemini-3.5-flash-lite` if needed, and disclose when a grounded catalog fallback is used.
5. **Lead Form & Email Automation:** Submit Name, Email, Phone, Interest Type, Event, and Message to save the lead and trigger notifications. Event registrations require a specific event, included in the admin inbox and both emails.
6. **Admin Dashboard:** Enter the configured admin access key to inspect leads, export CSV, and review email delivery logs.

---

## 5. Setup & Configuration

1. **Install dependencies:**

   ```bash
   python -m pip install -r requirements.txt
   ```

2. **Configure credentials:**
   For local development, copy `.env.example` to `.env` and set your values. `.env` is ignored by Git. Gemini and SMTP are read from environment variables. Alternatively, configure Streamlit secrets locally in `.streamlit/secrets.toml` or in **Streamlit Community Cloud → App Settings → Secrets**:

   ```toml
   GEMINI_API_KEY = "your_gemini_api_key_here"
   GEMINI_MODEL = "gemini-3.5-flash-lite"
   ADMIN_ACCESS_KEY = "use-a-long-random-admin-key"
   SMTP_HOST = "smtp.gmail.com"
   SMTP_PORT = "587"
   SMTP_USER = "your_sender@gmail.com"
   SMTP_PASS = "your_google_app_password"
   NOTIFY_EMAIL = "admin@example.com"

   [gmail]
   client_id = "your_google_oauth_client_id.apps.googleusercontent.com"
   client_secret = "your_google_oauth_client_secret"
   refresh_token = "your_google_oauth_refresh_token"
   token_uri = "https://oauth2.googleapis.com/token"
   sender_email = "your_sender@gmail.com"
   admin_email = "your_admin@gmail.com"
   ```

   SMTP is used when all five SMTP values are set; otherwise, the app attempts the Gmail OAuth configuration. Use a provider-issued app password or OAuth credentials, never your normal mailbox password.

3. **Run locally:**
   ```bash
   python -m streamlit run app.py
   ```

---

## 6. Deploying to Streamlit Community Cloud

1. Push this repository to GitHub (`.gitignore` excludes `.streamlit/secrets.toml`, `.env`, and local database files). Verify with `git status` that no credentials or database are staged.
2. Go to [share.streamlit.io](https://share.streamlit.io/), select your repository, branch, and `app.py` as the main file.
3. Open **Advanced Settings → Secrets** and paste the TOML block from Section 5.
4. Click **Deploy** and copy the public app URL for your Codenixia submission. Streamlit Community Cloud's local filesystem is not durable across all app lifecycle events; use a managed database for production lead retention.

### Security Notes

- The lead inbox, logs, CSV export, and lead count are hidden until the admin key is entered. Set a long, unique `ADMIN_ACCESS_KEY` before deployment.
- Keep `.env`, Streamlit secrets, OAuth refresh tokens, SMTP credentials, and `data/gunbazaar.db` out of Git. Rotate any credential that has ever been committed or shared.
- SQLite queries are parameterized, lead fields are validated, and local database directory/file permissions are restricted on POSIX systems. The SQLite file itself is not encrypted; use managed encrypted storage for production or sensitive data.

---

## 7. 5–7 Minute Demo Video Walkthrough Guide

1. **0:00–1:00 — Problem & Architecture:** Introduce GunBazaar AI, show the 6 mandatory Codenixia modules, and walk through `architecture_diagram.png`.
2. **1:00–2:30 — Homepage & Catalog (`guns.csv`):** Show the 4 glass stat cards, search/filter Featured Guns (deterministic INR pricing), Training Programs, and Events.
3. **2:30–4:00 — Floating Gemini AI Chatbot:** Open the bottom-right glass drawer, click suggested prompts (`Recommend a beginner gun`, `Upcoming events`), show typing indicator, and demonstrate the Lead Form handoff nudge.
4. **4:00–5:30 — Lead Form & Email Automation:** Submit a test inquiry, show the status confirmation, unlock the Admin Dashboard, and inspect the SQLite lead and delivery logs.
5. **5:30–6:30 — Code & Security Highlights:** Briefly walk through `storage.py` (parameterized SQLite + validation), `automation.py` (SMTP-first delivery with Gmail OAuth fallback), and `.gitignore` protecting secrets.
