"""GunBazaar AI — Single-Page Glassmorphic Dashboard, Floating Gemini Chatbot & Gmail Automation."""

from __future__ import annotations

import hmac

import pandas as pd
import streamlit as st

from assistant import generate_reply, is_gemini_configured, should_nudge_lead_form
from automation import run_gmail_automation
from catalog import (
    get_training_programs,
    get_upcoming_events,
    load_catalog,
)
from storage import (
    get_automation_logs,
    get_recent_leads,
    get_secret,
    get_total_leads_count,
    init_db,
    insert_lead,
    validate_lead_input,
)

WELCOME_MESSAGE = (
    "Hi, I'm GunBazaar AI. Ask about products, training, or upcoming events, or tell me what you'd like to book."
)

def _inject_glass_theme_css() -> None:
    """Inject frosted glassmorphism styles and fixed bottom-right floating chatbot CSS."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap');

        :root {
            --gb-bg: #121713;
            --gb-surface: #1C241F;
            --gb-primary: #9FD8AE;
            --gb-accent: #D87968;
            --gb-text: #F2F4EF;
            --gb-muted: #A7B1A8;
            --gb-radius: 8px;
        }

        html, body, [class*="css"] {
            font-family: 'DM Sans', sans-serif;
            color: var(--gb-text);
            scroll-behavior: smooth;
        }

        .stApp {
            background-color: var(--gb-bg);
            background-image:
                linear-gradient(rgba(159, 216, 174, 0.035) 1px, transparent 1px),
                linear-gradient(90deg, rgba(159, 216, 174, 0.035) 1px, transparent 1px);
            background-size: 44px 44px;
        }

        #MainMenu, footer { visibility: hidden; }
        header[data-testid="stHeader"] {
            background: rgba(18, 22, 28, 0.65);
            backdrop-filter: blur(12px);
        }

        .block-container {
            max-width: 1160px;
            padding-top: 1.8rem;
            padding-bottom: 5.5rem;
        }

        h1, h2, h3 {
            font-family: 'Space Grotesk', 'DM Sans', sans-serif !important;
            color: var(--gb-text);
            letter-spacing: 0;
        }

        /* Hero Glass Panel */
        .gb-hero {
            background: rgba(27, 33, 42, 0.72);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border: 1px solid rgba(244, 247, 249, 0.12);
            border-radius: 8px;
            padding: 2.2rem 2.3rem;
            box-shadow: 0 20px 48px rgba(0, 0, 0, 0.38);
            margin-bottom: 1.5rem;
        }

        .gb-pill {
            display: inline-block;
            padding: 0.28rem 0.78rem;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.04em;
            text-transform: uppercase;
            background: rgba(107, 199, 214, 0.14);
            color: #6BC7D6;
            border: 1px solid rgba(107, 199, 214, 0.30);
        }

        .gb-pill-accent {
            background: rgba(184, 74, 86, 0.16);
            color: #E38B94;
            border: 1px solid rgba(184, 74, 86, 0.34);
        }

        .gb-nav-links {
            display: flex;
            flex-wrap: wrap;
            gap: 0.65rem;
            margin-top: 1.2rem;
        }

        .gb-nav-link {
            display: inline-block;
            padding: 0.5rem 1rem;
            border-radius: 14px;
            font-size: 0.86rem;
            font-weight: 600;
            text-decoration: none !important;
            color: #F4F7F9 !important;
            background: rgba(18, 22, 28, 0.68);
            border: 1px solid rgba(244, 247, 249, 0.14);
            transition: all 0.22s ease;
        }

        .gb-nav-link:hover {
            border-color: #6BC7D6;
            color: #6BC7D6 !important;
            transform: translateY(-1px);
        }

        .gb-nav-link-primary {
            background: #6BC7D6;
            color: #12161C !important;
            border-color: transparent;
        }

        .gb-nav-link-primary:hover {
            background: #82D3E0;
            color: #12161C !important;
        }

        /* Glass Cards */
        .gb-glass-card {
            background: rgba(27, 33, 42, 0.66);
            backdrop-filter: blur(18px);
            -webkit-backdrop-filter: blur(18px);
            border: 1px solid rgba(244, 247, 249, 0.11);
            border-radius: 8px;
            padding: 1.35rem 1.45rem;
            box-shadow: 0 14px 34px rgba(0, 0, 0, 0.28);
            transition: transform 0.24s ease, border-color 0.24s ease, box-shadow 0.24s ease;
            height: 100%;
        }

        .gb-glass-card:hover {
            transform: translateY(-3px);
            border-color: rgba(107, 199, 214, 0.34);
            box-shadow: 0 20px 44px rgba(0, 0, 0, 0.40);
        }

        .gb-stat-label {
            font-size: 0.78rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: var(--gb-muted);
        }

        .gb-stat-value {
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 2rem;
            font-weight: 800;
            color: var(--gb-text);
            margin: 0.3rem 0 0.2rem 0;
        }

        .gb-stat-sub {
            font-size: 0.82rem;
            color: var(--gb-primary);
        }

        /* Streamlit native containers & forms styled as 24px glass */
        div[data-testid="stVerticalBlockBorderWrapper"],
        div[data-testid="stForm"] {
            background: rgba(27, 33, 42, 0.66);
            backdrop-filter: blur(18px);
            -webkit-backdrop-filter: blur(18px);
            border: 1px solid rgba(244, 247, 249, 0.11) !important;
            border-radius: 8px !important;
            padding: 1.15rem !important;
            box-shadow: 0 14px 34px rgba(0, 0, 0, 0.28);
        }

        .stTextInput input,
        .stTextArea textarea,
        .stSelectbox div[data-baseweb="select"] > div {
            background-color: rgba(18, 22, 28, 0.82) !important;
            border: 1px solid rgba(244, 247, 249, 0.14) !important;
            border-radius: 6px !important;
            color: #F4F7F9 !important;
        }

        .stButton > button,
        .stFormSubmitButton > button {
            border-radius: 6px !important;
            font-weight: 600 !important;
            border: 1px solid rgba(107, 199, 214, 0.35) !important;
            background: rgba(27, 33, 42, 0.88) !important;
            color: #F4F7F9 !important;
            transition: all 0.2s ease !important;
        }

        .stButton > button:hover,
        .stFormSubmitButton > button:hover {
            border-color: #6BC7D6 !important;
            transform: translateY(-1px);
        }

        .stButton > button[kind="primary"],
        .stFormSubmitButton > button[kind="primary"] {
            background: #6BC7D6 !important;
            color: #12161C !important;
            border-color: transparent !important;
        }

        .stButton > button[kind="primary"]:hover,
        .stFormSubmitButton > button[kind="primary"]:hover {
            background: #84D5E2 !important;
            color: #12161C !important;
        }

        /* Floating Bottom-Right Chat Button */
        .st-key-gb_floating_btn {
            position: fixed;
            bottom: 24px;
            right: 24px;
            z-index: 9999;
            width: auto !important;
        }

        .st-key-gb_floating_btn button {
            background: linear-gradient(135deg, #6BC7D6 0%, #4BA9B9 100%) !important;
            color: #12161C !important;
            border: none !important;
            border-radius: 999px !important;
            padding: 0.72rem 1.3rem !important;
            font-weight: 700 !important;
            box-shadow: 0 14px 36px rgba(0, 0, 0, 0.45) !important;
        }

        /* Floating Bottom-Right Glass Chat Drawer */
        .st-key-gb_floating_drawer {
            position: fixed;
            bottom: 24px;
            right: 24px;
            width: min(420px, calc(100vw - 28px));
            max-height: 82vh;
            overflow-y: auto;
            z-index: 9999;
            background: rgba(27, 33, 42, 0.94) !important;
            backdrop-filter: blur(24px) !important;
            -webkit-backdrop-filter: blur(24px) !important;
            border: 1px solid rgba(107, 199, 214, 0.34) !important;
            border-radius: 24px !important;
            padding: 1.1rem 1.15rem !important;
            box-shadow: 0 24px 64px rgba(0, 0, 0, 0.62) !important;
        }

        .st-key-gb_floating_drawer div[data-testid="stForm"] {
            background: rgba(18, 22, 28, 0.70) !important;
            border-radius: 16px !important;
            padding: 0.65rem !important;
            box-shadow: none !important;
        }

        div[data-testid="stChatMessage"] {
            background: rgba(18, 22, 28, 0.72);
            border: 1px solid rgba(244, 247, 249, 0.09);
            border-radius: 16px;
            padding: 0.7rem 0.9rem;
            margin-bottom: 0.45rem;
        }

        :root {
            --gb-bg: #F4FBFE;
            --gb-surface: #FFFFFF;
            --gb-primary: #079DB8;
            --gb-accent: #15788C;
            --gb-text: #173342;
            --gb-muted: #607986;
        }

        html, body, [class*="css"] {
            font-family: 'Manrope', sans-serif !important;
            color: var(--gb-text);
        }

        .stApp {
            background: linear-gradient(145deg, #F5FCFF 0%, #EAF8FC 52%, #F8FCFD 100%);
            color: var(--gb-text);
        }

        header[data-testid="stHeader"] {
            display: none !important;
        }

        div[data-testid="stDecoration"] { display: none !important; }
        .block-container { padding-top: 1.35rem !important; }

        h1, h2, h3, .gb-stat-value {
            font-family: 'Space Grotesk', 'Manrope', sans-serif !important;
            color: #173342 !important;
        }

        .gb-hero {
            background: linear-gradient(112deg, #FFFFFF 0%, #E2F8FC 100%);
            border: 1px solid #CBEAF1;
            box-shadow: 0 16px 42px rgba(20, 107, 128, 0.09);
        }

        .gb-hero p { color: #526D79 !important; }

        .gb-glass-card,
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background: rgba(255, 255, 255, 0.92);
            border-color: #D7E9EE !important;
            box-shadow: 0 10px 28px rgba(20, 107, 128, 0.07);
        }

        div[data-testid="stForm"] {
            background: #FFFFFF !important;
            border: 1px solid #D7E9EE !important;
            border-radius: 8px !important;
            box-shadow: 0 10px 28px rgba(20, 107, 128, 0.07) !important;
        }

        .gb-glass-card p,
        .gb-glass-card div,
        .gb-glass-card span { color: #526D79 !important; }
        .gb-glass-card h3 { color: #173342 !important; }
        .gb-pill {
            background: #E5F8FB;
            color: #087F96 !important;
            border-color: #B8E5ED;
        }
        .gb-pill-accent {
            background: #E9F4F7;
            color: #316271 !important;
            border-color: #C7E0E7;
        }
        .gb-nav-link {
            background: #FFFFFF;
            color: #244652 !important;
            border-color: #CFE3E9;
        }
        .gb-nav-link:hover { color: #078AA3 !important; border-color: #079DB8; }
        .gb-nav-link-primary {
            background: #079DB8;
            color: #FFFFFF !important;
        }
        .gb-nav-link-primary:hover { background: #087F96; color: #FFFFFF !important; }

        .stTextInput input,
        .stTextArea textarea,
        .stSelectbox div[data-baseweb="select"] > div {
            background: #FFFFFF !important;
            border: 1px solid #C9DFE6 !important;
            color: #173342 !important;
        }

        .stButton > button,
        .stFormSubmitButton > button {
            background: #FFFFFF !important;
            color: #244652 !important;
            border: 1px solid #BFDCE4 !important;
        }
        .stButton > button:hover,
        .stFormSubmitButton > button:hover { border-color: #079DB8 !important; }
        .stButton > button[kind="primary"],
        .stFormSubmitButton > button[kind="primary"] {
            background: #079DB8 !important;
            color: #FFFFFF !important;
        }

        .st-key-gb_floating_btn button {
            background: #079DB8 !important;
            color: #FFFFFF !important;
            border-radius: 999px !important;
            box-shadow: 0 12px 30px rgba(7, 157, 184, 0.28) !important;
        }

        .st-key-gb_floating_drawer {
            position: fixed;
            inset: 0 0 0 auto;
            width: min(440px, 100vw);
            height: 100dvh;
            max-height: 100dvh;
            overflow-y: auto;
            background: #FFFFFF !important;
            color: #173342 !important;
            border: 0 !important;
            border-left: 1px solid #D4E8ED !important;
            border-radius: 0 !important;
            padding: 1.1rem 1rem 1.4rem !important;
            box-shadow: -18px 0 50px rgba(19, 70, 83, 0.16) !important;
            animation: gb-slide-in 180ms ease-out;
        }

        @keyframes gb-slide-in {
            from { transform: translateX(24px); opacity: 0.72; }
            to { transform: translateX(0); opacity: 1; }
        }

        .st-key-gb_floating_drawer div[data-testid="stForm"] {
            background: #F6FBFD !important;
            border: 1px solid #D5E8ED !important;
            border-radius: 12px !important;
            box-shadow: none !important;
        }

        .st-key-gb_floating_drawer div[data-testid="stChatMessage"] {
            background: #F2FAFC;
            border: 1px solid #DCECF0;
            border-radius: 14px;
            color: #173342;
        }

        .st-key-gb_floating_drawer [data-testid="stChatMessageContent"] {
            color: #173342;
        }

        .st-key-gb_floating_drawer .stButton > button {
            min-width: 76px;
            height: 42px;
            padding: 0.35rem 0.75rem !important;
            white-space: nowrap !important;
            word-break: keep-all;
        }

        .st-key-gb_floating_drawer .stTextInput input {
            height: 42px;
        }

        .st-key-gb_floating_drawer [data-testid="stHorizontalBlock"] {
            align-items: center;
            gap: 0.5rem;
        }

        .st-key-gb_main_chat {
            background: rgba(255, 255, 255, 0.94) !important;
            border: 1px solid #D7E9EE !important;
            border-radius: 8px !important;
            padding: 1rem !important;
            box-shadow: 0 10px 28px rgba(20, 107, 128, 0.07) !important;
        }

        .st-key-gb_main_chat div[data-testid="stChatMessage"] {
            background: #F2FAFC !important;
            border: 1px solid #DCECF0 !important;
            border-radius: 12px !important;
            color: #173342 !important;
        }

        .st-key-gb_main_chat [data-testid="stChatMessageContent"] {
            color: #173342 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_hero() -> None:
    """Render the GunBazaar AI Hero section with section anchors."""
    gemini_badge = "Gemini Ready" if is_gemini_configured() else "Catalog Assistant Ready"
    st.markdown(
        f"""
        <div class="gb-hero">
            <span class="gb-pill">Recreational Airsoft · {gemini_badge}</span>
            <h1 style="margin: 0.7rem 0 0.35rem 0; font-size: 2.45rem; font-weight: 800;">
                GunBazaar AI
            </h1>
            <p style="margin: 0; color: #CBD5E1; font-size: 1rem; max-width: 760px; line-height: 1.6;">
                Ask the assistant to compare products, list events, explore training, or prepare a purchase request.
            </p>
            <div class="gb-nav-links">
                <a class="gb-nav-link gb-nav-link-primary" href="#featured-guns">Airsoft Products</a>
                <a class="gb-nav-link" href="#training-programs">Training Programs</a>
                <a class="gb-nav-link" href="#upcoming-events">Events</a>
                <a class="gb-nav-link" href="#lead-form">Register / Inquire</a>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_stat_cards(catalog_df: pd.DataFrame) -> None:
    """Render 4 glass stat cards on the homepage."""
    programs = get_training_programs()
    events = get_upcoming_events()
    is_admin = st.session_state.get("admin_authenticated", False)
    total_leads = str(get_total_leads_count()) if is_admin else "Private"

    c1, c2, c3, c4 = st.columns(4)
    stats = [
        (c1, "Total Guns", str(len(catalog_df)), "Indexed from guns.csv", "#6BC7D6"),
        (c2, "Upcoming Events", str(len(events)), "Tournaments & meetups", "#E38B94"),
        (c3, "Training Programs", str(len(programs)), "Beginner to Pro tracks", "#6BC7D6"),
        (c4, "Lead Inbox", total_leads, "Admin-only access", "#6BC7D6"),
    ]
    for col, label, val, sub, color in stats:
        with col:
            st.markdown(
                f"""
                <div class="gb-glass-card">
                    <div class="gb-stat-label">{label}</div>
                    <div class="gb-stat-value">{val}</div>
                    <div class="gb-stat-sub" style="color: {color};">{sub}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def _render_featured_guns(catalog_df: pd.DataFrame) -> None:
    """Render Featured Guns grid loaded from guns.csv with category pricing."""
    st.markdown("<div id='featured-guns' style='height:1.4rem;'></div>", unsafe_allow_html=True)
    st.markdown("## Featured Airsoft Products")
    st.caption("Loaded from `guns.csv` with consistent INR category pricing.")

    if catalog_df.empty:
        st.warning("No gun rows found in `guns.csv`.")
        return

    f1, f2 = st.columns([2.0, 1.0])
    search = f1.text_input("Search guns", placeholder="Filter by model or manufacturer (e.g., Krig 6, CX-9, Krytac)...")
    categories = ["All"] + sorted(catalog_df["gun_type"].unique().tolist())
    selected_cat = f2.selectbox("Category", categories)

    filtered = catalog_df.copy()
    if selected_cat != "All":
        filtered = filtered[filtered["gun_type"] == selected_cat]
    if search.strip():
        q = search.strip().lower()
        filtered = filtered[
            filtered["gun_name"].str.lower().str.contains(q, na=False)
            | filtered["manufacturer"].str.lower().str.contains(q, na=False)
        ]

    if filtered.empty:
        st.info("No replicas matched your filter.")
        return

    featured = filtered.head(6)
    rows = [row for _, row in featured.iterrows()]
    for i in range(0, len(rows), 3):
        cols = st.columns(3)
        for col, item in zip(cols, rows[i : i + 3]):
            with col:
                with st.container(border=True):
                    st.markdown(
                        f"""
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <span class="gb-pill">{item['gun_type']}</span>
                            <span style="font-size:0.8rem; color:#9AA6B5; font-weight:600;">{item['fps']} FPS</span>
                        </div>
                        <h3 style="margin:0.6rem 0 0.2rem 0; font-size:1.15rem;">{item['gun_name']}</h3>
                        <p style="margin:0; font-size:0.85rem; color:#9AA6B5;">OEM: {item['manufacturer']}</p>
                        <div style="font-size:1.3rem; font-weight:700; color:#6BC7D6; margin:0.55rem 0;">
                            {item['price_formatted']}
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if st.button("Inquire", key=f"gun_inq_{item['gun_name']}", width="stretch"):
                        st.session_state["prefill_interest"] = "Airsoft Product Inquiry"
                        st.session_state["prefill_message"] = (
                            f"Interested in {item['gun_name']} ({item['gun_type']}, {item['price_formatted']})."
                        )
                        st.toast(f"Pre-filled Lead Form with {item['gun_name']} — scroll to Lead Form below.")


def _render_training_programs() -> None:
    """Render the 4 Training Program glass cards."""
    st.markdown("<div id='training-programs' style='height:1.4rem;'></div>", unsafe_allow_html=True)
    st.markdown("## Training Programs")
    st.caption("Structured recreational Airsoft safety and skill progression.")

    programs = get_training_programs()
    cols = st.columns(2)
    for idx, prog in enumerate(programs):
        with cols[idx % 2]:
            pill_cls = "gb-pill gb-pill-accent" if "Safety" in prog["title"] or "Pro" in prog["level"] else "gb-pill"
            st.markdown(
                f"""
                <div class="gb-glass-card" style="margin-bottom:0.85rem;">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <span class="{pill_cls}">{prog['level']}</span>
                        <span style="font-size:0.82rem; color:#9AA6B5; font-weight:600;">{prog['duration']}</span>
                    </div>
                    <h3 style="margin:0.65rem 0 0.3rem 0; font-size:1.2rem;">{prog['title']}</h3>
                    <p style="margin:0 0 0.75rem 0; color:#CBD5E1; font-size:0.9rem; line-height:1.55;">
                        {prog['description']}
                    </p>
                    <div style="display:flex; justify-content:space-between; align-items:center; border-top:1px solid rgba(244,247,249,0.09); padding-top:0.65rem;">
                        <span style="font-size:0.82rem; color:#9AA6B5;">{prog['location']}</span>
                        <span style="font-size:1.1rem; font-weight:700; color:#6BC7D6;">{prog['fee']}</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def _render_upcoming_events() -> None:
    """Render the 4 Upcoming Events cards with Date, Location, and Fee."""
    st.markdown("<div id='upcoming-events' style='height:1.4rem;'></div>", unsafe_allow_html=True)
    st.markdown("## Upcoming Events")
    st.caption("Competitive tournaments, community skirmishes, and open-play meetups.")

    events = get_upcoming_events()
    cols = st.columns(2)
    for idx, ev in enumerate(events):
        with cols[idx % 2]:
            st.markdown(
                f"""
                <div class="gb-glass-card" style="margin-bottom:0.85rem;">
                    <span class="gb-pill">{ev['title']}</span>
                    <h3 style="margin:0.6rem 0 0.25rem 0; font-size:1.18rem;">{ev['subtitle']}</h3>
                    <p style="margin:0 0 0.8rem 0; color:#CBD5E1; font-size:0.89rem; line-height:1.5;">
                        {ev['description']}
                    </p>
                    <div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:0.5rem; background:#F2FAFC; border:1px solid #D7E9EE; border-radius:8px; padding:0.75rem;">
                        <div>
                            <div style="font-size:0.72rem; color:#607986;">Date</div>
                            <div style="font-size:0.86rem; font-weight:600; color:#244652;">{ev['date']}</div>
                        </div>
                        <div>
                            <div style="font-size:0.72rem; color:#607986;">Location</div>
                            <div style="font-size:0.86rem; font-weight:600; color:#244652;">{ev['location']}</div>
                        </div>
                        <div>
                            <div style="font-size:0.72rem; color:#607986;">Fee</div>
                            <div style="font-size:0.95rem; font-weight:700; color:#087F96;">{ev['fee']}</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("Register for this event", key=f"event_register_{idx}", width="stretch"):
                st.session_state["prefill_interest"] = "Event Registration"
                st.session_state["prefill_event"] = f"{ev['subtitle']} | {ev['date']} | {ev['location']}"
                st.session_state["prefill_message"] = f"Please send me registration details for {ev['subtitle']}."
                st.toast(f"Selected {ev['subtitle']} for your registration.")


def _render_lead_form() -> None:
    """Render the lead form, persistence, and automated email workflow."""
    st.markdown("<div id='lead-form' style='height:1.4rem;'></div>", unsafe_allow_html=True)
    st.markdown("## Lead & Registration Form")
    st.caption("Submit your inquiry to save your lead and trigger admin and customer email notifications.")

    interest_options = [
        "Airsoft Product Inquiry",
        "Product Purchase Request",
        "Training Program Registration",
        "Event Registration",
        "General Inquiry",
    ]
    prefill_interest = st.session_state.get("prefill_interest", interest_options[0])
    default_idx = interest_options.index(prefill_interest) if prefill_interest in interest_options else 0
    prefill_msg = st.session_state.get("prefill_message", "")
    event_options = ["Select an event"] + [
        f"{event['subtitle']} | {event['date']} | {event['location']}"
        for event in get_upcoming_events()
    ]
    prefill_event = st.session_state.get("prefill_event", "Select an event")
    event_default_idx = event_options.index(prefill_event) if prefill_event in event_options else 0

    with st.form("gunbazaar_lead_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        name = c1.text_input("Name *", max_chars=80, placeholder="e.g., Aarav Sharma")
        email = c2.text_input("Email *", max_chars=120, placeholder="e.g., aarav@example.com")

        c3, c4 = st.columns(2)
        phone = c3.text_input("Phone *", max_chars=24, placeholder="e.g., +91 98201 44120")
        interest_type = c4.selectbox("Interest Type *", interest_options, index=default_idx)
        selected_event = st.selectbox(
            "Event (required for event registrations)",
            event_options,
            index=event_default_idx,
        )

        message = st.text_area(
            "Message",
            value=prefill_msg,
            max_chars=1000,
            height=100,
            placeholder="Share product model, training track, or event questions...",
        )
        submitted = st.form_submit_button("Submit", type="primary", width="stretch")

        if submitted:
            event_name = "" if selected_event == "Select an event" else selected_event
            ok, errors, cleaned = validate_lead_input(
                name, email, phone, interest_type, message, event_name
            )
            if not ok:
                for err in errors:
                    st.error(err)
            else:
                saved = insert_lead(cleaned)
                result = run_gmail_automation(saved)
                st.session_state["last_lead_result"] = result
                st.session_state.pop("prefill_interest", None)
                st.session_state.pop("prefill_message", None)
                st.session_state.pop("prefill_event", None)
                st.rerun()

    last_res = st.session_state.get("last_lead_result")
    if last_res:
        status = last_res["overall_status"]
        code = last_res["lead_code"]
        msg = last_res["message"]
        if status == "SENT":
            st.success(f"Inquiry **{code}** saved and emails sent! {msg}")
        elif status == "CONFIG_PENDING":
            st.info(f"Inquiry **{code}** saved. {msg}")
        elif status == "PARTIAL":
            st.warning(f"Inquiry **{code}** saved with partial email delivery: {msg}")
        else:
            st.warning(f"Inquiry **{code}** saved, but Gmail automation failed safely: {msg}")


def _prepare_form_handoff(user_prompt: str) -> None:
    """Prefill the lead form from a clear order, booking, or registration request."""
    query = user_prompt.lower()
    events = get_upcoming_events()
    matched_event = next(
        (
            event
            for event in events
            if event["title"].lower() in query or event["subtitle"].lower() in query
        ),
        None,
    )
    has_event_context = matched_event or any(
        term in query for term in ("event", "tournament", "meetup", "deathmatch", "flag")
    )
    if has_event_context:
        st.session_state["prefill_interest"] = "Event Registration"
        if matched_event:
            st.session_state["prefill_event"] = (
                f"{matched_event['subtitle']} | {matched_event['date']} | {matched_event['location']}"
            )
            st.session_state["prefill_message"] = (
                f"Please send me registration details for {matched_event['subtitle']}."
            )
        else:
            st.session_state["prefill_event"] = "Select an event"
    elif any(term in query for term in ("training", "course", "workshop", "class")):
        st.session_state["prefill_interest"] = "Training Program Registration"
        st.session_state.pop("prefill_event", None)
        st.session_state["prefill_message"] = user_prompt
    elif any(term in query for term in ("order", "buy", "purchase", "checkout", "reserve")):
        st.session_state["prefill_interest"] = "Product Purchase Request"
        st.session_state.pop("prefill_event", None)
        st.session_state["prefill_message"] = user_prompt
    elif "product" in query:
        st.session_state["prefill_interest"] = "Airsoft Product Inquiry"
        st.session_state.pop("prefill_event", None)
        st.session_state["prefill_message"] = user_prompt
    else:
        st.session_state["prefill_interest"] = "General Inquiry"
        st.session_state.pop("prefill_event", None)
        st.session_state["prefill_message"] = user_prompt


def _queue_chat_message() -> None:
    """Queue and clear the chat draft before Streamlit reruns the page."""
    draft = st.session_state.get("chat_composer_text", "").strip()
    if draft:
        st.session_state["pending_chat_message"] = draft
        st.session_state["chat_composer_text"] = ""


def _render_main_chatbot() -> None:
    """Render the primary assistant and its catalog, registration, and purchase-request flows."""
    if "chat_messages" not in st.session_state:
        st.session_state["chat_messages"] = [
            {"role": "assistant", "content": WELCOME_MESSAGE}
        ]

    st.markdown("## Ask GunBazaar AI")
    st.caption("Browse the catalog, list upcoming events, compare training, or prepare a request for the team.")
    with st.container(key="gb_main_chat"):
        history_box = st.container(height=360)
        with history_box:
            for msg in st.session_state["chat_messages"]:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])
                    if msg.get("provider"):
                        st.caption(msg["provider"])

        # Lead handoff nudge inside drawer when relevant
        if st.session_state.get("chat_lead_nudge", False):
            st.markdown(
                """
                <div class="gb-chat-handoff">
                    <span>Ready to continue?</span>
                    <a href="#lead-form">Open the request form <span aria-hidden="true">&#8594;</span></a>
                </div>
                <style>
                .gb-chat-handoff { display:flex; flex-direction:column; gap:0.35rem; padding:0.75rem 0.9rem; margin:0.5rem 0; background:#EAF9FC; border:1px solid #C5EAF0; border-radius:12px; color:#42616D; font-size:0.84rem; }
                .gb-chat-handoff a { color:#078AA3; font-weight:700; text-decoration:none; }
                .gb-chat-handoff a:hover { text-decoration:underline; }
                </style>
                """,
                unsafe_allow_html=True,
            )

        quick_cols = st.columns(4)
        quick_prompts = (
            ("List events", "List all upcoming events"),
            ("Browse products", "Show me the product catalog"),
            ("Training", "List the training programs"),
            ("Request an item", "I want to request a purchase"),
        )
        for col, (label, prompt) in zip(quick_cols, quick_prompts):
            with col:
                if st.button(label, key=f"chat_quick_{label}", width="stretch"):
                    st.session_state["pending_chat_message"] = prompt
                    st.rerun()

        ic1, ic2 = st.columns([4.5, 1.25], gap="small")
        ic1.text_input(
                "Message",
                placeholder="Ask anything about our products or events...",
                label_visibility="collapsed",
                key="chat_composer_text",
            )
        ic2.button(
            "Send",
            key="send_chat_message",
            type="primary",
            width="stretch",
            on_click=_queue_chat_message,
        )

        user_prompt = st.session_state.pop("pending_chat_message", None)
        if user_prompt:
            prior = list(st.session_state["chat_messages"])
            st.session_state["chat_messages"].append({"role": "user", "content": user_prompt})
            with st.spinner("Thinking..."):
                reply, provider = generate_reply(user_prompt, prior)
            st.session_state["chat_messages"].append(
                {"role": "assistant", "content": reply, "provider": provider}
            )
            handoff = should_nudge_lead_form(user_prompt, reply)
            st.session_state["chat_lead_nudge"] = handoff
            if handoff:
                _prepare_form_handoff(user_prompt)
            st.rerun()


def _render_admin_dashboard() -> None:
    """Authenticate access to private lead records and automation activity."""
    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
    st.markdown("## Admin Dashboard")
    admin_key = get_secret("ADMIN_ACCESS_KEY")
    if not admin_key:
        st.info("Admin access is disabled. Configure ADMIN_ACCESS_KEY in your environment or Streamlit secrets.")
        return

    if not st.session_state.get("admin_authenticated", False):
        with st.form("admin_access_form"):
            access_key = st.text_input("Admin access key", type="password")
            submitted = st.form_submit_button("Unlock dashboard", type="primary")
        if submitted:
            if hmac.compare_digest(access_key, admin_key):
                st.session_state["admin_authenticated"] = True
                st.rerun()
            st.error("Access denied.")
        return

    if st.button("Lock dashboard", key="lock_admin_dashboard"):
        st.session_state["admin_authenticated"] = False
        st.rerun()

    leads_df = get_recent_leads()
    logs_df = get_automation_logs()
    tab_leads, tab_logs = st.tabs(["Submitted Leads", "Automation Activity"])
    with tab_leads:
        if leads_df.empty:
            st.info("No leads submitted yet.")
        else:
            st.download_button(
                "Export leads CSV",
                data=leads_df.to_csv(index=False).encode("utf-8"),
                file_name="gunbazaar_leads.csv",
                mime="text/csv",
            )
            st.dataframe(leads_df, width="stretch", hide_index=True)

    with tab_logs:
        if logs_df.empty:
            st.info("Automation activity will appear here after a lead is submitted.")
        else:
            st.dataframe(logs_df, width="stretch", hide_index=True)


def main() -> None:
    st.set_page_config(
        page_title="GunBazaar AI | Airsoft Products, Training & Events",
        page_icon="🎯",
        layout="wide",
    )
    init_db()
    _inject_glass_theme_css()

    catalog_df = load_catalog()

    _render_hero()
    _render_main_chatbot()
    _render_stat_cards(catalog_df)
    _render_featured_guns(catalog_df)
    _render_training_programs()
    _render_upcoming_events()
    _render_lead_form()
    _render_admin_dashboard()


if __name__ == "__main__":
    main()
