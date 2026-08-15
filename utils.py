import numpy as np
import pandas as pd
import streamlit as st


@st.cache_data
def load_default_data():
  """Generates built-in demo inventory data if no file is uploaded."""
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


def process_inventory(df, safety_stock_days):
  """Computes sales velocity, days remaining, inventory status, and action quantities."""
  # 1. Calculate Daily Sales Velocity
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
  return df

@st.cache_data
def convert_df_to_csv(dataframe):
  """Converts a Pandas DataFrame into a downloadable CSV byte stream."""
  return dataframe.to_csv(index=False).encode("utf-8")

def highlight_critical(row):
    """Highlights rows red if Days_Remaining (or renamed 'Days Left') is less than 3"""
    # Support both the original column name and the renamed display version
    days_col = next((c for c in ("Days_Remaining", "Days Left") if c in row.index), None)
    if days_col and row[days_col] < 3.0:
        return ["background-color: rgba(255, 75, 75, 0.2)"] * len(row)
    return [""] * len(row)