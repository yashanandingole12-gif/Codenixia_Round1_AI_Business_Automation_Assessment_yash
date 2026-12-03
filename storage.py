"""Validation, secret loading, and parameterized SQLite storage for GunBazaar AI."""

from __future__ import annotations

import html
import os
import re
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "gunbazaar.db"
load_dotenv(BASE_DIR / ".env")

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
CONTROL_CHARS_REGEX = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def get_secret(key: str, default: str = "", section: str | None = None) -> str:
    """Read Streamlit secrets or local environment variables without exposing values."""
    try:
        if section:
            sec_obj = st.secrets.get(section)
            if sec_obj and key in sec_obj:
                return str(sec_obj[key]).strip()
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    env_value = os.getenv(key)
    if env_value:
        return env_value.strip()
    return default


def sanitize_text(value: Any, max_length: int) -> str:
    """Strip control characters, normalize whitespace, HTML-escape, and enforce length limits."""
    if value is None:
        return ""
    text = str(value).strip()
    text = CONTROL_CHARS_REGEX.sub("", text)
    text = re.sub(r"\s+", " ", text)
    return html.escape(text, quote=True)[:max_length]


def validate_lead_input(
    name: str,
    email: str,
    phone: str,
    interest_type: str,
    message: str,
    event_name: str = "",
) -> Tuple[bool, List[str], Dict[str, str]]:
    """Validate and sanitize Lead Form fields before persistence and Gmail automation."""
    errors: List[str] = []

    clean_name = sanitize_text(name, 80)
    clean_email = sanitize_text(email, 120).lower()
    clean_phone = sanitize_text(phone, 24)
    clean_interest = sanitize_text(interest_type, 120)
    clean_message = sanitize_text(message, 1000)
    clean_event_name = sanitize_text(event_name, 180)

    if len(clean_name) < 2:
        errors.append("Name must be at least 2 characters.")
    if not clean_email or not EMAIL_REGEX.match(clean_email):
        errors.append("Please enter a valid Email address.")
    digits = re.sub(r"\D", "", clean_phone)
    if len(digits) < 7 or len(digits) > 15:
        errors.append("Phone must contain 7 to 15 digits.")
    if not clean_interest:
        errors.append("Please select an Interest Type.")
    if clean_interest == "Event Registration" and not clean_event_name:
        errors.append("Please choose the event you want to register for.")

    cleaned = {
        "name": clean_name,
        "email": clean_email,
        "phone": clean_phone,
        "interest_type": clean_interest,
        "message": clean_message or "No additional notes provided.",
        "event_name": clean_event_name if clean_interest == "Event Registration" else "",
    }
    return (len(errors) == 0, errors, cleaned)


def _get_connection() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        os.chmod(DATA_DIR, 0o700)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    if os.name != "nt":
        os.chmod(DB_PATH, 0o600)
    return conn


def init_db() -> None:
    """Initialize SQLite tables for leads and email automation logs."""
    with closing(_get_connection()) as conn:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS leads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    lead_code TEXT NOT NULL UNIQUE,
                    full_name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    interest_type TEXT NOT NULL,
                    message TEXT NOT NULL,
                    event_name TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS automation_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    lead_code TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    recipient TEXT NOT NULL,
                    status TEXT NOT NULL,
                    reason TEXT NOT NULL
                )
                """
            )
            lead_columns = {row["name"] for row in conn.execute("PRAGMA table_info(leads)")}
            if "event_name" not in lead_columns:
                conn.execute("ALTER TABLE leads ADD COLUMN event_name TEXT NOT NULL DEFAULT ''")


def insert_lead(cleaned_lead: Dict[str, str]) -> Dict[str, Any]:
    """Insert a validated lead using parameterized SQL and return the saved record."""
    init_db()
    lead_code = f"GB-{uuid.uuid4().hex[:6].upper()}"
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with closing(_get_connection()) as conn:
        with conn:
            conn.execute(
                """
                INSERT INTO leads (lead_code, full_name, email, phone, interest_type, message, event_name, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    lead_code,
                    cleaned_lead["name"],
                    cleaned_lead["email"],
                    cleaned_lead["phone"],
                    cleaned_lead["interest_type"],
                    cleaned_lead["message"],
                    cleaned_lead.get("event_name", ""),
                    created_at,
                ),
            )

    return {
        "lead_code": lead_code,
        "created_at": created_at,
        **cleaned_lead,
    }


def log_automation_event(
    lead_code: str,
    event_type: str,
    recipient: str,
    status: str,
    reason: str,
) -> None:
    """Persist an automation log entry safely using parameterized SQL."""
    init_db()
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with closing(_get_connection()) as conn:
        with conn:
            conn.execute(
                """
                INSERT INTO automation_logs (created_at, lead_code, event_type, recipient, status, reason)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    created_at,
                    sanitize_text(lead_code, 30),
                    sanitize_text(event_type, 50),
                    sanitize_text(recipient, 120),
                    sanitize_text(status, 30),
                    sanitize_text(reason, 400),
                ),
            )


def get_total_leads_count() -> int:
    """Return the current number of captured leads in SQLite."""
    init_db()
    with closing(_get_connection()) as conn:
        row = conn.execute("SELECT COUNT(*) FROM leads").fetchone()
        return int(row[0]) if row else 0


def get_recent_leads(limit: int = 50) -> pd.DataFrame:
    """Return recent submitted leads ordered newest-first for the homepage activity view."""
    init_db()
    with closing(_get_connection()) as conn:
        return pd.read_sql_query(
            """
            SELECT lead_code, full_name, email, phone, interest_type, event_name, message, created_at
            FROM leads
            ORDER BY id DESC
            LIMIT ?
            """,
            conn,
            params=(int(limit),),
        )


def get_automation_logs(limit: int = 50) -> pd.DataFrame:
    """Return recent email and lead automation logs ordered newest-first."""
    init_db()
    with closing(_get_connection()) as conn:
        return pd.read_sql_query(
            """
            SELECT created_at, lead_code, event_type, recipient, status, reason
            FROM automation_logs
            ORDER BY id DESC
            LIMIT ?
            """,
            conn,
            params=(int(limit),),
        )
