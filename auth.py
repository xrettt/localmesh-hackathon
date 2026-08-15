import hashlib
import json
import secrets
from pathlib import Path

import streamlit as st

USERS_FILE    = Path("users.json")
SESSIONS_FILE = Path("sessions.json")


# ── Session store ─────────────────────────────────────────────────────────────

def _load_sessions() -> dict:
    if SESSIONS_FILE.exists():
        return json.loads(SESSIONS_FILE.read_text())
    return {}


def _save_sessions(sessions: dict) -> None:
    SESSIONS_FILE.write_text(json.dumps(sessions, indent=2))


def create_session(email: str, record: dict) -> str:
    """Persist a new session token and return it."""
    token = secrets.token_urlsafe(16)
    sessions = _load_sessions()
    sessions[token] = {
        "email":   email.lower(),
        "company": record["company"],
        "store":   record.get("store", record["company"]),
    }
    _save_sessions(sessions)
    return token


def delete_session(token: str) -> None:
    """Remove a session token so it can no longer be used."""
    sessions = _load_sessions()
    sessions.pop(token, None)
    _save_sessions(sessions)


def _restore_from_token(token: str) -> bool:
    """Populate st.session_state from a saved token. Returns True on success."""
    data = _load_sessions().get(token)
    if not data:
        return False
    st.session_state.authenticated = True
    st.session_state.user_company  = data["company"]
    st.session_state.user_store    = data["store"]
    st.session_state.user_email    = data["email"]
    st.session_state.session_token = token
    return True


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

    # ── Restore session from URL token (synchronous, no cookies needed) ────────
    token = st.query_params.get("session", "")
    if token and _restore_from_token(token):
        return  # session restored — let the app render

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

    /* Password toggle — push text off-screen, show SVG as background image.
       This avoids touching React-managed DOM nodes (no innerHTML swaps). */
    [data-testid="stTextInput"] button {
        text-indent: -9999px !important;
        overflow: hidden !important;
        border: none !important;
        box-shadow: none !important;
        background-color: transparent !important;
        background-repeat: no-repeat !important;
        background-position: center !important;
        background-size: 18px 18px !important;
        width: 32px !important;
        height: 32px !important;
        cursor: pointer !important;
        flex-shrink: 0 !important;
    }
    /* Eye-open: password is hidden → click to reveal */
    [data-testid="stTextInput"]:has(input[type="password"]) button {
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='%236b7280' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z'/%3E%3Ccircle cx='12' cy='12' r='3'/%3E%3C/svg%3E") !important;
    }
    /* Eye-slash: password is visible → click to hide */
    [data-testid="stTextInput"]:has(input[type="text"]) button {
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='%236b7280' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24'/%3E%3Cline x1='1' y1='1' x2='23' y2='23'/%3E%3C/svg%3E") !important;
    }

    /* Primary button — no surrounding white box */
    [data-testid="stButton"] {
        background: transparent !important;
    }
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
        box-shadow: none !important;
    }
    [data-testid="stButton"] > button[kind="primary"]:hover {
        background: #4338ca !important;
    }

    /* Tab styling — strip ALL outlines/borders from the tab switcher */
    [data-testid="stTabs"],
    [data-testid="stTabs"] > div,
    [data-testid="stTabs"] [data-baseweb="tab-list"],
    [data-testid="stTabs"] [data-baseweb="tab-border"],
    [data-testid="stTabs"] [data-baseweb="tab-highlight"],
    [data-testid="stTabs"] [role="tabpanel"] {
        border: none !important;
        outline: none !important;
        box-shadow: none !important;
    }
    [data-testid="stTabs"] [data-baseweb="tab-border"],
    [data-testid="stTabs"] [data-baseweb="tab-highlight"] { display: none !important; }
    [data-testid="stTabs"] [data-baseweb="tab-list"] {
        background: #f5f3ff !important;
        border-radius: 12px !important;
        padding: 4px !important;
        gap: 4px !important;
    }
    [data-testid="stTabs"] [data-baseweb="tab"],
    [data-testid="stTabs"] [data-baseweb="tab"]:focus,
    [data-testid="stTabs"] [data-baseweb="tab"]:focus-visible,
    [data-testid="stTabs"] [data-baseweb="tab"]:hover {
        border-radius: 9px !important;
        font-weight: 600 !important;
        font-size: 0.9rem !important;
        color: #718096 !important;
        padding: 0.45rem 1.5rem !important;
        border: none !important;
        outline: none !important;
        box-shadow: none !important;
    }
    [data-testid="stTabs"] [aria-selected="true"] {
        background: transparent !important;
        color: #4f46e5 !important;
        box-shadow: none !important;
    }
    [data-testid="stTabs"] [data-baseweb="tab"]:active,
    [data-testid="stTabs"] [data-baseweb="tab"]:active:focus,
    [data-testid="stTabs"] [aria-selected="true"]:active {
        background: transparent !important;
        box-shadow: none !important;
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
    with st.container(border=False):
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
                    tok = create_session(email_su.lower(), result)
                    st.session_state.authenticated = True
                    st.session_state.user_company  = result["company"]
                    st.session_state.user_store    = result["store"]
                    st.session_state.user_email    = email_su.lower()
                    st.session_state.session_token = tok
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
                    tok = create_session(email_li.lower(), result)
                    st.session_state.authenticated = True
                    st.session_state.user_company  = result["company"]
                    st.session_state.user_store    = result["store"]
                    st.session_state.user_email    = email_li.lower()
                    st.session_state.session_token = tok
                    st.rerun()
                else:
                    st.error(result)


    st.stop()
