import pandas as pd
import streamlit as st
from utils import convert_df_to_csv, load_default_data, process_inventory, highlight_critical

st.set_page_config(
    page_title="LocalMesh — Retail Rebalancer",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Active tab ────────────────────────────────────────────────────────────────
active = st.query_params.get("tab", "inventory")

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* Hide Streamlit chrome */
[data-testid="stSidebar"],
[data-testid="collapsedControl"],
[data-testid="stHeader"],
#MainMenu, footer { display: none !important; visibility: hidden !important; }

/* Uniform background */
html, body,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMainBlockContainer"],
section.main { background: #f0f2f8 !important; }

/* Remove Streamlit default top padding */
[data-testid="stMain"]             { padding-top: 0 !important; }
[data-testid="stMainBlockContainer"] { padding-top: 60px !important; padding-bottom: 1rem !important; }

/* ── Banner ── */
.banner {
    position: fixed;
    top: 0; left: 0; right: 0;
    z-index: 9999;
    height: 56px;
    background: linear-gradient(90deg, #1a1f36 0%, #2d3561 100%);
    box-shadow: 0 2px 8px rgba(0,0,0,0.25);
    display: flex;
    align-items: center;
    padding: 0 1.75rem;
    gap: 0;
}
.banner-brand {
    font-size: 1rem;
    font-weight: 800;
    color: #fff;
    letter-spacing: -0.02em;
    white-space: nowrap;
    margin-right: 2rem;
    text-decoration: none;
}
.banner-tagline { font-size: 0.72rem; color: #94a3b8; font-weight: 400; }
.banner-nav { display: flex; align-items: stretch; height: 56px; flex: 1; }
.banner-nav a {
    display: flex;
    align-items: center;
    padding: 0 1.1rem;
    font-size: 0.8rem;
    font-weight: 600;
    color: #94a3b8;
    text-decoration: none;
    border-bottom: 3px solid transparent;
    transition: color 0.15s, border-color 0.15s;
    white-space: nowrap;
    cursor: pointer;
}
.banner-nav a:hover  { color: #fff; border-bottom-color: rgba(255,255,255,0.25); }
.banner-nav a.active { color: #fff; border-bottom-color: #818cf8; }
.banner-badge {
    margin-left: auto;
    background: rgba(255,255,255,0.1);
    color: #e2e8f0;
    font-size: 0.68rem;
    font-weight: 600;
    padding: 0.2rem 0.65rem;
    border-radius: 999px;
    border: 1px solid rgba(255,255,255,0.15);
    white-space: nowrap;
}

/* ── Metric cards ── */
[data-testid="metric-container"] {
    background: #fff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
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

/* ── Controls row ── */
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
    background: #fff; border: 1px solid #e2e8f0; border-radius: 10px;
    padding: 0.75rem 1rem; margin-bottom: 0.5rem;
    display: flex; justify-content: space-between; align-items: center;
    box-shadow: 0 1px 2px rgba(0,0,0,0.04);
}
.store-card .sname { font-weight: 600; color: #1a202c; font-size: 0.875rem; }
.store-card .smeta { font-size: 0.72rem; color: #718096; margin-top: 0.05rem; }
.store-card .sbadge {
    background: #ebf8ff; color: #2b6cb0;
    font-weight: 700; font-size: 0.77rem;
    padding: 0.2rem 0.6rem; border-radius: 999px;
}

/* ── Download button ── */
[data-testid="stDownloadButton"] button {
    background: #4f46e5 !important; color: #fff !important;
    border: none !important; border-radius: 8px !important; font-weight: 600 !important;
}

[data-testid="stAlert"] { border-radius: 10px; }
</style>
""", unsafe_allow_html=True)

# ── Banner ────────────────────────────────────────────────────────────────────
def cls(tab_id):
    return "active" if active == tab_id else ""

st.markdown(f"""
<div class="banner">
    <span class="banner-brand">🛍️ LocalMesh <span class="banner-tagline"> · Cross-Store Retail Rebalancer</span></span>
    <nav class="banner-nav">
        <a class="{cls('inventory')}"  onclick="window.location.href='?tab=inventory';  return false;">📊 Inventory Health</a>
        <a class="{cls('matchmaker')}" onclick="window.location.href='?tab=matchmaker'; return false;">🤝 P2P Matchmaker</a>
        <a class="{cls('export')}"     onclick="window.location.href='?tab=export';     return false;">💾 Export Report</a>
    </nav>
    <span class="banner-badge">⚡ Hackathon Demo</span>
</div>
""", unsafe_allow_html=True)

# ── Controls ──────────────────────────────────────────────────────────────────
c1, c2, c3, c4 = st.columns([2, 2, 1, 1], gap="medium")
with c1:
    st.markdown('<div class="ctrl-label">🏪 Store Profile</div>', unsafe_allow_html=True)
    store_name = st.selectbox("Store", ["Downtown Books & Comics", "Neighborhood Hobby Shop", "Metro Boardgame Cafe"], label_visibility="collapsed")
with c2:
    st.markdown('<div class="ctrl-label">📅 Safety Stock Target (days)</div>', unsafe_allow_html=True)
    safety_stock_days = st.slider("Safety", 3, 21, 7, label_visibility="collapsed")
with c3:
    st.markdown('<div class="ctrl-label">📂 Upload CSV</div>', unsafe_allow_html=True)
    uploaded_file = st.file_uploader("CSV", type=["csv"], label_visibility="collapsed")
with c4:
    st.markdown('<div class="ctrl-label">&nbsp;</div>', unsafe_allow_html=True)
    st.caption("Demo data" if uploaded_file is None else "✅ CSV loaded")

# ── Data ──────────────────────────────────────────────────────────────────────
df = pd.read_csv(uploaded_file) if uploaded_file else load_default_data()
df = process_inventory(df, safety_stock_days)

n_critical = len(df[df["Status"] == "🚨 CRITICAL STOCKOUT RISK"])
n_surplus   = len(df[df["Status"] == "📦 SURPLUS / DEAD CAPITAL"])
n_optimal   = len(df[df["Status"] == "✅ OPTIMAL"])

# ── KPIs ──────────────────────────────────────────────────────────────────────
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total SKUs",    len(df))
k2.metric("🚨 Critical",   n_critical, delta=f"-{n_critical} need action" if n_critical else None, delta_color="inverse")
k3.metric("📦 Surplus",    n_surplus,  delta=f"{n_surplus} to offload"    if n_surplus  else None, delta_color="inverse")
k4.metric("✅ Optimal",    n_optimal)

st.divider()

# ── Inventory Health ──────────────────────────────────────────────────────────
if active == "inventory":
    st.markdown('<p class="sh">Status Distribution</p>', unsafe_allow_html=True)
    status_counts = df["Status"].value_counts().rename({
        "🚨 CRITICAL STOCKOUT RISK": "Critical",
        "📦 SURPLUS / DEAD CAPITAL": "Surplus",
        "✅ OPTIMAL": "Optimal",
    })
    st.bar_chart(status_counts, color="#4f46e5", height=240, use_container_width=True)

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
            st.success(f"✅ Transfer for **{selected}** sent to **Main Street Collectibles**! Courier ticket generated.")

# ── Export ────────────────────────────────────────────────────────────────────
elif active == "export":
    st.dataframe(df, use_container_width=True, hide_index=True, height=360)
    st.download_button(
        "📥 Download Rebalance Action Plan (CSV)",
        data=convert_df_to_csv(df),
        file_name="localmesh_rebalance_report.csv",
        mime="text/csv",
        use_container_width=True,
    )
