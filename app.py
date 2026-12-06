import pandas as pd
import streamlit as st
from reconciler_engine import (
    empty_invoice_df,
    empty_received_df,
    reconcile_shipment,
)

st.set_page_config(page_title="Shipment & Cost Reconciler", layout="wide")
st.title("Shipment & Landed Cost Reconciler")
st.caption("Upload your supplier invoice and warehouse count CSVs to calculate true landed cost and profit margins.")

with st.sidebar:
    st.header("Shipment & Margin Settings")
    total_freight_duty = st.number_input(
        "Total Freight + Duty + Local Transport",
        min_value=0.0,
        value=0.0,
        step=500.0,
    )
    min_margin_pct = st.slider(
        "Minimum Target Margin (%)",
        min_value=0.0,
        max_value=70.0,
        value=25.0,
        step=1.0,
    )
    st.divider()
    invoice_file = st.file_uploader("Upload Supplier Invoice CSV", type=["csv"])
    received_file = st.file_uploader("Upload Warehouse Count CSV", type=["csv"])

    st.caption("Need blank CSV templates?")
    st.download_button(
        label="Blank Invoice Template",
        data=empty_invoice_df().to_csv(index=False).encode("utf-8"),
        file_name="invoice_template.csv",
        mime="text/csv",
    )
    st.download_button(
        label="Blank Warehouse Template",
        data=empty_received_df().to_csv(index=False).encode("utf-8"),
        file_name="warehouse_template.csv",
        mime="text/csv",
    )

if invoice_file is None or received_file is None:
    st.info("Upload both a **Supplier Invoice CSV** and a **Warehouse Count CSV** in the sidebar to run reconciliation.")
    st.stop()

invoice_df = pd.read_csv(invoice_file)
received_df = pd.read_csv(received_file)

result_df = reconcile_shipment(
    invoice_df=invoice_df,
    received_df=received_df,
    total_freight_duty=total_freight_duty,
    min_margin_pct=min_margin_pct,
)

if result_df.empty:
    st.warning("Uploaded files contain no rows to reconcile.")
    st.stop()

flagged_count = int((result_df["status"] != "OK").sum())
total_shipment_cost = round(result_df["total_effective_cost"].sum(), 2)
avg_margin = round(result_df["margin_pct"].mean(), 1)

col1, col2, col3 = st.columns(3)
col1.metric("Total Effective Cost", f"{total_shipment_cost:,.2f}")
col2.metric("Average Margin (%)", f"{avg_margin}%")
col3.metric("SKUs Flagged", flagged_count)

display_cols = [
    "sku",
    "item_name",
    "ordered_qty",
    "good_qty",
    "damaged_qty",
    "missing_qty",
    "refund_missing",
    "true_landed_unit_cost",
    "selling_price",
    "net_profit_per_unit",
    "margin_pct",
    "status",
]

st.subheader("Reconciliation Table")
st.dataframe(result_df[display_cols], use_container_width=True)

csv_bytes = result_df[display_cols].to_csv(index=False).encode("utf-8")
st.download_button(
    label="Download Reconciliation Report (CSV)",
    data=csv_bytes,
    file_name="reconciliation_report.csv",
    mime="text/csv",
)