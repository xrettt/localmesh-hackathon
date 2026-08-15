import pandas as pd
import streamlit as st
from utils import convert_df_to_csv, load_default_data, process_inventory, highlight_critical

st.set_page_config(
    page_title="LocalMesh — Retail Rebalancer",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Active tab from URL ───────────────────────────────────────────────────────
active_tab = st.query_params.get("tab", "inventory")

# ── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    /* ── Reset & base ── */
    [data-testid="stSidebar"],
    [data-testid="collapsedControl"] { display: none !important; }
    [data-testid="stHeader"]         { display: none !important; }

    html, body,
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"],
    [data-testid="stMainBlockContainer"],
    section.main { background: #f0f2f8 !important; }

    [data-testid="stMain"] { padding-top: 4.5rem !important; }

    /* ── Top banner ── */
    .top-banner {
        position: fixed;
        top: 0; left: 0; right: 0;
        z-index: 9999;
        background: linear-gradient(90deg, #1a1f36 0%, #2d3561 100%);
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0 2rem;
        height: 60px;
        box-shadow: 0 2px 12px rgba(0,0,0,0.18);
    }
    .top-banner .brand {
        display: flex;
        align-items: center;
        gap: 0.6rem;
        font-size: 1.1rem;
        font-weight: 800;
        color: #ffffff;
        letter-spacing: -0.02em;
        white-space: nowrap;
        text-decoration: none;
    }
    .top-banner .tagline {
        font-size: 0.78rem;
        color: #a0aec0;
        font-weight: 400;
    }
    .top-banner nav {
        display: flex;
        align-items: center;
        gap: 0.25rem;
        height: 100%;
    }
    .top-banner nav a {
        display: flex;
        align-items: center;
        height: 100%;
        padding: 0 1rem;
        font-size: 0.825rem;
        font-weight: 600;
        color: #a0aec0;
        text-decoration: none;
        border-bottom: 3px solid transparent;
        transition: color 0.15s, border-color 0.15s;
        white-space: nowrap;
    }
    .top-banner nav a:hover  { color: #ffffff; border-bottom-color: rgba(255,255,255,0.3); }
    .top-banner nav a.active { color: #ffffff; border-bottom-color: #818cf8; }
    .top-banner .badge {
        background: rgba(255,255,255,0.12);
        color: #e2e8f0;
        font-size: 0.72rem;
        font-weight: 600;
        padding: 0.25rem 0.75rem;
        border-radius: 999px;
        border: 1px solid rgba(255,255,255,0.15);
        letter-spacing: 0.03em;
        white-space: nowrap;
    }

    /* ── Page title ── */
    .page-title { margin-bottom: 1.5rem; }
    .page-title h2 {
        font-size: 1.5rem; font-weight: 800;
        color: #1a202c; margin: 0 0 0.2rem 0; letter-spacing: -0.02em;
    }
    .page-title p { font-size: 0.875rem; color: #718096; margin: 0; }

    /* ── Metric cards ── */
    [data-testid="metric-container"] {
        background: #ffffff; border: 1px solid #e2e8f0;
        border-radius: 12px; padding: 1rem 1.25rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.06);
    }
    [data-testid="stMetricLabel"] {
        font-size: 0.75rem !important; color: #718096 !important;
        text-transform: uppercase; letter-spacing: 0.05em;
    }
    [data-testid="stMetricValue"] {
        font-size: 2rem !important; font-weight: 700 !important; color: #1a202c !important;
    }

    /* ── Control bar ── */
    .control-bar {
        background: #ffffff; border: 1px solid #e2e8f0;
        border-radius: 14px; padding: 1.1rem 1.5rem;
        margin-bottom: 1.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    .control-bar-label {
        font-size: 0.7rem; font-weight: 700; color: #718096;
        text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 0.3rem;
    }

    /* ── Section headers ── */
    .section-header {
        font-size: 1rem; font-weight: 700; color: #1a202c;
        margin: 1.25rem 0 0.6rem 0; letter-spacing: -0.01em;
    }

    /* ── Partner store cards ── */
    .store-card {
        background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px;
        padding: 1rem 1.25rem; margin-bottom: 0.75rem;
        display: flex; justify-content: space-between; align-items: center;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    .store-card .name { font-weight: 600; color: #1a202c; font-size: 0.95rem; }
    .store-card .meta { font-size: 0.8rem; color: #718096; margin-top: 0.15rem; }
    .store-card .badge {
        background: #ebf8ff; color: #2b6cb0; font-weight: 700;
        font-size: 0.85rem; padding: 0.3rem 0.75rem; border-radius: 999px;
    }

    /* ── Download button ── */
    [data-testid="stDownloadButton"] button {
        background: #4f46e5; color: white; border: none;
        border-radius: 8px; font-weight: 600; padding: 0.6rem 1.25rem;
    }
    [data-testid="stDownloadButton"] button:hover { background: #4338ca; }

    /* ── Misc ── */
    [data-testid="stAlert"] { border-radius: 10px; }
    #MainMenu, footer { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Top Banner with nav ───────────────────────────────────────────────────────
def nav_class(tab_id):
    return "active" if active_tab == tab_id else ""

st.markdown(
    f"""
    <div class="top-banner">
        <div class="brand">
            🛍️&nbsp; LocalMesh
            <span class="tagline">Cross-Store Retail Rebalancing Engine</span>
        </div>
        <nav>
            <a href="?tab=inventory" class="{nav_class('inventory')}">📊 Inventory Health</a>
            <a href="?tab=matchmaker" class="{nav_class('matchmaker')}">🤝 P2P Matchmaker</a>
            <a href="?tab=export" class="{nav_class('export')}">💾 Export Report</a>
        </nav>
        <div class="badge">⚡ Hackathon Demo</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── Page title ────────────────────────────────────────────────────────────────
titles = {
    "inventory":  ("Inventory Dashboard",   "Monitor stock health, flag critical items, and coordinate local transfers across your retail network."),
    "matchmaker": ("P2P Matchmaker",         "Find surplus stock at neighboring stores and request fast local transfers."),
    "export":     ("Export Report",          "Download your full inventory action plan as a CSV."),
}
h2, sub = titles.get(active_tab, titles["inventory"])
st.markdown(
    f'<div class="page-title"><h2>{h2}</h2><p>{sub}</p></div>',
    unsafe_allow_html=True,
)

# ── Inline Control Bar ────────────────────────────────────────────────────────
with st.container():
    st.markdown('<div class="control-bar">', unsafe_allow_html=True)
    ctrl1, ctrl2, ctrl3, ctrl4 = st.columns([2, 2, 1, 1], gap="large")

    with ctrl1:
        st.markdown('<div class="control-bar-label">🏪 Store Profile</div>', unsafe_allow_html=True)
        store_name = st.selectbox(
            "Store Profile",
            ["Downtown Books & Comics", "Neighborhood Hobby Shop", "Metro Boardgame Cafe"],
            label_visibility="collapsed",
        )

    with ctrl2:
        st.markdown('<div class="control-bar-label">📅 Safety Stock Target (days)</div>', unsafe_allow_html=True)
        safety_stock_days = st.slider(
            "Safety Stock Target",
            min_value=3, max_value=21, value=7,
            label_visibility="collapsed",
            help="Items below this many days of remaining stock are flagged as critical.",
        )

    with ctrl3:
        st.markdown('<div class="control-bar-label">📂 Upload CSV</div>', unsafe_allow_html=True)
        uploaded_file = st.file_uploader(
            "Upload CSV",
            type=["csv"],
            label_visibility="collapsed",
            help="Expected columns: SKU, Product_Name, Current_Stock, Units_Sold_Last_30_Days, Unit_Cost_USD",
        )

    with ctrl4:
        st.markdown('<div class="control-bar-label">&nbsp;</div>', unsafe_allow_html=True)
        if uploaded_file is None:
            st.info("Using demo data")
        else:
            st.success("CSV loaded ✓")

    st.markdown('</div>', unsafe_allow_html=True)

# ── Load & process data ───────────────────────────────────────────────────────
df = pd.read_csv(uploaded_file) if uploaded_file is not None else load_default_data()
df = process_inventory(df, safety_stock_days)

n_critical = len(df[df["Status"] == "🚨 CRITICAL STOCKOUT RISK"])
n_surplus   = len(df[df["Status"] == "📦 SURPLUS / DEAD CAPITAL"])
n_optimal   = len(df[df["Status"] == "✅ OPTIMAL"])

# ── KPI row ───────────────────────────────────────────────────────────────────
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total SKUs", len(df))
k2.metric("🚨 Critical Stockouts", n_critical,
          delta=f"-{n_critical} need action" if n_critical else None, delta_color="inverse")
k3.metric("📦 Surplus Items", n_surplus,
          delta=f"{n_surplus} to offload" if n_surplus else None, delta_color="inverse")
k4.metric("✅ Optimal", n_optimal)

st.markdown("<br>", unsafe_allow_html=True)

# ── Page: Inventory Health ────────────────────────────────────────────────────
if active_tab == "inventory":
    st.markdown('<p class="section-header">Status Distribution</p>', unsafe_allow_html=True)

    status_counts = df["Status"].value_counts().rename({
        "🚨 CRITICAL STOCKOUT RISK": "Critical",
        "📦 SURPLUS / DEAD CAPITAL": "Surplus",
        "✅ OPTIMAL":                "Optimal",
    })
    st.bar_chart(status_counts, color="#4f46e5", height=300, use_container_width=True)

    alert_cols = st.columns(3)
    with alert_cols[0]:
        if n_critical:
            st.error(f"**{n_critical} item{'s' if n_critical > 1 else ''}** need urgent restocking. Use P2P Matchmaker to source locally.")
    with alert_cols[1]:
        if n_surplus:
            st.warning(f"**{n_surplus} item{'s' if n_surplus > 1 else ''}** have excess stock that can be offloaded.")
    with alert_cols[2]:
        if n_critical == 0 and n_surplus == 0:
            st.success("All items are within healthy stock levels.")

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<p class="section-header">Inventory Velocity Table</p>', unsafe_allow_html=True)

    display_df = df[[
        "SKU", "Product_Name", "Current_Stock", "Units_Sold_Last_30_Days",
        "Daily_Velocity", "Days_Remaining", "Status", "Suggested_Action_Qty",
    ]].rename(columns={
        "Product_Name":            "Product",
        "Current_Stock":           "In Stock",
        "Units_Sold_Last_30_Days": "Sold (30d)",
        "Daily_Velocity":          "Daily Sales",
        "Days_Remaining":          "Days Left",
        "Suggested_Action_Qty":    "Action Qty",
    })

    st.dataframe(
        display_df.style
            .apply(highlight_critical, axis=1)
            .format({"Daily Sales": "{:.2f}", "Days Left": "{:.1f}"}),
        use_container_width=True, hide_index=True, height=320,
    )
    st.caption("🔴 Red rows = fewer than 3 days of stock remaining.")

# ── Page: P2P Matchmaker ──────────────────────────────────────────────────────
elif active_tab == "matchmaker":
    critical_items = df[df["Status"] == "🚨 CRITICAL STOCKOUT RISK"]

    if critical_items.empty:
        st.success("🎉 No items are at critical stockout risk right now. Check back after your next inventory cycle.")
    else:
        selected_sku = st.selectbox(
            "Which item do you need to source?",
            critical_items["Product_Name"].tolist(),
        )
        item_row = critical_items[critical_items["Product_Name"] == selected_sku].iloc[0]

        m1, m2, m3 = st.columns(3)
        m1.metric("Units on Hand",      int(item_row["Current_Stock"]))
        m2.metric("Days of Stock Left", f"{item_row['Days_Remaining']:.1f}")
        m3.metric("Units Needed",       int(item_row["Suggested_Action_Qty"]))

        st.markdown("##### 🏪 Nearby Partner Stores with Available Stock")

        for p in [
            {"name": "Main Street Collectibles", "stock": 3,  "distance": "0.8 miles"},
            {"name": "Uptown Books Annex",        "stock": 6,  "distance": "1.2 miles"},
            {"name": "Eastside Comics & More",    "stock": 12, "distance": "3.4 miles"},
        ]:
            st.markdown(
                f"""
                <div class="store-card">
                    <div>
                        <div class="name">🏬 {p['name']}</div>
                        <div class="meta">📍 {p['distance']} away</div>
                    </div>
                    <div class="badge">{p['stock']} units available</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🚀 Request Transfer from Nearest Store", type="primary", use_container_width=True):
            st.success(
                f"✅ Transfer request for **{selected_sku}** sent to **Main Street Collectibles (0.8 miles)**! "
                "A local courier pickup ticket has been generated."
            )

# ── Page: Export ──────────────────────────────────────────────────────────────
elif active_tab == "export":
    st.markdown(
        "Export the full inventory analysis — including status flags and suggested "
        "transfer quantities — as a CSV you can share with your team or import into your POS system."
    )
    st.dataframe(df, use_container_width=True, hide_index=True, height=320)
    st.markdown("<br>", unsafe_allow_html=True)
    st.download_button(
        label="📥 Download Rebalance Action Plan (CSV)",
        data=convert_df_to_csv(df),
        file_name="localmesh_rebalance_report.csv",
        mime="text/csv",
        use_container_width=True,
    )
