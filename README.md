# GunBazaar AI — Business Automation Assistant

**Codenixia Round-1 Practical Assessment (AI / LLM / Automation Internship Program)**

GunBazaar AI is a Streamlit business assistant for a recreational 6mm Airsoft marketplace and academy. It combines a Gemini chatbot grounded in the product catalog, training programs, and events; a validated lead form; SQLite storage; email automation; and an admin-key-protected lead dashboard.

---

## 1. Mandatory Assessment Modules Coverage

| Module                     | Implementation                                                                                                                                                                           | Files                                        |
| :------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------- |
| **AI Assistant / Chatbot** | Conversation-first Gemini chat panel grounded in the product catalog, programs, and events; retries with `gemini-3.5-flash-lite` and labels catalog fallback responses.                  | `assistant.py`, `app.py`                     |
| **Lead Capture System**    | Validated form for name, email, phone, interest, event, and message; event registrations require a selected event.                                                                       | `app.py`, `storage.py`                       |
| **Data Storage**           | Parameterized SQLite by default; PostgreSQL is optional via `DATABASE_URL`. Both use `leads` and `automation_logs` tables, plus CSV export.                                            | `storage.py`                                 |
| **Automation Workflow**    | On form submission, saves the lead, sends an admin notification and customer confirmation via configured SMTP (or Gmail OAuth when SMTP is unavailable), and logs each delivery outcome. | `automation.py`                              |
| **Dashboard / Admin View** | Admin-key-protected lead inbox, CSV export, automation logs, and lead count.                                                                                                             | `app.py`, `storage.py`                       |
| **Deployment**             | Cloud-ready `requirements.txt`, `st.secrets` configuration, `.gitignore`, and zero local-only dependencies for Streamlit Community Cloud.                                                | `requirements.txt`, `.streamlit/config.toml` |

---

## 2. Technology Stack

| Area                         | Technology                                                                                       |
| :--------------------------- | :----------------------------------------------------------------------------------------------- |
| **Language**                 | Python 3.11+                                                                                     |
| **Frontend / App Framework** | Streamlit (`st.form`, `st.container(key=...)`, `st.chat_message`, glassmorphic CSS)              |
| **AI / LLM Integration**     | Google Gemini REST API (`gemini-3.5-flash-lite`) with catalog grounding and fallback model retry |
| **Data & Catalog**           | Pandas + `guns.csv` (deterministic INR category pricing)                                         |
| **Data Storage**             | SQLite locally; managed PostgreSQL when `DATABASE_URL` is configured                             |
| **Email Automation**         | SMTP with STARTTLS/SSL; Gmail REST API + OAuth 2.0 refresh token remains supported as fallback   |
| **Hosting**                  | Streamlit Community Cloud                                                                        |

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
   APP -->|"Validate & Sanitize"| DB["storage.py (SQLite locally / PostgreSQL via DATABASE_URL)"]
      DB -->|"Saved lead and selected event"| AUTO["automation.py (SMTP-first)"]
      AUTO -->|"Admin notification + customer confirmation"| MAIL["SMTP or Gmail OAuth"]
      AUTO -->|"Log delivery status"| DB
      DB -->|"Admin-only leads and activity"| APP
```

---

## 4. Features & Usage Guidance

1. **Hero & Live KPI Cards:** Displays live counts for `Total Guns` (from `guns.csv`), `Upcoming Events`, and `Training Programs`. The lead count is only shown after admin authentication.
2. **Featured Airsoft Products (`guns.csv`):** Search by model/manufacturer or filter by category (`Pistol`, `SMG`, `Shotgun`, `Assault Rifle`, `Sniper Rifle`, `LMG`). Click **Inquire** on any card to pre-fill the Lead Form.
3. **Training Programs & Upcoming Events:** Browse training tracks (`Beginner Training`, `Tactical Training`, `Safety Workshop`, `Competitive Masterclass`) and events (`Airsoft Tournament`, `Team Deathmatch`, `Capture The Flag`, `Weekend Meetup`) with date, location, and INR fee. Each event has a registration action that preselects it in the form.
4. **AI Chatbot:** Use the conversation panel to ask about products, training, or events. Gemini responses are grounded in the current catalog; requests to order or register prefill the form and provide a direct handoff link.
5. **Lead Form & Email Automation:** Submit name, email, phone, interest, event, and message. Leads are stored in the configured database; each submission emails the admin and sends a confirmation to that submitter when mail credentials are configured. Delivery is logged. Event registrations require a specific event, included in the admin inbox and both emails.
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

1. No database setup is required for a final test. Leave `DATABASE_URL` unset and the app uses SQLite.
2. Push this repository to GitHub (`.gitignore` excludes `.streamlit/secrets.toml`, `.env`, and local database files). Verify with `git status` that no credentials or database are staged.
3. Go to [share.streamlit.io](https://share.streamlit.io/), select your repository, branch, and `app.py` as the main file.
4. Open **App settings → Secrets** and add the Gemini, admin, and email settings from Section 5. Streamlit Cloud does not receive your local `.env`; configure `GEMINI_API_KEY` there to enable Gemini.
5. Click **Deploy**. The app creates its tables in SQLite automatically. SQLite is sufficient for a final test, but Streamlit Cloud's local files may not survive app restarts; use persistent storage only if you later need durable leads.

### Security Notes

- The lead inbox, logs, CSV export, and lead count are hidden until the admin key is entered. Set a long, unique `ADMIN_ACCESS_KEY` before deployment.
- Keep `.env`, Streamlit secrets, OAuth refresh tokens, SMTP credentials, and `data/gunbazaar.db` out of Git. Rotate any credential that has ever been committed or shared.
- SQLite queries are parameterized, lead fields are validated, and local database directory/file permissions are restricted on POSIX systems. The SQLite file itself is not encrypted; use managed encrypted storage for production or sensitive data.

---

## 7. 5–7 Minute Demo Video Walkthrough Guide

1. **0:00–1:00 — Problem & Architecture:** Introduce GunBazaar AI and walk through `architecture_diagram.png`.
2. **1:00–2:30 — Catalog:** Search products, then review training programs and events.
3. **2:30–4:00 — Chat and Handoff:** Ask a product or event question, request a named event registration, and show the prefilled form link.
4. **4:00–5:30 — Lead Automation:** Submit a test inquiry, then inspect its database record and email delivery logs in the admin dashboard.
5. **5:30–6:30 — Security:** Review parameterized SQLite queries, admin access control, and secret exclusions in `.gitignore`.
