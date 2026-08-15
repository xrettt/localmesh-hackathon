---
name: Streamlit cookie auth — use st.context.cookies, not extra-streamlit-components
description: How to reliably read/write auth cookies in Streamlit without async timing issues.
---

# Streamlit Cookie Auth

## The Rule
Use `st.context.cookies.get("name")` to **read** cookies and a JS snippet via `st.components.v1.html()` to **write** them. Do NOT use `extra-streamlit-components` CookieManager for auth gates.

## Why
`extra_streamlit_components.CookieManager` fetches cookies asynchronously over WebSocket — it always returns `None` on the first render of a new session. No rerun workaround reliably fixes this because the rerun can race ahead of the browser's response.

`st.context.cookies` reads from the HTTP request headers synchronously — available the instant a new session starts. Nav links cause a fresh HTTP request, so the auth cookie is always present when `require_auth()` runs.

## How to Apply

**Reading (synchronous, always reliable):**
```python
saved_email = st.context.cookies.get("lm_session_email")
```

**Writing after login (JS sets cookie on parent frame):**
```python
import streamlit.components.v1 as components
def _set_cookie(email: str, days: int = 30) -> None:
    max_age = days * 24 * 3600
    components.html(
        f"<script>window.parent.document.cookie="
        f"'lm_session_email={email}; path=/; max-age={max_age}; SameSite=Lax';"
        f"</script>",
        height=0,
    )
```

Available from Streamlit 1.37+; confirmed working on 1.61.
