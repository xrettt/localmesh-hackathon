import io
import random
import string
from datetime import datetime
from pathlib import Path
import pandas as pd
import streamlit as st
from auth import require_auth, delete_session

UPLOADS_DIR = Path("uploads")
UPLOADS_DIR.mkdir(exist_ok=True)
from transfer_log import save_request, get_sent, get_received, cancel_request
from send_email import send_transfer_notification, send_cancellation_email
from utils import convert_df_to_csv, load_default_data, process_inventory, highlight_critical

# ── Store contact emails ───────────────────────────────────────────────────────
# Map each partner store to its notification email address.
STORE_EMAILS = {
    "Main Street Collectibles": "prajankarthik546@gmail.com",
}

st.set_page_config(
    page_title="LocalMesh — Retail Rebalancer",
    layout="wide",
    initial_sidebar_state="collapsed",
)

require_auth()   # shows sign-up / login gate; st.stop()s until authenticated

# ── Transfer receipt modal ────────────────────────────────────────────────────
@st.dialog("Transfer Receipt", width="large")
def receipt_dialog():
    t = st.session_state["transfer_ticket"]

    receipt_txt = (
        f"LocalMesh — Transfer Request Receipt\n"
        f"{'='*38}\n"
        f"Ticket ID    : {t['id']}\n"
        f"Issued At    : {t['issued']}\n\n"
        f"Item         : {t['item']}\n"
        f"Qty Requested: {t['qty']} units\n"
        f"From Store   : {t['from_store']}\n"
        f"To Store     : {t['to_store']}\n\n"
        f"Status       : PENDING COURIER PICKUP\n"
        f"{'='*38}\n"
        f"Generated automatically by LocalMesh.\n"
        f"Keep this ticket ID for tracking."
    )

    fields = [
        ("Item",          t["item"]),
        ("Qty Requested", f"{t['qty']} units"),
        ("From Store",    t["from_store"]),
        ("To Store",      t["to_store"]),
        ("Issued At",     t["issued"]),
    ]
    rows_html = "".join(
        f'<div class="r-row"><span class="r-label">{lbl}</span>'
        f'<span class="r-value">{val}</span></div>'
        for lbl, val in fields
    )

    st.html(f"""
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
      .receipt-wrap {{
        font-family: 'Plus Jakarta Sans', sans-serif;
        background: #ffffff;
        border: 1.5px solid #ddd6fe;
        border-radius: 18px;
        padding: 1.6rem 1.8rem 1.4rem;
        box-shadow: 0 6px 24px rgba(79,70,229,0.10);
      }}
      .r-top {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 1.1rem;
      }}
      .r-brand {{
        font-size: 1rem;
        font-weight: 800;
        color: #1a202c;
      }}
      .r-badge {{
        background: #ede9fe;
        color: #4f46e5;
        font-size: 0.68rem;
        font-weight: 700;
        padding: 0.25rem 0.85rem;
        border-radius: 999px;
        letter-spacing: 0.07em;
        text-transform: uppercase;
      }}
      .r-ticket {{
        font-size: 1.7rem;
        font-weight: 800;
        color: #4f46e5;
        letter-spacing: 0.03em;
        margin-bottom: 0.15rem;
      }}
      .r-meta {{
        font-size: 0.76rem;
        color: #a0aec0;
        margin-bottom: 1.2rem;
      }}
      .r-divider {{
        border: none;
        border-top: 1.5px solid #ede9fe;
        margin: 0 0 1rem 0;
      }}
      .r-row {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 0.5rem 0;
        border-bottom: 1px dashed #e9d8fd;
        font-size: 0.9rem;
      }}
      .r-label {{ color: #718096; font-weight: 500; }}
      .r-value  {{ color: #1a202c; font-weight: 650; text-align: right; }}
      .r-status {{
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        margin-top: 1rem;
        background: #fef9c3;
        color: #92400e;
        font-size: 0.8rem;
        font-weight: 700;
        padding: 0.35rem 1rem;
        border-radius: 999px;
      }}
    </style>
    <div class="receipt-wrap">
      <div class="r-top">
        <span class="r-brand">🛍️ LocalMesh</span>
        <span class="r-badge">Transfer Receipt</span>
      </div>
      <div class="r-ticket">#{t['id']}</div>
      <div class="r-meta">Generated {t['issued']}</div>
      <hr class="r-divider">
      {rows_html}
      <div><span class="r-status">⏳ Pending Courier Pickup</span></div>
    </div>
    """)

    st.download_button(
        label="📄 Download Receipt",
        data=receipt_txt,
        file_name=f"localmesh_{t['id']}.txt",
        mime="text/plain",
        use_container_width=True,
    )
    if st.button("Close", use_container_width=True):
        del st.session_state["transfer_ticket"]
        st.rerun()

# ── Profile dialog ───────────────────────────────────────────────────────────
@st.dialog("👤 My Profile", width="large")
def profile_dialog():
    company = st.session_state.get("user_company", "—")
    email   = st.session_state.get("user_email",   "—")

    # ── Account card ─────────────────────────────────────────────────────────
    st.html(f"""
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
      .prof-wrap {{ font-family:'Plus Jakarta Sans',sans-serif; }}
      .prof-card {{
        background: linear-gradient(135deg,#4f46e5 0%,#7c3aed 100%);
        border-radius: 16px; padding: 1.4rem 1.6rem; color: #fff;
        display: flex; align-items: center; gap: 1.2rem; margin-bottom: 1.25rem;
      }}
      .prof-avatar {{
        width: 52px; height: 52px; border-radius: 50%;
        background: rgba(255,255,255,0.25);
        display: flex; align-items: center; justify-content: center;
        font-size: 1.5rem; flex-shrink: 0;
      }}
      .prof-name  {{ font-size: 1.1rem; font-weight: 800; }}
      .prof-email {{ font-size: 0.8rem; opacity: 0.8; margin-top: 0.15rem; }}
    </style>
    <div class="prof-wrap">
      <div class="prof-card">
        <div class="prof-avatar">🏪</div>
        <div>
          <div class="prof-name">{company}</div>
          <div class="prof-email">{email}</div>
        </div>
      </div>
    </div>
    """)

    # ── Log out ───────────────────────────────────────────────────────────────
    if st.button("🚪 Log out", use_container_width=True):
        tok = st.session_state.get("session_token", "")
        if tok:
            delete_session(tok)
        for key in ["authenticated", "user_company", "user_store",
                    "user_email", "session_token", "_cookie_ready"]:
            st.session_state.pop(key, None)
        st.query_params.clear()
        st.rerun()

    # ── Request history ───────────────────────────────────────────────────────
    sent      = get_sent(email)
    received  = get_received(company)
    active_sent    = [r for r in sent if r["status"] != "Cancelled"]
    cancelled_sent = [r for r in sent if r["status"] == "Cancelled"]

    tab_sent, tab_recv, tab_cancelled = st.tabs([
        f"📤 Sent ({len(active_sent)})",
        f"📥 Received ({len(received)})",
        f"❌ Cancelled ({len(cancelled_sent)})",
    ])

    def _status_badge(status):
        if status == "Cancelled":
            return (
                "background:#fee2e2;color:#b91c1c",
                f"❌ {status}",
            )
        return (
            "background:#fef9c3;color:#92400e",
            f"⏳ {status}",
        )

    def _request_card(r):
        badge_style, badge_label = _status_badge(r["status"])
        st.html(f"""
        <div style="font-family:'Plus Jakarta Sans',sans-serif;
                    border:1.5px solid #ddd6fe;border-radius:12px;
                    padding:0.9rem 1.1rem;margin-bottom:0.3rem;
                    background:#fff;">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.4rem;">
            <span style="font-weight:700;color:#4f46e5;font-size:0.88rem;">#{r['ticket_id']}</span>
            <span style="font-size:0.7rem;font-weight:700;
                         padding:0.2rem 0.65rem;border-radius:999px;{badge_style}">
              {badge_label}
            </span>
          </div>
          <div style="font-size:0.85rem;color:#1a202c;font-weight:600;margin-bottom:0.25rem;">{r['item']}</div>
          <div style="font-size:0.78rem;color:#718096;">
            {r['qty']} units &nbsp;·&nbsp;
            {r['from_store']} → {r['to_store']} &nbsp;·&nbsp;
            {r['issued']}
          </div>
        </div>
        """)

    with tab_sent:
        if not active_sent:
            st.markdown(
                '<p style="color:#a0aec0;font-size:0.88rem;padding:0.5rem 0">No active transfer requests.</p>',
                unsafe_allow_html=True,
            )
        for r in reversed(active_sent):
            _request_card(r)
            if st.button(
                "Cancel Request",
                key=f"cancel_{r['ticket_id']}",
                use_container_width=True,
            ):
                cancel_request(r["ticket_id"])
                store_email = STORE_EMAILS.get(r["from_store"])
                emails_to_notify = [email]
                if store_email and store_email != email:
                    emails_to_notify.append(store_email)
                for addr in emails_to_notify:
                    send_cancellation_email(r, addr, company)
                st.toast(f"✅ Request #{r['ticket_id']} cancelled. Confirmation emailed.", icon="📧")
                st.rerun()
            st.markdown("<div style='height:0.4rem'></div>", unsafe_allow_html=True)

    with tab_recv:
        if not received:
            st.markdown(
                '<p style="color:#a0aec0;font-size:0.88rem;padding:0.5rem 0">No incoming transfer requests yet.</p>',
                unsafe_allow_html=True,
            )
        for r in reversed(received):
            _request_card(r)

    with tab_cancelled:
        if not cancelled_sent:
            st.markdown(
                '<p style="color:#a0aec0;font-size:0.88rem;padding:0.5rem 0">No cancelled requests.</p>',
                unsafe_allow_html=True,
            )
        for r in reversed(cancelled_sent):
            _request_card(r)

# ── Active tab ────────────────────────────────────────────────────────────────
active = st.query_params.get("tab", "inventory")

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ── Google Font ── */
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [data-testid], button, input, select, textarea {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
}

/* Hide Streamlit chrome */
[data-testid="stSidebar"],
[data-testid="collapsedControl"],
[data-testid="stHeader"],
#MainMenu, footer { display: none !important; visibility: hidden !important; }

/* Uniform light-purple background */
html, body,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMainBlockContainer"],
section.main { background: #ede9fe !important; }

/* Remove Streamlit default top padding */
[data-testid="stMain"]             { padding-top: 0 !important; }
[data-testid="stMainBlockContainer"] { padding-top: 76px !important; padding-bottom: 1rem !important; }

/* ── Banner ── */
.banner {
    position: fixed;
    top: 0; left: 0; right: 0;
    z-index: 9999;
    height: 72px;
    background: #ffffff;
    box-shadow: 0 2px 10px rgba(0,0,0,0.10);
    display: flex;
    align-items: center;
    padding: 0 1.75rem;
    gap: 0;
}
.banner-brand {
    font-size: 1.5rem;
    font-weight: 800;
    color: #1a1f36;
    letter-spacing: -0.03em;
    white-space: nowrap;
    margin-right: 2.5rem;
    text-decoration: none;
}
.banner-tagline { font-size: 0.72rem; color: #94a3b8; font-weight: 400; }
.banner-nav { display: flex; align-items: stretch; height: 72px; flex: 1; }
.banner-nav a {
    display: flex;
    align-items: center;
    padding: 0 1.1rem;
    font-size: 0.82rem;
    font-weight: 600;
    color: #64748b;
    text-decoration: none;
    border-bottom: 3px solid transparent;
    transition: color 0.15s, border-color 0.15s;
    white-space: nowrap;
    cursor: pointer;
}
.banner-nav a:hover  { color: #1a1f36; border-bottom-color: rgba(79,70,229,0.3); }
.banner-nav a.active { color: #4f46e5; border-bottom-color: #4f46e5; }

/* Mobile nav dropdown — hidden on desktop */
.banner-nav-mobile { display: none; flex: 1; align-items: center; }
.banner-nav-mobile select {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 0.83rem;
    font-weight: 600;
    color: #1a1f36;
    background: #f5f3ff;
    border: 1.5px solid #ddd6fe;
    border-radius: 10px;
    padding: 0.45rem 2rem 0.45rem 0.75rem;
    appearance: none;
    -webkit-appearance: none;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%234f46e5' stroke-width='2.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolyline points='6 9 12 15 18 9'/%3E%3C/svg%3E");
    background-repeat: no-repeat;
    background-position: right 0.6rem center;
    cursor: pointer;
    outline: none;
    max-width: 220px;
    width: 100%;
}

/* ── Responsive: tablet & phone (≤ 768 px) ── */
@media (max-width: 768px) {
    .banner-nav          { display: none !important; }
    .banner-nav-mobile   { display: flex !important; }
    .banner-brand        { font-size: 1.15rem; margin-right: 0.75rem; }
    .banner-badge        { display: none !important; }
    .profile-btn .prof-label { display: none; }
    .banner { padding: 0 1rem; gap: 0; }
}
.banner-badge {
    background: #ede9fe;
    color: #4f46e5;
    font-size: 0.68rem;
    font-weight: 700;
    padding: 0.2rem 0.65rem;
    border-radius: 999px;
    border: 1px solid #c4b5fd;
    white-space: nowrap;
}
.profile-btn {
    margin-left: 0.75rem;
    display: flex;
    align-items: center;
    gap: 0.45rem;
    background: #f5f3ff;
    color: #4f46e5;
    font-size: 0.8rem;
    font-weight: 700;
    padding: 0.35rem 0.9rem;
    border-radius: 999px;
    border: 1.5px solid #ddd6fe;
    text-decoration: none;
    cursor: pointer;
    transition: background 0.15s;
    white-space: nowrap;
}
.profile-btn:hover { background: #ede9fe; }

/* ── Metric cards ── */
[data-testid="metric-container"] {
    background: #fff;
    border: 1px solid #ddd6fe;
    border-radius: 16px;
    padding: 0.85rem 1rem;
    box-shadow: 0 1px 3px rgba(0,0,0,0.05);
}
[data-testid="stMetricLabel"] {
    font-size: 0.68rem !important;
    color: #718096 !important;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}
[data-testid="stMetricValue"] {
    font-size: 1.65rem !important;
    font-weight: 700 !important;
    color: #1a202c !important;
}

/* ── Chart: match page background + rounded ── */
[data-testid="stArrowVegaLiteChart"] {
    background: #ede9fe !important;
    border-radius: 16px !important;
    overflow: hidden;
    border: 1px solid #ddd6fe;
}
[data-testid="stArrowVegaLiteChart"] canvas,
[data-testid="stArrowVegaLiteChart"] svg,
[data-testid="stArrowVegaLiteChart"] .vega-embed {
    background: #ede9fe !important;
    border-radius: 16px !important;
}

/* ── Dataframe ── */
[data-testid="stDataFrame"],
[data-testid="stDataFrameResizable"] {
    border-radius: 16px !important;
    overflow: hidden !important;
    border: 1px solid #ddd6fe !important;
}

/* ── Inputs: selectbox, file uploader, text inputs ── */
[data-testid="stSelectbox"] > div > div,
[data-baseweb="select"] > div,
[data-testid="stFileUploaderDropzone"],
[data-testid="baseButton-secondary"],
[data-baseweb="input"] { border-radius: 12px !important; }

/* ── Controls box — small gap below welcome text ── */
[data-testid="stVerticalBlockBorderWrapper"] {
    margin-top: 0.75rem !important;
}

/* ── Selectbox inside dark box ── */
[data-testid="stVerticalBlockBorderWrapper"] [data-baseweb="select"] > div {
    background: rgba(255,255,255,0.12) !important;
    border-color: rgba(255,255,255,0.2) !important;
    border-radius: 12px !important;
    color: #fff !important;
    min-height: 3rem !important;
    font-size: 0.95rem !important;
}
[data-testid="stVerticalBlockBorderWrapper"] [data-baseweb="select"] svg { fill: #fff !important; }

/* ── Slider inside dark box ── */
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stSlider"] {
    padding-top: 0.75rem !important;
    padding-bottom: 0.75rem !important;
}
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stSlider"] [data-baseweb="slider"] [role="slider"] {
    background: #fff !important;
}
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stSlider"] div[data-testid="stTickBarMin"],
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stSlider"] div[data-testid="stTickBarMax"] {
    color: rgba(255,255,255,0.6) !important;
}

/* ── Labels inside dark box ── */
.ctrl-label-dark {
    font-size: 0.67rem;
    font-weight: 700;
    color: #1a202c;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-bottom: 0.4rem;
}

/* ── Upload button gap ── */
.upload-btn-gap { height: 0.75rem; }

/* ── File uploader — full-width single button ── */
[data-testid="stFileUploaderDropzoneInstructions"] { display: none !important; }

/* Force every ancestor wrapper to stretch full width */
[data-testid="stFileUploader"],
[data-testid="stFileUploader"] > div,
[data-testid="stFileUploader"] section,
[data-testid="stFileUploaderDropzone"] {
    width: 100% !important;
    min-width: 100% !important;
    box-sizing: border-box !important;
    padding: 0 !important;
    border: none !important;
    background: transparent !important;
    display: block !important;
}

/* Full-width indigo upload button */
[data-testid="stFileUploaderDropzone"] button {
    display: flex !important;
    flex-direction: column !important;
    align-items: center !important;
    justify-content: center !important;
    gap: 0.25rem !important;
    width: 100% !important;
    min-width: 100% !important;
    box-sizing: border-box !important;
    padding: 1rem !important;
    border-radius: 14px !important;
    background: #4f46e5 !important;
    color: #fff !important;
    border: none !important;
    cursor: pointer !important;
}
[data-testid="stFileUploaderDropzone"] button span { display: none !important; }
[data-testid="stFileUploaderDropzone"] button::before {
    content: "📂  Upload Inventory CSV";
    font-size: 0.95rem;
    font-weight: 700;
}
[data-testid="stFileUploaderDropzone"] button::after {
    content: "CSV only · max 200 MB";
    font-size: 0.72rem;
    font-weight: 400;
    opacity: 0.75;
    letter-spacing: 0.02em;
}

/* ── Controls row (legacy, kept for other uses) ── */
.ctrl-label {
    font-size: 0.67rem;
    font-weight: 700;
    color: #718096;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-bottom: 0.15rem;
}

/* ── Section headers ── */
.sh { font-size: 0.9rem; font-weight: 700; color: #1a202c; margin: 0.6rem 0 0.4rem 0; }

/* ── Store cards ── */
.store-card {
    background: #fff; border: 1px solid #ddd6fe; border-radius: 16px;
    padding: 0.75rem 1rem; margin-bottom: 0.5rem;
    display: flex; justify-content: space-between; align-items: center;
    box-shadow: 0 1px 2px rgba(0,0,0,0.04);
}
.store-card .sname { font-weight: 600; color: #1a202c; font-size: 0.875rem; }
.store-card .smeta { font-size: 0.72rem; color: #718096; margin-top: 0.05rem; }
.store-card .sbadge {
    background: #ede9fe; color: #4f46e5;
    font-weight: 700; font-size: 0.77rem;
    padding: 0.2rem 0.6rem; border-radius: 999px;
    border: 1px solid #c4b5fd;
}

/* ── Buttons ── */
[data-testid="stDownloadButton"] button,
[data-testid="stButton"] button[kind="primary"] {
    background: #4f46e5 !important; color: #fff !important;
    border: none !important; border-radius: 12px !important; font-weight: 600 !important;
}

/* ── Alerts ── */
[data-testid="stAlert"],
[data-testid="stNotification"] { border-radius: 14px !important; }

/* ── Info/success/warning boxes ── */
div[data-testid="stAlert"] { border-radius: 14px !important; }

/* ── Divider ── */
hr { border-color: #ddd6fe !important; }

/* ── Welcome block ── */
.welcome-block {
    display: flex;
    flex-direction: column;
    justify-content: center;
    min-height: 220px;
    padding: 1rem 0;
}
.welcome-greeting {
    font-size: 3.8rem;
    font-weight: 800;
    color: #1a202c;
    letter-spacing: -0.04em;
    line-height: 1.05;
    margin-bottom: 0.75rem;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
}
.welcome-sub {
    font-size: 0.95rem;
    color: #64748b;
    line-height: 1.65;
    max-width: 480px;
}

/* ── KPI box ── */
.kpi-box {
    background: #fff;
    border: 1px solid #ddd6fe;
    border-radius: 20px;
    padding: 1.25rem 1.5rem;
    box-shadow: 0 2px 8px rgba(79,70,229,0.07);
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    /* tall enough to reach the bottom of the controls box on the left */
    min-height: 22rem;
}
.kpi-grid {
    flex: 1;
    align-content: center;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.75rem;
}
.kpi-box-title {
    font-size: 0.72rem;
    font-weight: 700;
    color: #94a3b8;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    margin-bottom: 1rem;
}
.kpi-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.75rem;
}
.kpi-item {
    background: #f8f7ff;
    border: 1px solid #ede9fe;
    border-radius: 14px;
    padding: 0.75rem 1rem;
    text-align: center;
}
.kpi-item.kpi-critical { background: #fff5f5; border-color: #fed7d7; }
.kpi-item.kpi-surplus  { background: #fffbeb; border-color: #fde68a; }
.kpi-item.kpi-optimal  { background: #f0fff4; border-color: #c6f6d5; }
.kpi-value {
    font-size: 2rem;
    font-weight: 800;
    color: #1a202c;
    line-height: 1;
    margin-bottom: 0.25rem;
}
.kpi-label {
    font-size: 0.72rem;
    font-weight: 600;
    color: #718096;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}
</style>
""", unsafe_allow_html=True)

# ── Dark-box styles — st.html injects directly into page DOM after Emotion ────
st.html("""
<style>
[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #3b1f8c !important;
    border: none !important;
    border-radius: 20px !important;
    box-shadow: 0 4px 16px rgba(59,31,140,0.25) !important;
    overflow: hidden !important;
}
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlock"],
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="column"] {
    background-color: transparent !important;
    background: transparent !important;
}
[data-testid="stVerticalBlockBorderWrapper"] [data-baseweb="select"] > div {
    background-color: rgba(255,255,255,0.15) !important;
    border-color: rgba(255,255,255,0.25) !important;
    border-radius: 12px !important;
    min-height: 2.8rem !important;
}
[data-testid="stVerticalBlockBorderWrapper"] [data-baseweb="select"] svg {
    fill: rgba(255,255,255,0.8) !important;
}
[data-testid="stVerticalBlockBorderWrapper"] .ctrl-label-dark {
    color: rgba(255,255,255,0.75) !important;
}
</style>
""")

# ── Banner ────────────────────────────────────────────────────────────────────
def cls(tab_id):
    return "active" if active == tab_id else ""

_company_initial = st.session_state.get("user_company", "?")[0].upper()
st.markdown(f"""
<div class="banner">
    <span class="banner-brand">🛍️ LocalMesh</span>
    <nav class="banner-nav">
        <a href="?tab=inventory&session={st.session_state.get('session_token','')}"  target="_self" class="{cls('inventory')}" >📊 Inventory Health</a>
        <a href="?tab=matchmaker&session={st.session_state.get('session_token','')}" target="_self" class="{cls('matchmaker')}">🤝 P2P Matchmaker</a>
        <a href="?tab=export&session={st.session_state.get('session_token','')}"     target="_self" class="{cls('export')}">💾 Export Report</a>
    </nav>
    <div class="banner-nav-mobile">
        <select onchange="window.location.href=this.value" aria-label="Navigate">
            <option value="?tab=inventory&session={st.session_state.get('session_token','')}"  {'selected' if active=='inventory'  else ''}>📊 Inventory Health</option>
            <option value="?tab=matchmaker&session={st.session_state.get('session_token','')}" {'selected' if active=='matchmaker' else ''}>🤝 P2P Matchmaker</option>
            <option value="?tab=export&session={st.session_state.get('session_token','')}"     {'selected' if active=='export'     else ''}>💾 Export Report</option>
        </select>
    </div>
    <span class="banner-badge">⚡ Hackathon Demo</span>
    <a href="?tab={active}&session={st.session_state.get('session_token','')}&profile=1" target="_self" class="profile-btn">
        <span style="background:#4f46e5;color:#fff;border-radius:50%;
                     width:22px;height:22px;display:inline-flex;
                     align-items:center;justify-content:center;
                     font-size:0.7rem;font-weight:800;">{_company_initial}</span>
        <span class="prof-label">{st.session_state.get("user_company","Profile")}</span>
    </a>
</div>
""", unsafe_allow_html=True)

# Open profile dialog when ?profile=1 is in the URL
if st.query_params.get("profile") == "1":
    profile_dialog()

# ── Unified two-column layout (welcome + controls left, KPI right) ────────────
left_col, right_col = st.columns([3, 2], gap="large")
upload_container = st.container()
st.divider()

# Left column: welcome text + controls (widgets declared first for data access)
with left_col:
    st.markdown(f"""
    <div class="welcome-block">
        <div class="welcome-greeting">Welcome,<br>{st.session_state.get("user_company", "User")} 👋</div>
        <div class="welcome-sub">Here's a live snapshot of your retail network's inventory health.
        Use the tabs above to drill into data, find local stock, or export your action plan.</div>
    </div>
    """, unsafe_allow_html=True)
    with st.container(border=True):
        ca, cb = st.columns(2, gap="large")
        with ca:
            st.markdown('<div class="ctrl-label-dark">🏪 Store Profile</div>', unsafe_allow_html=True)
            store_name = st.selectbox("Store", ["Downtown Books & Comics", "Neighborhood Hobby Shop", "Metro Boardgame Cafe"], label_visibility="collapsed")
        with cb:
            st.markdown('<div class="ctrl-label-dark">📅 Safety Stock Target (days)</div>', unsafe_allow_html=True)
            safety_stock_days = st.slider("Safety", 3, 21, 7, label_visibility="collapsed")

# Full-width upload button below both columns
with upload_container:
    st.markdown('<div class="upload-btn-gap"></div>', unsafe_allow_html=True)
    uploaded_file = st.file_uploader("CSV", type=["csv"], label_visibility="collapsed")

# ── Data — persist uploaded CSV across tab navigation ─────────────────────────
_tok = st.session_state.get("session_token", "")
_upload_path = UPLOADS_DIR / f"{_tok}.csv" if _tok else None

if uploaded_file is not None:
    # New file just uploaded — save to disk so it survives tab changes
    _csv_bytes = uploaded_file.read()
    if _upload_path:
        _upload_path.write_bytes(_csv_bytes)
    df = pd.read_csv(io.BytesIO(_csv_bytes))
elif _upload_path and _upload_path.exists():
    # Returning from another tab — restore previously uploaded CSV
    df = pd.read_csv(_upload_path)
else:
    df = load_default_data()

df = process_inventory(df, safety_stock_days)

n_critical = len(df[df["Status"] == "🚨 CRITICAL STOCKOUT RISK"])
n_surplus   = len(df[df["Status"] == "📦 SURPLUS / DEAD CAPITAL"])
n_optimal   = len(df[df["Status"] == "✅ OPTIMAL"])

# Right column: KPI box — height naturally matches left column
with right_col:
    st.markdown(f"""
    <div class="kpi-box">
        <div class="kpi-box-title">Inventory at a Glance</div>
        <div class="kpi-grid">
            <div class="kpi-item">
                <div class="kpi-value">{len(df)}</div>
                <div class="kpi-label">Total SKUs</div>
            </div>
            <div class="kpi-item kpi-critical">
                <div class="kpi-value">{n_critical}</div>
                <div class="kpi-label">🚨 Critical</div>
            </div>
            <div class="kpi-item kpi-surplus">
                <div class="kpi-value">{n_surplus}</div>
                <div class="kpi-label">📦 Surplus</div>
            </div>
            <div class="kpi-item kpi-optimal">
                <div class="kpi-value">{n_optimal}</div>
                <div class="kpi-label">✅ Optimal</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

# ── Inventory Health ──────────────────────────────────────────────────────────
if active == "inventory":
    st.markdown('<h1 style="font-size:2.2rem;font-weight:800;color:#1a202c;letter-spacing:-0.03em;margin:0 0 1rem 0;">Inventory Health</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sh">Status Distribution</p>', unsafe_allow_html=True)
    status_counts = (
        df["Status"]
        .value_counts()
        .rename({
            "🚨 CRITICAL STOCKOUT RISK": "Critical",
            "📦 SURPLUS / DEAD CAPITAL": "Surplus",
            "✅ OPTIMAL": "Optimal",
        })
        .reset_index()
    )
    status_counts.columns = ["Status", "Count"]
    st.vega_lite_chart(
        status_counts,
        {
            "height": 240,
            "background": "#ede9fe",
            "mark": {"type": "bar", "color": "#4f46e5", "cornerRadiusTopLeft": 6, "cornerRadiusTopRight": 6},
            "encoding": {
                "x": {"field": "Status", "type": "nominal", "axis": {"labelAngle": 0, "title": None, "labelFontSize": 12}},
                "y": {"field": "Count", "type": "quantitative", "axis": {"title": None, "gridColor": "#ddd6fe"}},
            },
            "config": {
                "background": "#ede9fe",
                "view": {"stroke": "transparent"},
                "axis": {"domainColor": "#ddd6fe", "tickColor": "#ddd6fe"},
            },
        },
        use_container_width=True,
    )

    a1, a2, a3 = st.columns(3)
    if n_critical: a1.error(f"**{n_critical} item{'s' if n_critical>1 else ''}** need restocking.")
    if n_surplus:  a2.warning(f"**{n_surplus} item{'s' if n_surplus>1 else ''}** can be offloaded.")
    if not n_critical and not n_surplus: a1.success("All items at healthy stock levels.")

    st.markdown('<p class="sh">Inventory Velocity Table</p>', unsafe_allow_html=True)
    display_df = df[["SKU","Product_Name","Current_Stock","Units_Sold_Last_30_Days",
                      "Daily_Velocity","Days_Remaining","Status","Suggested_Action_Qty"]
                   ].rename(columns={
        "Product_Name":"Product","Current_Stock":"In Stock",
        "Units_Sold_Last_30_Days":"Sold (30d)","Daily_Velocity":"Daily Sales",
        "Days_Remaining":"Days Left","Suggested_Action_Qty":"Action Qty"})
    st.dataframe(
        display_df.style.apply(highlight_critical, axis=1)
                        .format({"Daily Sales":"{:.2f}","Days Left":"{:.1f}"}),
        use_container_width=True, hide_index=True, height=290)
    st.caption("🔴 Red = fewer than 3 days of stock remaining.")

# ── P2P Matchmaker ────────────────────────────────────────────────────────────
elif active == "matchmaker":
    st.markdown('<h1 style="font-size:2.2rem;font-weight:800;color:#1a202c;letter-spacing:-0.03em;margin:0 0 1rem 0;">P2P Matchmaker</h1>', unsafe_allow_html=True)
    critical_items = df[df["Status"] == "🚨 CRITICAL STOCKOUT RISK"]
    if critical_items.empty:
        st.success("🎉 No critical stockouts right now.")
    else:
        selected = st.selectbox("Item to source:", critical_items["Product_Name"].tolist())
        row = critical_items[critical_items["Product_Name"] == selected].iloc[0]
        m1, m2, m3 = st.columns(3)
        m1.metric("Units on Hand",      int(row["Current_Stock"]))
        m2.metric("Days of Stock Left", f"{row['Days_Remaining']:.1f}")
        m3.metric("Units Needed",       int(row["Suggested_Action_Qty"]))

        st.markdown('<p class="sh">🏪 Nearby Partner Stores</p>', unsafe_allow_html=True)
        for p in [
            {"name":"Main Street Collectibles","stock":3, "distance":"0.8 miles"},
            {"name":"Uptown Books Annex",       "stock":6, "distance":"1.2 miles"},
            {"name":"Eastside Comics & More",   "stock":12,"distance":"3.4 miles"},
        ]:
            st.markdown(f"""
            <div class="store-card">
                <div><div class="sname">🏬 {p['name']}</div>
                     <div class="smeta">📍 {p['distance']} away</div></div>
                <div class="sbadge">{p['stock']} units</div>
            </div>""", unsafe_allow_html=True)

        if st.button("🚀 Request Transfer from Nearest Store", type="primary", use_container_width=True):
            ticket_id  = "TRF-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
            issued_at  = datetime.now().strftime("%B %d, %Y  %H:%M:%S")
            ticket = {
                "id":         ticket_id,
                "item":       selected,
                "qty":        int(row["Suggested_Action_Qty"]),
                "from_store": "Main Street Collectibles",
                "to_store":   store_name,
                "issued":     issued_at,
            }
            st.session_state["transfer_ticket"] = ticket
            save_request(
                ticket,
                user_email   = st.session_state.get("user_email", ""),
                user_company = st.session_state.get("user_company", ""),
            )
            # ── Email notification to the supplying store ────────────────────
            store_email = STORE_EMAILS.get(ticket["from_store"])
            if store_email:
                email_result = send_transfer_notification(
                    ticket,
                    to_email = store_email,
                    company  = st.session_state.get("user_company", ""),
                )
                st.session_state["last_email_result"] = email_result
            # top toast
            _er = st.session_state.get("last_email_result", {})
            _email_note = "📧 Notification emailed." if _er.get("ok") else ("⚠️ Email skipped." if _er else "")
            st.markdown(f"""
            <div class="top-toast">✅ Transfer for <strong>{selected}</strong> requested from <strong>Main Street Collectibles</strong>! {_email_note}</div>
            <style>
            .top-toast {{
                position: fixed;
                top: 1.25rem;
                left: 50%;
                transform: translateX(-50%);
                background: #16a34a;
                color: #fff;
                padding: 0.75rem 1.75rem;
                border-radius: 10px;
                font-size: 0.92rem;
                font-weight: 600;
                box-shadow: 0 4px 18px rgba(0,0,0,0.18);
                z-index: 99999;
                white-space: nowrap;
                animation: toastSlide 3s ease forwards;
            }}
            @keyframes toastSlide {{
                0%   {{ opacity: 0; top: 0.25rem; }}
                10%  {{ opacity: 1; top: 1.25rem; }}
                80%  {{ opacity: 1; top: 1.25rem; }}
                100% {{ opacity: 0; top: 0.25rem; }}
            }}
            </style>
            """, unsafe_allow_html=True)

        # ── Receipt modal (persists via session_state until closed) ───────────
        if "transfer_ticket" in st.session_state:
            receipt_dialog()

# ── Export ────────────────────────────────────────────────────────────────────
elif active == "export":
    st.markdown('<h1 style="font-size:2.2rem;font-weight:800;color:#1a202c;letter-spacing:-0.03em;margin:0 0 1rem 0;">Export Report</h1>', unsafe_allow_html=True)
    st.dataframe(df, use_container_width=True, hide_index=True, height=360)
    st.download_button(
        "📥 Download Rebalance Action Plan (CSV)",
        data=convert_df_to_csv(df),
        file_name="localmesh_rebalance_report.csv",
        mime="text/csv",
        use_container_width=True,
    )
