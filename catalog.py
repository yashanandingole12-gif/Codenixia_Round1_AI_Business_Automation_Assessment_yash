"""Catalog, Training Programs, and Events data helpers for GunBazaar AI."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
GUNS_CSV_PATH = BASE_DIR / "guns.csv"

PRICE_RANGES: Dict[str, Tuple[int, int]] = {
    "Pistol": (4_000, 10_000),
    "SMG": (8_000, 18_000),
    "Shotgun": (10_000, 20_000),
    "Assault Rifle": (15_000, 35_000),
    "Sniper Rifle": (20_000, 50_000),
    "LMG": (30_000, 70_000),
}

TYPE_ALIASES: Dict[str, str] = {
    "pistol": "Pistol",
    "sidearm": "Pistol",
    "smg": "SMG",
    "shotgun": "Shotgun",
    "assault": "Assault Rifle",
    "assault rifle": "Assault Rifle",
    "sniper": "Sniper Rifle",
    "sniper rifle": "Sniper Rifle",
    "marksman": "Sniper Rifle",
    "lmg": "LMG",
}

MANUFACTURERS: Dict[str, List[str]] = {
    "Pistol": ["Tokyo Marui", "Umarex / VFC", "ASG", "WE Tactical"],
    "SMG": ["Krytac", "G&G Armament", "KWA", "CYMA Platinum"],
    "Shotgun": ["Tokyo Marui", "CYMA", "Golden Eagle"],
    "Assault Rifle": ["Krytac", "Specna Arms", "VFC Avalon", "G&G Armament"],
    "Sniper Rifle": ["Novritsch", "Silverback Airsoft", "Tokyo Marui", "ARES"],
    "LMG": ["A&K Tactical", "LCT Airsoft", "Classic Army", "G&P"],
}

FPS_BANDS: Dict[str, Tuple[int, int]] = {
    "Pistol": (290, 335),
    "SMG": (325, 380),
    "Shotgun": (300, 355),
    "Assault Rifle": (360, 415),
    "Sniper Rifle": (430, 490),
    "LMG": (375, 425),
}


def normalize_gun_type(raw_type: object) -> str:
    """Normalize raw gun type values into standard GunBazaar categories."""
    cleaned = str(raw_type or "").strip()
    if not cleaned or cleaned.lower() == "nan":
        return "Assault Rifle"
    return TYPE_ALIASES.get(cleaned.lower(), cleaned if cleaned in PRICE_RANGES else "Assault Rifle")


def generate_inr_price(gun_name: str, gun_type: str) -> int:
    """Generate a deterministic, realistic INR price within the category band."""
    category = normalize_gun_type(gun_type)
    low, high = PRICE_RANGES.get(category, (12_000, 28_000))
    digest = hashlib.md5(f"{gun_name.strip().lower()}::{category.lower()}".encode("utf-8")).hexdigest()
    ratio = int(digest[:8], 16) / 0xFFFFFFFF
    rounded = int(round((low + ratio * (high - low)) / 250.0) * 250)
    return max(low, min(high, rounded))


def format_inr(amount: int | float) -> str:
    """Format a number in Indian Rupee grouping (₹XX,XXX)."""
    value = int(round(float(amount)))
    digits = str(abs(value))
    if len(digits) <= 3:
        formatted = digits
    else:
        last_three = digits[-3:]
        rest = digits[:-3]
        groups = []
        while len(rest) > 2:
            groups.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.append(rest)
        formatted = ",".join(reversed(groups)) + "," + last_three
    return f"₹{formatted}" if value >= 0 else f"-₹{formatted}"


@st.cache_data(show_spinner=False)
def _read_and_enrich_csv(csv_path_str: str, mtime: float) -> pd.DataFrame:
    """Load guns.csv safely, preserve existing columns, and fill missing specs/prices."""
    _ = mtime
    try:
        raw_df = pd.read_csv(csv_path_str)
    except Exception:
        return pd.DataFrame(columns=["gun_name", "gun_type", "manufacturer", "fps", "price", "price_formatted"])

    if raw_df.empty:
        return pd.DataFrame(columns=["gun_name", "gun_type", "manufacturer", "fps", "price", "price_formatted"])

    df = raw_df.dropna(how="all").copy()
    col_map = {str(c).strip().lower().replace("_", " "): c for c in df.columns}
    name_col = col_map.get("gun name") or col_map.get("name")
    type_col = col_map.get("gun type") or col_map.get("type")
    price_col = col_map.get("price") or col_map.get("price inr")
    mfg_col = col_map.get("manufacturer")
    fps_col = col_map.get("fps")

    df["gun_name"] = (
        df[name_col].fillna("Unnamed Replica").astype(str).str.strip()
        if name_col
        else [f"Replica #{i + 1}" for i in range(len(df))]
    )
    df["gun_type"] = df[type_col].apply(normalize_gun_type) if type_col else "Assault Rifle"

    mfgs, fps_vals, prices = [], [], []
    for _, row in df.iterrows():
        gname = str(row["gun_name"] or "Replica")
        gtype = str(row["gun_type"])
        ratio = int(hashlib.md5(gname.encode("utf-8")).hexdigest()[:8], 16) / 0xFFFFFFFF

        oems = MANUFACTURERS.get(gtype, MANUFACTURERS["Assault Rifle"])
        if mfg_col and pd.notna(row.get(mfg_col)) and str(row.get(mfg_col)).strip():
            mfgs.append(str(row[mfg_col]).strip())
        else:
            mfgs.append(oems[int(ratio * len(oems)) % len(oems)])

        raw_fps = pd.to_numeric(row.get(fps_col), errors="coerce") if fps_col else pd.NA
        if pd.notna(raw_fps) and raw_fps > 0:
            fps_vals.append(int(round(float(raw_fps))))
        else:
            lo_f, hi_f = FPS_BANDS.get(gtype, (350, 410))
            fps_vals.append(int(round(lo_f + ratio * (hi_f - lo_f))))

        existing_price = pd.to_numeric(row.get(price_col), errors="coerce") if price_col else pd.NA
        if pd.notna(existing_price) and existing_price > 0:
            prices.append(int(round(float(existing_price))))
        else:
            prices.append(generate_inr_price(gname, gtype))

    df["manufacturer"] = mfgs
    df["fps"] = fps_vals
    df["price"] = prices
    df["price_formatted"] = df["price"].apply(format_inr)
    return df


def load_catalog() -> pd.DataFrame:
    """Return the normalized GunBazaar catalog from guns.csv with deterministic INR pricing."""
    if not GUNS_CSV_PATH.exists():
        return pd.DataFrame(columns=["gun_name", "gun_type", "manufacturer", "fps", "price", "price_formatted"])
    return _read_and_enrich_csv(str(GUNS_CSV_PATH), GUNS_CSV_PATH.stat().st_mtime)


def get_training_programs() -> List[Dict[str, Any]]:
    """Return the 4 core GunBazaar recreational Airsoft training programs."""
    return [
        {
            "title": "Beginner Training",
            "level": "Foundational",
            "duration": "1 Day · 6 Hours",
            "fee": "₹2,499",
            "location": "Bengaluru · Pune · Gurugram",
            "description": "Hands-on induction into 6mm AEG & GBB handling, hop-up tuning, chronograph checks, and guided target drills.",
        },
        {
            "title": "Tactical Training",
            "level": "Intermediate",
            "duration": "Weekend · 10 Hours",
            "fee": "₹4,500",
            "location": "Pune · Bengaluru",
            "description": "Dynamic CQB footwork, corner slicing, barricade transitions, and paired bounding drills for field play.",
        },
        {
            "title": "Safety Workshop",
            "level": "Mandatory Certification",
            "duration": "Half Day · 3.5 Hours",
            "fee": "₹1,250",
            "location": "Mumbai · Delhi NCR · Hyderabad",
            "description": "ANSI Z87.1+ eye protection standards, minimum engagement distances (MED), barrel-sock rules, and LiPo care.",
        },
        {
            "title": "Competitive Masterclass",
            "level": "Pro / League",
            "duration": "3 Days · 20 Hours",
            "fee": "₹9,500",
            "location": "Bengaluru Arena HQ",
            "description": "5v5 tournament breakouts, snap-shooting cadence, HPA consistency, and SpeedQB match strategy.",
        },
    ]


def get_upcoming_events() -> List[Dict[str, Any]]:
    """Return the 4 upcoming GunBazaar recreational Airsoft events."""
    return [
        {
            "title": "Airsoft Tournament",
            "subtitle": "Deccan 5v5 Championship",
            "date": "17 Jan 2027",
            "location": "Apex Arena, Pune",
            "fee": "₹2,500",
            "description": "Ranked 5v5 CQB elimination cup with electronic hit zones and 400 FPS chrono limits.",
        },
        {
            "title": "Team Deathmatch",
            "subtitle": "Operation Ironclad 30v30",
            "date": "24 Jan 2027",
            "location": "Devanahalli Outpost, Bengaluru",
            "fee": "₹1,600",
            "description": "Full-day woodland and urban compound skirmish with timed respawn waves and field marshals.",
        },
        {
            "title": "Capture The Flag",
            "subtitle": "Monsoon Ridge Cup",
            "date": "07 Feb 2027",
            "location": "Sahyadri Park, Lonavala",
            "fee": "₹1,850",
            "description": "12v12 dual-flag objective match across multi-elevation woodland lanes.",
        },
        {
            "title": "Weekend Meetup",
            "subtitle": "Sunday Skirmish & Gear Swap",
            "date": "21 Feb 2027",
            "location": "Shamshabad Field, Hyderabad",
            "fee": "₹950",
            "description": "Open-play community rotations, beginner rental kits, chrono bench, and pre-owned gear swap.",
        },
    ]
