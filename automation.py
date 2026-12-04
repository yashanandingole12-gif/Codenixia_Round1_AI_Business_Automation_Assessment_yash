"""SMTP-first and Gmail OAuth email automation for admin and customer notifications."""

from __future__ import annotations

import base64
import smtplib
import ssl
from email.message import EmailMessage
from typing import Any, Dict, Optional, Tuple

import requests

from storage import get_secret, log_automation_event

GMAIL_SEND_URL = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"
DEFAULT_TOKEN_URI = "https://oauth2.googleapis.com/token"


def _load_smtp_config() -> Dict[str, str]:
    return {
        "host": get_secret("SMTP_HOST"),
        "port": get_secret("SMTP_PORT", "587") or "587",
        "username": get_secret("SMTP_USER"),
        "password": get_secret("SMTP_PASS"),
        "sender_email": get_secret("SMTP_USER"),
        "admin_email": get_secret("NOTIFY_EMAIL"),
    }


def _send_smtp_message(
    cfg: Dict[str, str],
    to_email: str,
    subject: str,
    body: str,
    reply_to: str | None = None,
) -> Tuple[bool, str]:
    """Send a message using configured SMTP credentials, without logging credentials."""
    msg = EmailMessage()
    msg["From"] = cfg["sender_email"]
    msg["To"] = to_email
    msg["Subject"] = subject
    if reply_to:
        msg["Reply-To"] = reply_to
    msg.set_content(body)

    try:
        port = int(cfg["port"])
        if port == 465:
            with smtplib.SMTP_SSL(cfg["host"], port, timeout=15, context=ssl.create_default_context()) as server:
                server.login(cfg["username"], cfg["password"])
                server.send_message(msg)
        else:
            with smtplib.SMTP(cfg["host"], port, timeout=15) as server:
                server.ehlo()
                server.starttls(context=ssl.create_default_context())
                server.ehlo()
                server.login(cfg["username"], cfg["password"])
                server.send_message(msg)
        return True, f"Email delivered to {to_email}."
    except (OSError, smtplib.SMTPException, ValueError) as exc:
        return False, f"SMTP send error for {to_email} ({type(exc).__name__})."


def _load_gmail_oauth_config() -> Tuple[bool, Dict[str, str], str]:
    """Load Gmail OAuth config strictly from st.secrets without local token files."""
    cfg = {
        "client_id": get_secret("client_id", section="gmail") or get_secret("GMAIL_CLIENT_ID"),
        "client_secret": get_secret("client_secret", section="gmail") or get_secret("GMAIL_CLIENT_SECRET"),
        "refresh_token": get_secret("refresh_token", section="gmail") or get_secret("GMAIL_REFRESH_TOKEN"),
        "token_uri": get_secret("token_uri", DEFAULT_TOKEN_URI, section="gmail")
        or get_secret("GMAIL_TOKEN_URI", DEFAULT_TOKEN_URI),
        "sender_email": get_secret("sender_email", section="gmail") or get_secret("GMAIL_SENDER_EMAIL"),
        "admin_email": get_secret("admin_email", section="gmail") or get_secret("GMAIL_ADMIN_EMAIL"),
    }

    missing = [
        k
        for k, v in cfg.items()
        if not v or "your_" in v.lower()
    ]
    if missing:
        return (
            False,
            cfg,
            f"Gmail OAuth secrets not configured ({', '.join(missing)}). Lead saved; email automation pending configuration.",
        )
    return True, cfg, ""


def _refresh_access_token(cfg: Dict[str, str]) -> Tuple[Optional[str], str]:
    """Exchange the stored OAuth refresh_token for a fresh short-lived access token."""
    try:
        resp = requests.post(
            cfg["token_uri"],
            data={
                "client_id": cfg["client_id"],
                "client_secret": cfg["client_secret"],
                "refresh_token": cfg["refresh_token"],
                "grant_type": "refresh_token",
            },
            timeout=15,
        )
        resp.raise_for_status()
        token = resp.json().get("access_token", "")
        if not token:
            return None, "OAuth token endpoint returned no access_token."
        return token, ""
    except requests.exceptions.RequestException as exc:
        return None, f"Gmail OAuth token refresh failed ({type(exc).__name__})."
    except ValueError:
        return None, "Invalid JSON response from OAuth token endpoint."


def _send_gmail_message(
    access_token: str,
    sender_email: str,
    to_email: str,
    subject: str,
    body: str,
    reply_to: str | None = None,
) -> Tuple[bool, str]:
    """Send a single RFC 2822 email through the Gmail REST API."""
    msg = EmailMessage()
    msg["From"] = sender_email
    msg["To"] = to_email
    msg["Subject"] = subject
    if reply_to:
        msg["Reply-To"] = reply_to
    msg.set_content(body)

    raw_b64 = base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")

    try:
        resp = requests.post(
            GMAIL_SEND_URL,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            },
            json={"raw": raw_b64},
            timeout=15,
        )
        resp.raise_for_status()
        return True, f"Email delivered to {to_email}."
    except requests.exceptions.RequestException as exc:
        return False, f"Gmail API send error for {to_email} ({type(exc).__name__})."


def run_gmail_automation(lead: Dict[str, Any]) -> Dict[str, Any]:
    """Execute lead persistence log + OAuth refresh + dual emails (Admin + Customer)."""
    lead_code = lead["lead_code"]

    log_automation_event(
        lead_code=lead_code,
        event_type="LEAD_SAVED",
        recipient=lead["email"],
        status="SAVED",
        reason=f"Saved inquiry from {lead['name']} ({lead['interest_type']}).",
    )

    admin_subject = f"[GunBazaar Lead {lead_code}] New {lead['interest_type']} — {lead['name']}"
    admin_body = (
        f"New GunBazaar AI Lead Captured\n\n"
        f"Reference: {lead_code}\n"
        f"Name: {lead['name']}\n"
        f"Email: {lead['email']}\n"
        f"Phone: {lead['phone']}\n"
        f"Interest Type: {lead['interest_type']}\n"
        f"Event: {lead.get('event_name') or 'Not applicable'}\n"
        f"Message: {lead['message']}\n"
        f"Timestamp: {lead['created_at']}\n"
    )

    customer_subject = f"GunBazaar AI — Inquiry Received ({lead_code})"
    customer_body = (
        f"Hi {lead['name']},\n\n"
        f"Thank you for contacting GunBazaar AI (Recreational Airsoft Marketplace).\n"
        f"We have logged your {lead['interest_type']} inquiry under reference {lead_code}.\n\n"
        f"Summary:\n"
        f"- Interest: {lead['interest_type']}\n"
        f"- Event: {lead.get('event_name') or 'Not applicable'}\n"
        f"- Phone: {lead['phone']}\n"
        f"- Notes: {lead['message']}\n\n"
        f"Our team will follow up shortly with product, training, or event details.\n\n"
        f"Regards,\nGunBazaar AI Team"
    )

    smtp_cfg = _load_smtp_config()
    if all(smtp_cfg[key] for key in ("host", "username", "password", "sender_email", "admin_email")):
        admin_ok, admin_msg = _send_smtp_message(
            smtp_cfg,
            smtp_cfg["admin_email"],
            admin_subject,
            admin_body,
            reply_to=lead["email"],
        )
        admin_status = "SENT" if admin_ok else "FAILED"
        log_automation_event(lead_code, "SMTP_ADMIN_NOTIFY", smtp_cfg["admin_email"], admin_status, admin_msg)

        customer_ok, customer_msg = _send_smtp_message(
            smtp_cfg,
            lead["email"],
            customer_subject,
            customer_body,
        )
        customer_status = "SENT" if customer_ok else "FAILED"
        log_automation_event(lead_code, "SMTP_CUSTOMER_CONFIRM", lead["email"], customer_status, customer_msg)

        if admin_ok and customer_ok:
            overall = "SENT"
            summary = "Admin notification and customer confirmation sent by SMTP."
        elif admin_ok or customer_ok:
            overall = "PARTIAL"
            summary = f"Admin: {admin_status} ({admin_msg}) | Customer: {customer_status} ({customer_msg})"
        else:
            overall = "FAILED"
            summary = f"{admin_msg} {customer_msg}"

        return {
            "lead_code": lead_code,
            "overall_status": overall,
            "message": summary,
            "admin_status": admin_status,
            "customer_status": customer_status,
        }

    ok_cfg, cfg, cfg_reason = _load_gmail_oauth_config()
    if not ok_cfg:
        smtp_secret_values = {
            "SMTP_HOST": smtp_cfg["host"],
            "SMTP_USER": smtp_cfg["username"],
            "SMTP_PASS": smtp_cfg["password"],
            "NOTIFY_EMAIL": smtp_cfg["admin_email"],
        }
        missing_smtp = [key for key, value in smtp_secret_values.items() if not value]
        if missing_smtp:
            cfg_reason = (
                f"SMTP is inactive because these top-level Streamlit secrets are missing: "
                f"{', '.join(missing_smtp)}. Add them under App settings → Secrets, outside any [gmail] section. "
                f"{cfg_reason}"
            )
        log_automation_event(lead_code, "GMAIL_ADMIN_NOTIFY", "admin", "CONFIG_PENDING", cfg_reason)
        log_automation_event(lead_code, "GMAIL_CUSTOMER_CONFIRM", lead["email"], "CONFIG_PENDING", cfg_reason)
        return {
            "lead_code": lead_code,
            "overall_status": "CONFIG_PENDING",
            "message": cfg_reason,
            "admin_status": "CONFIG_PENDING",
            "customer_status": "CONFIG_PENDING",
        }

    access_token, token_err = _refresh_access_token(cfg)
    if not access_token:
        log_automation_event(lead_code, "GMAIL_OAUTH_REFRESH", cfg["sender_email"], "FAILED", token_err)
        return {
            "lead_code": lead_code,
            "overall_status": "FAILED",
            "message": token_err,
            "admin_status": "FAILED",
            "customer_status": "FAILED",
        }

    admin_ok, admin_msg = _send_gmail_message(
        access_token=access_token,
        sender_email=cfg["sender_email"],
        to_email=cfg["admin_email"],
        subject=admin_subject,
        body=admin_body,
        reply_to=lead["email"],
    )
    admin_status = "SENT" if admin_ok else "FAILED"
    log_automation_event(lead_code, "GMAIL_ADMIN_NOTIFY", cfg["admin_email"], admin_status, admin_msg)

    cust_ok, cust_msg = _send_gmail_message(
        access_token=access_token,
        sender_email=cfg["sender_email"],
        to_email=lead["email"],
        subject=customer_subject,
        body=customer_body,
    )
    customer_status = "SENT" if cust_ok else "FAILED"
    log_automation_event(lead_code, "GMAIL_CUSTOMER_CONFIRM", lead["email"], customer_status, cust_msg)

    if admin_ok and cust_ok:
        overall = "SENT"
        summary = f"Admin notification ({cfg['admin_email']}) and customer confirmation ({lead['email']}) sent."
    elif admin_ok or cust_ok:
        overall = "PARTIAL"
        summary = f"Admin: {admin_status} ({admin_msg}) | Customer: {customer_status} ({cust_msg})"
    else:
        overall = "FAILED"
        summary = f"{admin_msg} {cust_msg}"

    return {
        "lead_code": lead_code,
        "overall_status": overall,
        "message": summary,
        "admin_status": admin_status,
        "customer_status": customer_status,
    }
