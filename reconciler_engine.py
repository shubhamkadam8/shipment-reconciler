import pandas as pd

INVOICE_COLUMNS = [
    "sku",
    "item_name",
    "ordered_qty",
    "unit_base_price",
    "selling_price",
    "refund_missing",
]

RECEIVED_COLUMNS = [
    "sku",
    "good_qty",
    "damaged_qty",
]


def empty_invoice_df() -> pd.DataFrame:
    return pd.DataFrame(columns=INVOICE_COLUMNS)


def empty_received_df() -> pd.DataFrame:
    return pd.DataFrame(columns=RECEIVED_COLUMNS)


def reconcile_shipment(
    invoice_df: pd.DataFrame,
    received_df: pd.DataFrame,
    total_freight_duty: float = 0.0,
    min_margin_pct: float = 25.0,
) -> pd.DataFrame:
    df = pd.merge(invoice_df, received_df, on="sku", how="outer")

    if df.empty:
        return df

    for col in ["ordered_qty", "good_qty", "damaged_qty"]:
        df[col] = pd.to_numeric(df.get(col, 0), errors="coerce").fillna(0)

    for col in ["unit_base_price", "selling_price"]:
        df[col] = pd.to_numeric(df.get(col, 0.0), errors="coerce").fillna(0.0)

    if "item_name" not in df.columns:
        df["item_name"] = ""
    else:
        df["item_name"] = df["item_name"].fillna("")

    if "refund_missing" not in df.columns:
        df["refund_missing"] = False
    df["refund_missing"] = (
        df["refund_missing"].astype(str).str.strip().str.lower().isin(["true", "1", "yes"])
    )

    df["ordered_value"] = df["ordered_qty"] * df["unit_base_price"]
    total_ordered_value = df["ordered_value"].sum()
    if total_ordered_value > 0:
        df["allocated_freight"] = (df["ordered_value"] / total_ordered_value) * total_freight_duty
    else:
        df["allocated_freight"] = 0.0

    df["missing_qty"] = df["ordered_qty"] - (df["good_qty"] + df["damaged_qty"])

    df["billed_qty"] = df.apply(
        lambda r: max(r["ordered_qty"] - r["missing_qty"], 0) if r["refund_missing"] else r["ordered_qty"],
        axis=1,
    )
    df["item_cost_paid"] = df["billed_qty"] * df["unit_base_price"]
    df["total_effective_cost"] = df["item_cost_paid"] + df["allocated_freight"]

    df["true_landed_unit_cost"] = df.apply(
        lambda r: round(r["total_effective_cost"] / r["good_qty"], 2) if r["good_qty"] > 0 else 0.0,
        axis=1,
    )

    df["net_profit_per_unit"] = (df["selling_price"] - df["true_landed_unit_cost"]).round(2)
    df["margin_pct"] = df.apply(
        lambda r: round((r["net_profit_per_unit"] / r["selling_price"]) * 100, 1)
        if r["selling_price"] > 0
        else 0.0,
        axis=1,
    )

    def build_alerts(row):
        alerts = []
        if row["missing_qty"] < 0:
            alerts.append(f"OVER-SHIPPED ({int(abs(row['missing_qty']))} extra)")
        elif row["missing_qty"] > 0:
            tag = "REFUNDABLE" if row["refund_missing"] else "NON-REFUNDABLE"
            alerts.append(f"SHORT ({int(row['missing_qty'])} missing, {tag})")

        if row["damaged_qty"] > 0:
            alerts.append(f"DAMAGED ({int(row['damaged_qty'])} broken)")

        if row["good_qty"] <= 0:
            alerts.append("ZERO GOOD UNITS")
        elif row["margin_pct"] < min_margin_pct:
            alerts.append(f"LOW MARGIN ({row['margin_pct']}% < {min_margin_pct}%)")

        return " | ".join(alerts) if alerts else "OK"

    df["status"] = df.apply(build_alerts, axis=1)
    return df