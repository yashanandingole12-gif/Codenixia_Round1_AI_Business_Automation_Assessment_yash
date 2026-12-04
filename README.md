# GunBazaar AI

GunBazaar AI is a Streamlit assistant for a recreational Airsoft marketplace and academy. Visitors can browse products, training programs, and events; ask questions through a Gemini-powered chat assistant; and submit an inquiry or registration. The app stores leads, sends configured email notifications, and provides an admin dashboard for reviewing activity.

## Live hosted link: 
https://gunbazzar.streamlit.app/

## Architecture

```mermaid
flowchart LR
    visitor[Visitor] --> app[Streamlit app<br/>app.py]
    app --> chat[Primary chatbot<br/>assistant.py]
    app --> catalog[Catalog<br/>catalog.py + guns.csv]
    catalog --> chat
    chat --> gemini[Gemini API]
    app --> storage[Lead storage<br/>storage.py]
    storage --> database[(SQLite by default)]
    storage --> automation[Email automation<br/>automation.py]
    automation --> mail[SMTP or Gmail]
    storage --> admin[Admin dashboard]
```

### Request Flow

1. `app.py` renders the primary chat, catalog, event and training pages, lead form, and admin dashboard.
2. `catalog.py` loads and enriches product data from `guns.csv`, and provides the training and event listings.
3. `assistant.py` sends the user prompt and relevant catalog context to the Gemini REST API. If Gemini is not configured or unavailable, the assistant uses a catalog-grounded fallback response.
4. `storage.py` validates and sanitizes lead fields, initializes the database tables, and stores leads and automation logs. SQLite is used by default; PostgreSQL is optional through `DATABASE_URL`.
5. `automation.py` sends an admin notification and a confirmation to the person submitting the form. It uses SMTP when configured, otherwise it can use Gmail OAuth, and records each delivery result.

## Repository Layout

```text
.
├── app.py                   Streamlit application and page workflows
├── assistant.py             Gemini integration and grounded fallback responses
├── automation.py            SMTP and Gmail OAuth email delivery
├── catalog.py               Product, training, and event data helpers
├── storage.py               Validation and database access
├── guns.csv                 Product catalog source
├── requirements.txt         Python dependencies
├── .env.example             Local configuration template
├── .streamlit/config.toml   Streamlit theme and client settings
└── data/                    Runtime SQLite database directory
```

## Tools and Libraries

| Tool or library              | Purpose                                          |
| ---------------------------- | ------------------------------------------------ |
| Python 3.11+                 | Application runtime                              |
| Streamlit                    | Web interface, forms, chat, and admin dashboard  |
| Google Gemini REST API       | AI responses grounded in the app's catalog       |
| Pandas                       | Loading and transforming product catalog data    |
| SQLAlchemy                   | Database engine and parameterized queries        |
| SQLite                       | Default local and test database                  |
| PostgreSQL                   | Optional database configured with `DATABASE_URL` |
| Requests                     | Gemini and Gmail API HTTP requests               |
| python-dotenv                | Loading local `.env` configuration               |
| Python `smtplib` and `email` | SMTP email delivery                              |
| Streamlit Community Cloud    | Optional hosting platform                        |

Dependencies are listed in [`requirements.txt`](requirements.txt).

## Main Workflows

- **Browse:** Search and filter the product catalog, or review training programs and upcoming events.
- **Ask:** Use the chat assistant for product, training, and event questions. Requests to register or follow up can prefill the lead form.
- **Submit a lead:** Provide contact details and an inquiry or registration. The app validates the form, stores the lead, and sends an admin email and customer confirmation when email delivery is configured.
- **Review leads:** Unlock the admin dashboard with `ADMIN_ACCESS_KEY` to view submissions, export them to CSV, and inspect email delivery logs.

## Local Setup

Requirements: Python 3.11 or newer.

```bash
python -m venv .venv
```

Activate the virtual environment, then install dependencies and start the app:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Copy `.env.example` to `.env` and configure the values needed for your test. The app uses SQLite automatically unless `DATABASE_URL` is set.

## Configuration

The app reads secrets from Streamlit secrets or environment variables. For local work, use the ignored `.env` file. For Streamlit Community Cloud, use **App settings → Secrets**.

| Setting                                                            | Required for        | Description                                                  |
| ------------------------------------------------------------------ | ------------------- | ------------------------------------------------------------ |
| `GEMINI_API_KEY`                                                   | Gemini chat         | Google AI API key                                            |
| `GEMINI_MODEL`                                                     | Gemini chat         | Optional model override; defaults to `gemini-3.5-flash-lite` |
| `ADMIN_ACCESS_KEY`                                                 | Admin dashboard     | Key used to unlock lead and automation records               |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `NOTIFY_EMAIL` | SMTP email          | Configure all five to enable SMTP notifications              |
| `DATABASE_URL`                                                     | Optional PostgreSQL | Omit to use SQLite                                           |

Alternatively, Gmail OAuth settings can be supplied under a `[gmail]` section with `client_id`, `client_secret`, `refresh_token`, `token_uri`, `sender_email`, and `admin_email`. SMTP is preferred when fully configured; Gmail OAuth is the fallback.

Never commit `.env`, `.streamlit/secrets.toml`, API keys, email credentials, or database files. Use a unique admin key and a provider-issued Gmail app password or OAuth credentials, not your normal account password.

## Deploy to Streamlit Community Cloud

1. Push the project to a GitHub repository. The `.gitignore` excludes local secrets and database files; check `git status` before pushing.
2. In [Streamlit Community Cloud](https://share.streamlit.io/), create an app from the repository, select the branch, and set `app.py` as the main file.
3. Open **App settings → Secrets** and add the Gemini key, admin key, and email settings required by your deployment. Cloud deployments do not receive your local `.env` file.
4. Deploy the app and submit a test inquiry using an email address you control. Check the on-screen delivery status and the recipient inbox, including spam.

No database setup is needed for a final test. Without `DATABASE_URL`, the app uses SQLite. Streamlit Community Cloud's local filesystem may not persist across restarts, so use a managed database only if durable lead storage is required.
