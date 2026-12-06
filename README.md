# Shipment & Landed Cost Reconciler

A Python + Streamlit tool for reconciling incoming supplier shipments against physical warehouse counts, allocating shared freight and customs/duty costs, flagging missing or damaged stock, and checking net profit margins per sellable unit.

## Problem Solved

When inventory arrives with missing boxes, damaged units, or shared shipping/duty charges, basic spreadsheet totals often hide true unit costs and thin profit margins. This app separates reconciliation math from the UI so operations teams can audit batches consistently and export a discrepancy report.

## Project Structure

- `reconciler_engine.py` — Core Pandas reconciliation logic, proportional freight allocation, missing/damaged unit checks, landed cost calculation, and margin alerts.
- `app.py` — Streamlit web interface for uploading CSVs, adjusting freight and target margin thresholds, inspecting alerts, and downloading the reconciled report.
- `requirements.txt` — Python dependencies (`pandas`, `streamlit`).

## Input CSV Schema

You can also download blank CSV templates directly from the app sidebar.

### 1. Supplier Invoice CSV
- `sku` — Unique item code (used to join invoice and warehouse data)
- `item_name` — Product name
- `ordered_qty` — Quantity ordered
- `unit_base_price` — Base unit price on the supplier invoice
- `selling_price` — Target or actual selling price per unit
- `refund_missing` — `true` or `false` indicating whether missing units are refunded/credited

### 2. Warehouse Count CSV
- `sku` — Matching item code
- `good_qty` — Sellable units received in good condition
- `damaged_qty` — Damaged/broken units received

## Reconciliation & Edge-Case Logic

- **Freight Allocation:** Shared freight, duty, and local transport are distributed proportionally based on each SKU's ordered value (`ordered_qty * unit_base_price`).
- **Missing & Refund Rules:** `missing_qty = ordered_qty - (good_qty + damaged_qty)`. When `refund_missing` is enabled, billed units exclude missing items (`max(ordered_qty - missing_qty, 0)`).
- **True Landed Unit Cost:** Divides total effective cost (`item_cost_paid + allocated_freight`) across `good_qty` so damaged/non-refundable losses are reflected on sellable stock.
- **Alerts:** Flags `OVER-SHIPPED`, `SHORT` (`REFUNDABLE` / `NON-REFUNDABLE`), `DAMAGED`, `ZERO GOOD UNITS`, and `LOW MARGIN` (when `margin_pct` falls below the configured threshold).

## Run Locally

```bash
pip install -r requirements.txt
streamlit run app.py
