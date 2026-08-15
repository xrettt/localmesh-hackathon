import pandas as pd
import streamlit as st
from utils import convert_df_to_csv, load_default_data, process_inventory, highlight_critical

st.set_page_config(
    page_title="LocalMesh — Retail Rebalancer",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ──────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    /* General page */
    [data-testid="stAppViewContainer"] { background: #f5f7fa; }
    [data-testid="stSidebar"] { background: #1a1f36; }
    [data-testid="stSidebar"] * { color: #e2e8f0 !important; }
    [data-testid="stSidebar"] .stSelectbox label,
    [data-testid="stSidebar"] .stSlider label,
    [data-testid="stSidebar"] .stFileUploader label { color: #a0aec0 !important; font-size: 0.8rem !important; text-transform: uppercase; letter-spacing: 0.05em; }
    [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 { color: #ffffff !important; }
    [data-testid="stSidebar"] hr { border-color: #2d3561 !important; }

    /* Metric cards */
    [data-testid="metric-container"] {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 1rem 1.25rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.06);
    }
    [data-testid="stMetricLabel"] { font-size: 0.8rem !important; color: #718096 !important; text-transform: uppercase; letter-spacing: 0.05em; }
    [data-testid="stMetricValue"] { font-size: 2rem !important; font-weight: 700 !important; color: #1a202c !important; }

    /* Tabs */
    [data-testid="stTabs"] [role="tablist"] { border-bottom: 2px solid #e2e8f0; gap: 0.5rem; }
    [data-testid="stTabs"] [role="tab"] {
        font-weight: 600; font-size: 0.875rem; color: #718096;
        border-radius: 8px 8px 0 0; padding: 0.6rem 1.2rem;
    }
    [data-testid="stTabs"] [role="tab"][aria-selected="true"] { color: #4f46e5; border-bottom: 2px solid #4f46e5; }

    /* Section headers */
    .section-header {
        font-size: 1rem; font-weight: 700; color: #1a202c;
        margin: 1.5rem 0 0.75rem 0; letter-spacing: -0.01em;
    }

    /* Hero banner */
    .hero {
        background: linear-gradient(135deg, #1a1f36 0%, #2d3561 100%);
        border-radius: 16px; padding: 2rem 2.5rem; margin-bottom: 1.75rem;
        color: white;
    }
    .hero h1 { font-size: 1.75rem; font-weight: 800; margin: 0 0 0.25rem 0; color: white; }
    .hero p  { font-size: 0.95rem; color: #a0aec0; margin: 0; }

    /* Partner store cards */
    .store-card {
        background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px;
        padding: 1rem 1.25rem; margin-bottom: 0.75rem;
        display: flex; justify-content: space-between; align-items: center;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    .store-card .name  { font-weight: 600; color: #1a202c; font-size: 0.95rem; }
    .store-card .meta  { font-size: 0.8rem; color: #718096; margin-top: 0.15rem; }
    .store-card .badge {
        background: #ebf8ff; color: #2b6cb0; font-weight: 700;
        font-size: 0.85rem; padding: 0.3rem 0.75rem; border-radius: 999px;
    }

    /* Download button */
    [data-testid="stDownloadButton"] button {
        background: #4f46e5; color: white; border: none;
        border-radius: 8px; font-weight: 600; padding: 0.6rem 1.25rem;
    }
    [data-testid="stDownloadButton"] button:hover { background: #4338ca; }

    /* Info / warning banners */
    [data-testid="stAlert"] { border-radius: 10px; }

    /* Hide default Streamlit branding */
    #MainMenu, footer { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Settings")
    st.markdown("---")

    store_name = st.selectbox(
        "Store Profile",
        ["Downtown Books & Comics", "Neighborhood Hobby Shop", "Metro Boardgame Cafe"],
        help="Choose the store you're managing.",
    )

    safety_stock_days = st.slider(
        "Safety Stock Target (days)",
        min_value=3, max_value=21, value=7,
        help="Items below this many days of remaining stock are flagged as critical.",
    )

    st.markdown("---")
    st.markdown("**Upload Inventory CSV**")
    uploaded_file = st.file_uploader(
        "Drag & drop your weekly POS export",
        type=["csv"],
        label_visibility="collapsed",
    )
    st.caption("Expected columns: SKU, Product_Name, Current_Stock, Units_Sold_Last_30_Days, Unit_Cost_USD")

    st.markdown("---")
    st.caption("LocalMesh · Hackathon Demo")

# ── Load & process data ───────────────────────────────────────────────────────
if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)
else:
    df = load_default_data()

df = process_inventory(df, safety_stock_days)

n_critical = len(df[df["Status"] == "🚨 CRITICAL STOCKOUT RISK"])
n_surplus   = len(df[df["Status"] == "📦 SURPLUS / DEAD CAPITAL"])
n_optimal   = len(df[df["Status"] == "✅ OPTIMAL"])

# ── Hero ──────────────────────────────────────────────────────────────────────
st.markdown(
    f"""
    <div class="hero">
        <h1>🛍️ LocalMesh Rebalancing Engine</h1>
        <p>Viewing <strong style="color:#fff">{store_name}</strong> &nbsp;·&nbsp;
        Safety stock target: <strong style="color:#fff">{safety_stock_days} days</strong>
        {'&nbsp;·&nbsp; <span style="color:#fc8181">⚠️ Using demo data</span>' if uploaded_file is None else ''}</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── KPI row ───────────────────────────────────────────────────────────────────
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total SKUs", len(df))
k2.metric("🚨 Critical Stockouts", n_critical, delta=f"-{n_critical} need action" if n_critical else None, delta_color="inverse")
k3.metric("📦 Surplus Items",       n_surplus,  delta=f"{n_surplus} to offload"  if n_surplus  else None, delta_color="inverse")
k4.metric("✅ Optimal",             n_optimal)

st.markdown("<br>", unsafe_allow_html=True)

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_inventory, tab_matchmaker, tab_export = st.tabs(
    ["📊  Inventory Health", "🤝  P2P Matchmaker", "💾  Export Report"]
)

# ── Tab 1: Inventory Health ───────────────────────────────────────────────────
with tab_inventory:
    col_left, col_right = st.columns([3, 2], gap="large")

    with col_left:
        st.markdown('<p class="section-header">Inventory Velocity Table</p>', unsafe_allow_html=True)

        display_df = df[[
            "SKU", "Product_Name", "Current_Stock",
            "Units_Sold_Last_30_Days", "Daily_Velocity",
            "Days_Remaining", "Status", "Suggested_Action_Qty",
        ]].rename(columns={
            "Product_Name":           "Product",
            "Current_Stock":          "In Stock",
            "Units_Sold_Last_30_Days":"Sold (30d)",
            "Daily_Velocity":         "Daily Sales",
            "Days_Remaining":         "Days Left",
            "Suggested_Action_Qty":   "Action Qty",
        })

        st.dataframe(
            display_df.style
                .apply(highlight_critical, axis=1)
                .format({"Daily Sales": "{:.2f}", "Days Left": "{:.1f}"}),
            use_container_width=True,
            hide_index=True,
            height=320,
        )
        st.caption("🔴 Red rows = fewer than 3 days of stock remaining.")

    with col_right:
        st.markdown('<p class="section-header">Status Distribution</p>', unsafe_allow_html=True)

        status_counts = df["Status"].value_counts().rename({
            "🚨 CRITICAL STOCKOUT RISK": "Critical",
            "📦 SURPLUS / DEAD CAPITAL": "Surplus",
            "✅ OPTIMAL":                "Optimal",
        })
        st.bar_chart(status_counts, color="#4f46e5", height=260)

        # Quick action summary
        if n_critical:
            st.error(f"**{n_critical} item{'s' if n_critical > 1 else ''}** need urgent restocking. Use the P2P Matchmaker tab to source locally.")
        if n_surplus:
            st.warning(f"**{n_surplus} item{'s' if n_surplus > 1 else ''}** have excess stock that can be offloaded to partner stores.")
        if n_critical == 0 and n_surplus == 0:
            st.success("All items are within healthy stock levels.")

# ── Tab 2: P2P Matchmaker ─────────────────────────────────────────────────────
with tab_matchmaker:
    st.markdown('<p class="section-header">Find Local Stock — Fast</p>', unsafe_allow_html=True)
    st.markdown(
        "Skip the 2-week factory wait. Instantly coordinate surplus transfers "
        "with neighboring shops in your area.",
    )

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
        m1.metric("Units on Hand",    int(item_row["Current_Stock"]))
        m2.metric("Days of Stock Left", f"{item_row['Days_Remaining']:.1f}")
        m3.metric("Units Needed",      int(item_row["Suggested_Action_Qty"]))

        st.markdown("##### 🏪 Nearby Partner Stores with Available Stock")

        partners = [
            {"name": "Main Street Collectibles", "stock": 3, "distance": "0.8 miles"},
            {"name": "Uptown Books Annex",        "stock": 6, "distance": "1.2 miles"},
            {"name": "Eastside Comics & More",    "stock": 12, "distance": "3.4 miles"},
        ]

        for p in partners:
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

# ── Tab 3: Export ─────────────────────────────────────────────────────────────
with tab_export:
    st.markdown('<p class="section-header">Download Your Action Plan</p>', unsafe_allow_html=True)
    st.markdown(
        "Export the full inventory analysis — including status flags and suggested "
        "transfer quantities — as a CSV you can share with your team or import into your POS system."
    )

    st.dataframe(df, use_container_width=True, hide_index=True, height=260)

    st.markdown("<br>", unsafe_allow_html=True)
    csv_data = convert_df_to_csv(df)
    st.download_button(
        label="📥 Download Rebalance Action Plan (CSV)",
        data=csv_data,
        file_name="localmesh_rebalance_report.csv",
        mime="text/csv",
        use_container_width=True,
    )
