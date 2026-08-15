---
name: Streamlit CookieManager first-render timing
description: extra-streamlit-components CookieManager returns None on the very first render of a new session; must force one rerun before reading cookie values.
---

# Streamlit CookieManager First-Render Timing

## The Rule
`extra_streamlit_components.CookieManager.get()` always returns `None` on the first render of a new Streamlit session. You must trigger one `st.rerun()` before reading cookies.

## Why
The CookieManager renders a hidden iframe component and sends a request to the browser to fetch cookie values. This round-trip is async — the response only arrives on the next Streamlit render cycle.

## How to Apply
Use a session-state flag to gate the cookie read:

```python
cm = stx.CookieManager(key="...")
if not st.session_state.get("_cookie_ready"):
    st.session_state["_cookie_ready"] = True
    st.rerun()  # one-time rerun; on next render cookies are populated

saved = cm.get("my_cookie")  # now reliably returns the value or None
```

This pattern applies any time you use CookieManager for auth gates or session restore in a Streamlit app where page navigation triggers new sessions (e.g. `<a href>` links in HTML banners).
