"""GunBazaar AI — Single-Page Glassmorphic Dashboard, Floating Gemini Chatbot & Gmail Automation."""

from __future__ import annotations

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
    get_total_leads_count,
    init_db,
    insert_lead,
    validate_lead_input,
)

WELCOME_MESSAGE = (
    "Hi 👋 I'm GunBazaar AI. Ask me about Airsoft products, training programs, events, and registrations."
)

SUGGESTED_PROMPTS = [
    "Recommend a beginner gun",
    "Tell me about training",
    "Upcoming events",
    "Registration process",
]


def _inject_glass_theme_css() -> None:
    """Inject frosted glassmorphism styles and fixed bottom-right floating chatbot CSS."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

        :root {
            --gb-bg: #12161C;
            --gb-surface: #1B212A;
            --gb-primary: #6BC7D6;
            --gb-accent: #B84A56;
            --gb-text: #F4F7F9;
            --gb-muted: #9AA6B5;
            --gb-radius: 24px;
        }

        html, body, [class*="css"] {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            color: var(--gb-text);
            scroll-behavior: smooth;
        }

        .stApp {
            background-color: var(--gb-bg);
            background-image:
                radial-gradient(ellipse 75% 50% at 12% 0%, rgba(107, 199, 214, 0.09), transparent 60%),
                radial-gradient(ellipse 65% 45% at 88% 10%, rgba(184, 74, 86, 0.08), transparent 55%);
        }

        #MainMenu, footer { visibility: hidden; }
        header[data-testid="stHeader"] {
            background: rgba(18, 22, 28, 0.65);
            backdrop-filter: blur(12px);
        }

        .block-container {
            max-width: 1240px;
            padding-top: 1.8rem;
            padding-bottom: 5.5rem;
        }

        h1, h2, h3 {
            font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
            color: var(--gb-text);
            letter-spacing: -0.02em;
        }

        /* Hero Glass Panel */
        .gb-hero {
            background: rgba(27, 33, 42, 0.72);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border: 1px solid rgba(244, 247, 249, 0.12);
            border-radius: 24px;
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
            border-radius: 24px;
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
            border-radius: 24px !important;
            padding: 1.15rem !important;
            box-shadow: 0 14px 34px rgba(0, 0, 0, 0.28);
        }

        .stTextInput input,
        .stTextArea textarea,
        .stSelectbox div[data-baseweb="select"] > div {
            background-color: rgba(18, 22, 28, 0.82) !important;
            border: 1px solid rgba(244, 247, 249, 0.14) !important;
            border-radius: 14px !important;
            color: #F4F7F9 !important;
        }

        .stButton > button,
        .stFormSubmitButton > button {
            border-radius: 14px !important;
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
            <span class="gb-pill">Recreational 6mm Airsoft · {gemini_badge}</span>
            <h1 style="margin: 0.7rem 0 0.35rem 0; font-size: 2.45rem; font-weight: 800;">
                GunBazaar AI
            </h1>
            <p style="margin: 0; color: #CBD5E1; font-size: 1rem; max-width: 760px; line-height: 1.6;">
                Explore recreational Airsoft products from our live catalog, enroll in certified training programs,
                discover upcoming events, and submit inquiries with automated Gmail notifications.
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
    total_leads = get_total_leads_count()

    c1, c2, c3, c4 = st.columns(4)
    stats = [
        (c1, "Total Guns", str(len(catalog_df)), "Indexed from guns.csv", "#6BC7D6"),
        (c2, "Upcoming Events", str(len(events)), "Tournaments & meetups", "#E38B94"),
        (c3, "Training Programs", str(len(programs)), "Beginner to Pro tracks", "#6BC7D6"),
        (c4, "Total Leads", str(total_leads), "Saved locally & emailed", "#6BC7D6"),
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
                    <div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:0.5rem; background:rgba(18,22,28,0.60); border:1px solid rgba(244,247,249,0.08); border-radius:16px; padding:0.75rem;">
                        <div>
                            <div style="font-size:0.72rem; color:#9AA6B5;">Date</div>
                            <div style="font-size:0.86rem; font-weight:600;">{ev['date']}</div>
                        </div>
                        <div>
                            <div style="font-size:0.72rem; color:#9AA6B5;">Location</div>
                            <div style="font-size:0.86rem; font-weight:600;">{ev['location']}</div>
                        </div>
                        <div>
                            <div style="font-size:0.72rem; color:#9AA6B5;">Fee</div>
                            <div style="font-size:0.95rem; font-weight:700; color:#6BC7D6;">{ev['fee']}</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def _render_lead_form() -> None:
    """Render the Lead Capture Form triggering SQLite persistence and Gmail OAuth dual emails."""
    st.markdown("<div id='lead-form' style='height:1.4rem;'></div>", unsafe_allow_html=True)
    st.markdown("## Lead & Registration Form")
    st.caption("Submit your inquiry to save your lead and trigger automated Admin + Customer Gmail notifications.")

    interest_options = [
        "Airsoft Product Inquiry",
        "Training Program Registration",
        "Event Registration",
        "General Inquiry",
    ]
    prefill_interest = st.session_state.get("prefill_interest", interest_options[0])
    default_idx = interest_options.index(prefill_interest) if prefill_interest in interest_options else 0
    prefill_msg = st.session_state.get("prefill_message", "")

    with st.form("gunbazaar_lead_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        name = c1.text_input("Name *", max_chars=80, placeholder="e.g., Aarav Sharma")
        email = c2.text_input("Email *", max_chars=120, placeholder="e.g., aarav@example.com")

        c3, c4 = st.columns(2)
        phone = c3.text_input("Phone *", max_chars=24, placeholder="e.g., +91 98201 44120")
        interest_type = c4.selectbox("Interest Type *", interest_options, index=default_idx)

        message = st.text_area(
            "Message",
            value=prefill_msg,
            max_chars=1000,
            height=100,
            placeholder="Share product model, training track, or event questions...",
        )
        submitted = st.form_submit_button("Submit", type="primary", width="stretch")

        if submitted:
            ok, errors, cleaned = validate_lead_input(name, email, phone, interest_type, message)
            if not ok:
                for err in errors:
                    st.error(err)
            else:
                saved = insert_lead(cleaned)
                result = run_gmail_automation(saved)
                st.session_state["last_lead_result"] = result
                st.session_state.pop("prefill_interest", None)
                st.session_state.pop("prefill_message", None)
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


def _render_floating_chatbot() -> None:
    """Render floating bottom-right glassmorphic AI chat button and drawer."""
    if "chat_open" not in st.session_state:
        st.session_state["chat_open"] = False
    if "chat_messages" not in st.session_state:
        st.session_state["chat_messages"] = [
            {"role": "assistant", "content": WELCOME_MESSAGE}
        ]

    if not st.session_state["chat_open"]:
        with st.container(key="gb_floating_btn"):
            if st.button("💬 Ask GunBazaar AI", key="open_floating_chat"):
                st.session_state["chat_open"] = True
                st.rerun()
        return

    with st.container(key="gb_floating_drawer"):
        h1, h2 = st.columns([4.2, 1.0])
        h1.markdown(
            """
            <div style="display:flex; align-items:center; gap:0.5rem;">
                <span class="gb-pill" style="margin:0;">GunBazaar AI</span>
                <span style="font-size:0.78rem; color:#9AA6B5;">Live Assistant</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if h2.button("✕", key="close_floating_chat", width="stretch"):
            st.session_state["chat_open"] = False
            st.rerun()

        # Suggested prompts (2x2 grid)
        st.markdown("<div style='font-size:0.74rem; color:#9AA6B5; margin:0.35rem 0 0.25rem 0;'>Suggested Prompts</div>", unsafe_allow_html=True)
        triggered_prompt = None
        r1c1, r1c2 = st.columns(2)
        if r1c1.button(SUGGESTED_PROMPTS[0], key="sp_0", width="stretch"):
            triggered_prompt = SUGGESTED_PROMPTS[0]
        if r1c2.button(SUGGESTED_PROMPTS[1], key="sp_1", width="stretch"):
            triggered_prompt = SUGGESTED_PROMPTS[1]

        r2c1, r2c2 = st.columns(2)
        if r2c1.button(SUGGESTED_PROMPTS[2], key="sp_2", width="stretch"):
            triggered_prompt = SUGGESTED_PROMPTS[2]
        if r2c2.button(SUGGESTED_PROMPTS[3], key="sp_3", width="stretch"):
            triggered_prompt = SUGGESTED_PROMPTS[3]

        # Scrollable chat history
        history_box = st.container(height=250)
        with history_box:
            for msg in st.session_state["chat_messages"]:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

        # Lead handoff nudge inside drawer when relevant
        if st.session_state.get("chat_lead_nudge", False):
            st.markdown(
                """
                <div style="background:rgba(107,199,214,0.12); border:1px solid rgba(107,199,214,0.32); border-radius:14px; padding:0.55rem 0.75rem; margin:0.35rem 0; font-size:0.82rem;">
                    Ready to register or request a quote?
                    <a href="#lead-form" style="color:#6BC7D6; font-weight:700; text-decoration:none; margin-left:0.3rem;">
                        Complete the Lead Form ↓
                    </a>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with st.form("floating_chat_input_form", clear_on_submit=True):
            ic1, ic2 = st.columns([3.2, 1.0])
            typed_text = ic1.text_input(
                "Ask a question",
                placeholder="Ask about guns, training, events...",
                label_visibility="collapsed",
            )
            send_clicked = ic2.form_submit_button("Send", type="primary", width="stretch")

        user_prompt = triggered_prompt or (typed_text.strip() if send_clicked and typed_text.strip() else None)
        if user_prompt:
            prior = list(st.session_state["chat_messages"])
            st.session_state["chat_messages"].append({"role": "user", "content": user_prompt})
            with st.spinner("GunBazaar AI is typing..."):
                reply, _ = generate_reply(user_prompt, prior)
            st.session_state["chat_messages"].append({"role": "assistant", "content": reply})
            st.session_state["chat_lead_nudge"] = should_nudge_lead_form(user_prompt, reply)
            st.rerun()


def _render_activity_overview() -> None:
    """Render a compact collapsible view of submitted leads and automation logs on the homepage."""
    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
    with st.expander("Recent Leads & Email Automation Activity", expanded=False):
        leads_df = get_recent_leads()
        logs_df = get_automation_logs()

        tab_leads, tab_logs = st.tabs(["Submitted Leads", "Automation Activity Logs"])
        with tab_leads:
            if leads_df.empty:
                st.info("No leads submitted yet. Submit the form above to test SQLite storage and Gmail automation.")
            else:
                st.download_button(
                    "Export Leads CSV",
                    data=leads_df.to_csv(index=False).encode("utf-8"),
                    file_name="gunbazaar_leads.csv",
                    mime="text/csv",
                )
                st.dataframe(leads_df, width="stretch", hide_index=True)

        with tab_logs:
            if logs_df.empty:
                st.info("Automation logs will appear here after submitting a lead.")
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
    _render_stat_cards(catalog_df)
    _render_featured_guns(catalog_df)
    _render_training_programs()
    _render_upcoming_events()
    _render_lead_form()
    _render_activity_overview()
    _render_floating_chatbot()


if __name__ == "__main__":
    main()
