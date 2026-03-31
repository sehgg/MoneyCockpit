# ADR-005: Dashboard Trendline — Linear Regression

**Status:** Accepted  
**Date:** 2026-03-31

## Context

The balance line chart on the dashboard shows how the overall account balance evolves over a period. A trendline was requested to give a quick sense of the financial direction (improving or deteriorating). The two candidates discussed were:

1. **Linear regression** — fits a straight line `y = slope·x + intercept` to the balance data using the least-squares method.
2. **Moving average** — smooths the balance series by replacing each day's value with the mean of a surrounding window.

## Decision

Use **linear regression** over the overall balance for the period.

The trendline is computed in `services/dashboard.py` (`_linear_regression`) using only Python's built-in arithmetic — no external library (NumPy, SciPy) required. Two end points (start and end of the trend line) are passed to Chart.js as a separate dataset rendered as a dashed line with no data point markers.

## Rationale

**Linear regression** was chosen because:

- It answers the most useful question directly: *"Is my balance trending up or down over this period, and by how much per day?"* The slope of the line gives an immediate, quantitative answer.
- A straight line is easy to interpret visually alongside the irregular actual balance curve.
- It requires no tuning parameter (no window size to decide, unlike moving average).
- The implementation is ~15 lines of pure Python with no dependencies.

**Moving average** was rejected because:

- It requires choosing a window size, which is non-obvious and period-dependent.
- It tends to lag behind turning points and can be misleading at the edges of the chart.
- It does not naturally summarise the direction of the entire period with a single slope value.

## Implementation Notes

The x values are day indices (0, 1, 2, …) and the y values are the overall daily balances. Degenerate cases — single data point, all x values identical — return a slope of 0 with the mean y as intercept, preventing division-by-zero errors.

## Consequences

- For very noisy or non-linear balance patterns (e.g. large one-off income spikes), a linear trend can be misleading. This is an acceptable limitation for a personal finance overview.
- If a non-linear or smoothed trend is ever desired, it can be added as a second optional line without replacing this one.
