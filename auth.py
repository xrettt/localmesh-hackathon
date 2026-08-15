import hashlib
import json
from pathlib import Path

import streamlit as st

USERS_FILE = Path("users.json")


# ── Persistence ───────────────────────────────────────────────────────────────

def _load_users() -> dict:
    if USERS_FILE.exists():
        return json.loads(USERS_FILE.read_text())
    return {}


def _save_users(users: dict) -> None:
    USERS_FILE.write_text(json.dumps(users, indent=2))


def _hash(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


# ── Public API ────────────────────────────────────────────────────────────────

def register(company: str, store: str, email: str, password: str):
    """Return (ok: bool, message: str)."""
    if not company.strip():
        return False, "Please enter your company name."
    if not store.strip():
        return False, "Please enter your store name."
    if "@" not in email or "." not in email:
        return False, "Please enter a valid email address."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    users = _load_users()
    if email.lower() in users:
        return False, "An account with this email already exists. Try logging in."
    users[email.lower()] = {
        "company":  company.strip(),
        "store":    store.strip(),
        "password": _hash(password),
    }
    _save_users(users)
    return True, {"company": company.strip(), "store": store.strip()}


def login(email: str, password: str):
    """Return (ok: bool, dict_or_error)."""
    users = _load_users()
    record = users.get(email.lower())
    if not record:
        return False, "No account found with that email."
    if record["password"] != _hash(password):
        return False, "Incorrect password."
    return True, {
        "company": record["company"],
        "store":   record.get("store", record["company"]),
    }


# ── Auth gate (call once at top of app.py) ────────────────────────────────────

def require_auth() -> None:
    """
    Show the sign-up / login page and st.stop() until the user is authenticated.
    Sets st.session_state.authenticated, .user_company, .user_email on success.
    """
    if st.session_state.get("authenticated"):
        return  # already in — let the app render

    # ── Page CSS (matches main app palette) ──────────────────────────────────
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    html, body, [data-testid], button, input { font-family: 'Plus Jakarta Sans', sans-serif !important; }

    [data-testid="stSidebar"], [data-testid="collapsedControl"],
    [data-testid="stHeader"], #MainMenu, footer { display: none !important; }

    html, body,
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"],
    [data-testid="stMainBlockContainer"],
    section.main { background: #ede9fe !important; }

    [data-testid="stMain"] { padding-top: 0 !important; }
    [data-testid="stMainBlockContainer"] {
        max-width: 480px !important;
        padding-top: 5rem !important;
    }

    /* Input fields */
    [data-testid="stTextInput"] input {
        border-radius: 10px !important;
        border: 1.5px solid #ddd6fe !important;
        padding: 0.65rem 0.9rem !important;
        font-size: 0.92rem !important;
        background: #fff !important;
    }
    [data-testid="stTextInput"] input:focus {
        border-color: #4f46e5 !important;
        box-shadow: 0 0 0 3px rgba(79,70,229,0.15) !important;
    }

    /* Primary button */
    [data-testid="stButton"] > button[kind="primary"] {
        background: #4f46e5 !important;
        color: #fff !important;
        border: none !important;
        border-radius: 12px !important;
        padding: 0.7rem 1rem !important;
        font-size: 0.95rem !important;
        font-weight: 700 !important;
        width: 100% !important;
        margin-top: 0.5rem !important;
    }
    [data-testid="stButton"] > button[kind="primary"]:hover {
        background: #4338ca !important;
    }

    /* Tab styling */
    [data-testid="stTabs"] [data-baseweb="tab-list"] {
        background: #f5f3ff !important;
        border-radius: 12px !important;
        padding: 4px !important;
        gap: 4px !important;
        border-bottom: none !important;
    }
    [data-testid="stTabs"] [data-baseweb="tab"] {
        border-radius: 9px !important;
        font-weight: 600 !important;
        font-size: 0.9rem !important;
        color: #718096 !important;
        padding: 0.45rem 1.5rem !important;
    }
    [data-testid="stTabs"] [aria-selected="true"] {
        background: #fff !important;
        color: #4f46e5 !important;
        box-shadow: 0 1px 4px rgba(79,70,229,0.15) !important;
    }
    </style>
    """, unsafe_allow_html=True)

    # ── Logo / hero ───────────────────────────────────────────────────────────
    st.markdown("""
    <div style="text-align:center;margin-bottom:2rem;">
        <div style="font-size:2.2rem;margin-bottom:0.5rem;">🛍️</div>
        <div style="font-size:1.75rem;font-weight:800;color:#1a202c;letter-spacing:-0.03em;">LocalMesh</div>
        <div style="font-size:0.85rem;color:#94a3b8;margin-top:0.35rem;font-weight:500;letter-spacing:0.01em;">
            Inventory rebalancing for local retail networks
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Card wrapper ──────────────────────────────────────────────────────────
    with st.container(border=True):
        tab_signup, tab_login = st.tabs(["Sign Up", "Log In"])

        # ── Sign Up ───────────────────────────────────────────────────────────
        with tab_signup:
            st.markdown("""
            <div style="padding:0.6rem 0 0.9rem 0;">
                <div style="font-size:1.1rem;font-weight:700;color:#1a202c;">Create your account</div>
                <div style="font-size:0.82rem;color:#94a3b8;margin-top:0.2rem;">
                    Get your team set up in under a minute.
                </div>
            </div>
            """, unsafe_allow_html=True)

            company  = st.text_input("Company name", placeholder="e.g. Eastside Comics LLC", key="su_company")
            store_su = st.text_input("Store name", placeholder="e.g. Eastside Comics – Downtown", key="su_store")
            email_su = st.text_input("Email", placeholder="you@yourcompany.com", key="su_email")
            pw_su    = st.text_input("Password", type="password", placeholder="At least 6 characters", key="su_pw")

            if st.button("Get started", type="primary", key="su_btn"):
                ok, result = register(company, store_su, email_su, pw_su)
                if ok:
                    st.session_state.authenticated = True
                    st.session_state.user_company  = result["company"]
                    st.session_state.user_store    = result["store"]
                    st.session_state.user_email    = email_su.lower()
                    st.rerun()
                else:
                    st.error(result)

            st.markdown("""
            <p style="font-size:0.74rem;color:#cbd5e0;text-align:center;margin-top:1rem;line-height:1.5;">
                By creating an account you agree to use LocalMesh responsibly.
            </p>""", unsafe_allow_html=True)

        # ── Log In ────────────────────────────────────────────────────────────
        with tab_login:
            st.markdown("""
            <div style="padding:0.6rem 0 0.9rem 0;">
                <div style="font-size:1.1rem;font-weight:700;color:#1a202c;">Welcome back</div>
                <div style="font-size:0.82rem;color:#94a3b8;margin-top:0.2rem;">
                    Sign in to continue to your dashboard.
                </div>
            </div>
            """, unsafe_allow_html=True)

            email_li = st.text_input("Email", placeholder="you@yourcompany.com", key="li_email")
            pw_li    = st.text_input("Password", type="password", placeholder="Your password", key="li_pw")

            if st.button("Sign in", type="primary", key="li_btn"):
                ok, result = login(email_li, pw_li)
                if ok:
                    st.session_state.authenticated = True
                    st.session_state.user_company  = result["company"]
                    st.session_state.user_store    = result["store"]
                    st.session_state.user_email    = email_li.lower()
                    st.rerun()
                else:
                    st.error(result)

    st.stop()
