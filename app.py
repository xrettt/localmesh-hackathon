import numpy as np
import pandas as pd
import streamlit as st
from utils import convert_df_to_csv, load_default_data, process_inventory, highlight_critical

st.set_page_config(
    
    page_title="LocalMesh: Retail Inventory Rebalancer", layout="wide", initial_sidebar_state="expanded"
)

st.title("🛍️ LocalMesh: Cross-Store Retail Rebalancing Engine")
st.markdown(
    "Solve local supply chain bottlenecks by pooling surplus inventory across"
    " independent neighborhood retailers."
)

# --- SIDEBAR: SIMULATE MULTI-STORE DATA ---
st.sidebar.header("1. Store Configuration")
store_name = st.sidebar.selectbox(
    "Select Your Store Profile",
    [
        "Downtown Books & Comics",
        "Neighborhood Hobby Shop",
        "Metro Boardgame Cafe",
    ],
)
safety_stock_days = st.sidebar.slider(
    "Target Safety Stock (Days)", min_value=3, max_value=21, value=7
)

st.sidebar.markdown("---")
st.sidebar.header("2. Upload POS Inventory Export")
uploaded_file = st.sidebar.file_uploader(
    "Upload weekly CSV inventory report", type=["csv"]
)


# Generate dummy sample data if no file is uploaded for instant testing
@st.cache_data
def load_default_data():
  data = {
      "SKU": [
          "BK-001",
          "BK-002",
          "BK-003",
          "BK-004",
          "BK-005",
          "HOB-101",
          "HOB-102",
      ],
      "Product_Name": [
          "Manga Vol. 1",
          "Sci-Fi Hardcover",
          "Local Indie Poetry",
          "Graphic Novel Omnibus",
          "Children's Picture Book",
          "D&D Starter Set",
          "Acrylic Paint Set",
      ],
      "Current_Stock": [2, 45, 1, 12, 0, 18, 3],
      "Units_Sold_Last_30_Days": [30, 5, 2, 8, 15, 20, 25],
      "Unit_Cost_USD": [10.0, 18.5, 12.0, 25.0, 8.5, 15.0, 12.0],
  }
  return pd.DataFrame(data)


if uploaded_file is not None:
  df = pd.read_csv(uploaded_file)
else:
  st.info(
      "No custom CSV uploaded yet. Displaying demo inventory for **"
      + store_name
      + "**."
  )
  df = load_default_data()

# --- CORE LOGIC: VELOCITY & REBALANCING CALCULATIONS ---
# 1. Calculate Daily Sales Velocity (Sales over 30 days / 30)
df["Daily_Velocity"] = df["Units_Sold_Last_30_Days"] / 30.0

# 2. Calculate Days of Inventory Remaining (DIR)
df["Days_Remaining"] = np.where(
    df["Daily_Velocity"] > 0, df["Current_Stock"] / df["Daily_Velocity"], 999.0
)


# 3. Categorize Inventory Status
def classify_stock(row):
  if row["Current_Stock"] == 0 or row["Days_Remaining"] < safety_stock_days:
    return "🚨 CRITICAL STOCKOUT RISK"
  elif row["Days_Remaining"] > (safety_stock_days * 3):
    return "📦 SURPLUS / DEAD CAPITAL"
  else:
    return "✅ OPTIMAL"


df["Status"] = df.apply(classify_stock, axis=1)

# 4. Calculate Suggested Reorder / Transfer Quantity
df["Suggested_Action_Qty"] = np.where(
    df["Status"] == "🚨 CRITICAL STOCKOUT RISK",
    np.ceil(
        (safety_stock_days * df["Daily_Velocity"]) - df["Current_Stock"]
    ).clip(lower=1),
    np.where(
        df["Status"] == "📦 SURPLUS / DEAD CAPITAL",
        -(
            df["Current_Stock"]
            - np.floor(safety_stock_days * df["Daily_Velocity"])
        ),
        0,
    ),
)

# --- MAIN DASHBOARD DISPLAY ---
col1, col2, col3 = st.columns(3)
col1.metric("Total SKUs Managed", len(df))
col2.metric(
    "Critical Stockout Items",
    len(df[df["Status"] == "🚨 CRITICAL STOCKOUT RISK"]),
)
col3.metric(
    "Surplus Excess Items", len(df[df["Status"] == "📦 SURPLUS / DEAD CAPITAL"])
)

st.markdown("### 📊 Inventory Health & Velocity Analysis")
st.dataframe(
    df[
        [
            "SKU",
            "Product_Name",
            "Current_Stock",
            "Units_Sold_Last_30_Days",
            "Daily_Velocity",
            "Days_Remaining",
            "Status",
            "Suggested_Action_Qty",
        ]
    ]
    .style.apply(highlight_critical, axis=1)
    .format({"Daily_Velocity": "{:.2f}", "Days_Remaining": "{:.1f} days"}),
    use_container_width=True,
)

# --- VISUAL CHART FOR JUDGES ---
st.markdown("### 📈 Stock Status Distribution")
status_counts = df["Status"].value_counts()
st.bar_chart(status_counts)

# --- EXPORT REPORT BUTTON ---
st.markdown("### 💾 Export Operations Report")


@st.cache_data
def convert_df_to_csv(dataframe):
  return dataframe.to_csv(index=False).encode("utf-8")


csv_data = convert_df_to_csv(df)

st.download_button(
    label="📥 Download Rebalance Action Plan (CSV)",
    data=csv_data,
    file_name="localmesh_rebalance_report.csv",
    mime="text/csv",
)

# --- LOCAL P2P NETWORK MATCHING SIMULATOR ---
st.markdown("---")
st.markdown("### 🤝 Local Cooperative Peer-to-Peer (P2P) Matchmaker")
st.markdown(
    "Instead of waiting 2 weeks for factory replenishment, instantly discover"
    " and coordinate surplus transfers with neighboring shops."
)

critical_items = df[df["Status"] == "🚨 CRITICAL STOCKOUT RISK"]

if not critical_items.empty:
  selected_sku = st.selectbox(
      "Select a critical stock item to source locally:",
      critical_items["Product_Name"].tolist(),
  )

  item_row = critical_items[
      critical_items["Product_Name"] == selected_sku
  ].iloc[0]

  st.warning(
      f"⚠️ **{selected_sku}** is critically low! You have **"
      f" {int(item_row['Current_Stock'])} units left** "
      f"({item_row['Days_Remaining']:.1f} days of stock remaining)."
  )

  # Simulate neighbor store inventory pools
  st.markdown("#### Available Nearby Partner Stores:")
  simulated_neighbors = pd.DataFrame({
      "Partner Store": [
          "Uptown Books Annex",
          "Eastside Comics & More",
          "Main Street Collectibles",
      ],
      "Surplus Stock Available": [6, 12, 3],
      "Distance Away": ["1.2 miles", "3.4 miles", "0.8 miles"],
  })
  st.table(simulated_neighbors)

  if st.button("🚀 Request Local B2B Stock Transfer"):
    st.success(
        f"✅ Secure transfer request for **{selected_sku}** sent to **Main Street"
        " Collectibles (0.8 miles away)**! A local courier pickup ticket has"
        " been generated."
    )
else:
  st.success(
      "🎉 Excellent! No items are currently at critical stockout risk across"
      " your inventory."
  )