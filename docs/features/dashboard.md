# Feature: Dashboard

## Overview

The dashboard is the landing page of MoneyCockpit. It gives a financial overview for a selected time period: four KPI cards at the top, a balance line chart in the middle, and two expense bar charts at the bottom.

## Period Filter

The dashboard can be viewed in four time granularities:

| Period | Description |
|---|---|
| Woche | Current calendar week (Monday–Sunday) |
| Monat | Any month/year combination |
| Quartal | Any quarter (Q1–Q4) of any year |
| Jahr | A full calendar year |

For Monat, Quartal, and Jahr, `←` / `→` navigation buttons step through the previous or next period. The current period label (e.g. "März 2026", "Q1 2026") is displayed between the buttons.

Filter state is maintained via URL query parameters: `period`, `year`, `month`. Navigating between periods is a full page load — no JavaScript required for the filter itself.

## KPI Cards

Four summary cards are shown at the top of the page:

| Card | Value |
|---|---|
| Einnahmen | Sum of all income transactions in the period |
| Ausgaben | Sum of all expense transactions in the period |
| Netto | Income − Expenses (green if positive, red if negative) |
| Kontostand | Overall running balance at the last day of the period |

Transfers (`type = 'transfer'`) are excluded from Einnahmen and Ausgaben — they are internal movements between the user's own accounts and do not represent real income or spending.

The Kontostand includes **all** transactions up to the period end, not only those within the period — it reflects the true account balance at that point in time.

## Balance Line Chart

A Chart.js line chart shows the daily running balance over the selected period.

- **X-axis**: one data point per calendar day.
- **Y-axis**: balance in EUR (German locale formatting).
- **Datasets**:
  - One line for the **overall balance** (sum of all accounts), displayed as a filled area.
  - One line per **individual account**.
  - A **trendline** (dashed, no points) computed via linear regression over the overall balance.

The opening balance for day 1 is computed from all transactions prior to the period start, so the chart reflects the true account state at that moment. Transfers are handled as a debit from the source account and a credit to the target account, so per-account lines remain accurate. The overall balance is unaffected by transfers (they are internal movements).

For periods with more than 60 days, individual data point markers are hidden to keep the chart readable.

See [ADR-005](../decisions/005-dashboard-trendline.md) for the choice of linear regression over a moving average.

## Expense Bar Charts

Two bar charts appear side by side below the balance chart:

### Ausgaben nach Kategorie
- One bar per category that has expenses in the period, ordered by total amount descending.
- Bars are coloured with each category's own colour.
- Uncategorised expenses are grouped into a "Unkategorisiert" bar (grey).

### Ausgaben nach Konto
- One horizontal bar per account that has expenses in the period.
- Income and transfers are excluded; this chart shows only where money was spent.

## Technical Implementation

Chart data is embedded in the page as JSON via Jinja2's `| tojson` filter and read by `static/app.js`. Chart.js instances are destroyed and recreated on each page load to prevent the "canvas already in use" error during HTMX navigations.

The linear regression is computed in pure Python (`services/dashboard.py`) — no external math library is required.

## Related Files

| Type | Path |
|---|---|
| Service | `src/moneycockpit/services/dashboard.py` |
| Router | `src/moneycockpit/routers/dashboard.py` |
| Template | `src/moneycockpit/templates/dashboard/index.html` |
| Client JS | `src/moneycockpit/static/app.js` |
| Tests | `tests/test_dashboard.py` |
