"""GunBazaar AI Gemini chatbot grounded in guns.csv, training programs, and events."""

from __future__ import annotations

from typing import Dict, List, Tuple

import pandas as pd
import requests

from catalog import (
    format_inr,
    get_training_programs,
    get_upcoming_events,
    load_catalog,
)
from storage import get_secret, sanitize_text

DEFAULT_GEMINI_MODEL = "gemini-flash-latest"
GEMINI_URL_TEMPLATE = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

LEAD_HANDOFF_KEYWORDS = (
    "register",
    "registration",
    "buy",
    "price",
    "quote",
    "book",
    "enroll",
    "join",
    "contact",
    "follow",
    "callback",
    "recommend",
    "beginner",
)


def is_gemini_configured() -> bool:
    """Return True when GEMINI_API_KEY is present in st.secrets."""
    key = get_secret("GEMINI_API_KEY")
    return bool(key) and "your_" not in key.lower()


def should_nudge_lead_form(user_query: str, reply_text: str) -> bool:
    """Return True when the conversation suggests follow-up, quote, or registration."""
    combined = f"{user_query} {reply_text}".lower()
    return any(kw in combined for kw in LEAD_HANDOFF_KEYWORDS)


def _build_grounding_context(df: pd.DataFrame) -> str:
    """Summarize guns.csv, training programs, and events for Gemini grounding."""
    if df.empty:
        gun_summary = "Catalog is temporarily unavailable."
    else:
        parts = []
        for gtype, grp in df.groupby("gun_type"):
            lo = format_inr(grp["price"].min())
            hi = format_inr(grp["price"].max())
            examples = ", ".join(grp["gun_name"].head(3).tolist())
            parts.append(f"{gtype} ({len(grp)} models, {lo}-{hi}, e.g. {examples})")
        gun_summary = "; ".join(parts)

    train_summary = "; ".join(
        f"{p['title']} ({p['level']}, {p['duration']}, {p['fee']}, {p['location']})"
        for p in get_training_programs()
    )
    event_summary = "; ".join(
        f"{e['title']} - {e['subtitle']} ({e['date']}, {e['location']}, {e['fee']})"
        for e in get_upcoming_events()
    )

    return (
        f"Guns Catalog ({len(df)} total): {gun_summary}. "
        f"Training Programs: {train_summary}. "
        f"Upcoming Events: {event_summary}."
    )


def _offline_fallback(user_query: str, df: pd.DataFrame) -> str:
    """Provide grounded responses from guns.csv, training, and events if Gemini is unavailable."""
    q = user_query.lower()

    if "registration" in q or "register" in q:
        return (
            "**How to Register on GunBazaar AI:**\n"
            "1. Scroll to the **Lead & Registration Form** at the bottom of the homepage.\n"
            "2. Enter your Name, Email, Phone, and choose Product Inquiry, Training, or Event Registration.\n"
            "3. Click **Submit** — your lead is saved and confirmation details are dispatched via Gmail automation."
        )

    if "beginner" in q or "recommend" in q:
        picks = df[df["gun_type"].isin(["Pistol", "SMG", "Assault Rifle"])].sort_values("price").head(3)
        if not picks.empty:
            lines = "\n".join(
                f"- **{r['gun_name']}** ({r['gun_type']} · {r['manufacturer']}) — {r['price_formatted']} · {r['fps']} FPS"
                for _, r in picks.iterrows()
            )
            return (
                f"Top beginner-friendly recreational Airsoft replicas from `guns.csv`:\n\n{lines}\n\n"
                "Pair any beginner replica with our **Beginner Training** (₹2,499) or **Safety Workshop** (₹1,250). "
                "Complete the **Lead Form** below to reserve yours!"
            )

    if "train" in q or "workshop" in q or "masterclass" in q:
        lines = "\n".join(
            f"- **{p['title']}** ({p['duration']}) — {p['fee']} · {p['location']}"
            for p in get_training_programs()
        )
        return f"**GunBazaar Training Programs:**\n\n{lines}\n\nSubmit the **Lead Form** below to book a seat."

    if "event" in q or "tournament" in q or "meetup" in q or "deathmatch" in q or "flag" in q:
        lines = "\n".join(
            f"- **{e['title']}** ({e['date']} · {e['location']}) — {e['fee']}"
            for e in get_upcoming_events()
        )
        return f"**Upcoming GunBazaar Events:**\n\n{lines}\n\nUse the **Lead Form** below to register your spot."

    if not df.empty:
        matched = df[df["gun_name"].str.lower().apply(lambda n: n in q)]
        if not matched.empty:
            r = matched.iloc[0]
            return (
                f"**{r['gun_name']}** ({r['gun_type']} · {r['manufacturer']}) — **{r['price_formatted']}** · ~{r['fps']} FPS.\n\n"
                "Interested in availability or a demo? Submit the **Lead Form** below for follow-up."
            )

    return (
        "I can help with GunBazaar Airsoft replicas (`guns.csv`), INR pricing, Training Programs, Upcoming Events, "
        "and registrations. Use the **Lead Form** on the homepage anytime for personalized follow-up."
    )


def generate_reply(user_query: str, history: List[Dict[str, str]]) -> Tuple[str, str]:
    """Call Gemini REST API with catalog/training/event grounding and safe fallback."""
    clean_query = sanitize_text(user_query, 1000)
    if not clean_query:
        return "Please enter a question.", "Validation"

    df = load_catalog()
    api_key = get_secret("GEMINI_API_KEY")
    model = get_secret("GEMINI_MODEL", DEFAULT_GEMINI_MODEL) or DEFAULT_GEMINI_MODEL

    if not api_key or "your_" in api_key.lower():
        return _offline_fallback(clean_query, df), "Catalog Assistant (Offline)"

    system_instruction = (
        "You are GunBazaar AI, a concise assistant for India's recreational 6mm Airsoft platform. "
        "Only answer questions about recreational Airsoft products, training programs, events, and registrations. "
        f"Live platform data: {_build_grounding_context(df)} "
        "Keep answers helpful and concise, and encourage the user to complete the Lead Form on the homepage "
        "whenever they want pricing quotes, follow-up, training enrollment, or event registration."
    )

    contents = []
    for msg in history[-6:]:
        role = "model" if msg.get("role") == "assistant" else "user"
        text = sanitize_text(msg.get("content", ""), 1000)
        if text:
            contents.append({"role": role, "parts": [{"text": text}]})
    contents.append({"role": "user", "parts": [{"text": clean_query}]})

    payload = {
        "system_instruction": {"parts": [{"text": system_instruction}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.4, "maxOutputTokens": 420},
    }

    try:
        resp = requests.post(
            GEMINI_URL_TEMPLATE.format(model=model),
            headers={"Content-Type": "application/json", "X-goog-api-key": api_key},
            json=payload,
            timeout=20,
        )
        resp.raise_for_status()
        candidates = resp.json().get("candidates", [])
        if candidates:
            parts = candidates[0].get("content", {}).get("parts", [])
            reply = "".join(p.get("text", "") for p in parts).strip()
            if reply:
                return reply, f"Gemini ({model})"
        return _offline_fallback(clean_query, df), "Catalog Assistant (Fallback)"
    except requests.exceptions.RequestException:
        return _offline_fallback(clean_query, df), "Catalog Assistant (Fallback)"
