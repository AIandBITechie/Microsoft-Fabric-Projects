# Metric contract

A report is only useful if two people mean the same thing by “revenue” and “orders.” These rules apply to the browser and the Power BI model.

## Grain and period

`FactSales` contains one accepted **order line**, uniquely identified by `LineID`. An order can have one to three lines. Date filtering uses the **original order date**. The generated order dates span January 1, 2025 through November 30, 2026; the calendar covers both complete years. Delivery outcomes are completed by the synthetic snapshot cutoff of December 6, 2026.

Returns are modeled as a final retrospective quantity on the original line. There is no separate return transaction date, pending shipment state or daily financial close. This is an analytical teaching snapshot, not recognition guidance for a financial ledger. Do not use it to infer historical “what we knew on that day.”

All amounts are USD. Tax, overhead, marketplace fees, reverse-logistics fees, marketing, inventory carrying cost and labor are excluded. Returned items are assumed fully recoverable at original cost. This simplifying assumption is often false in real retail and should be replaced with actual recovery values in a production model.

## Monetary calculations

Round each monetary line calculation to cents, with decimal ROUND_HALF_UP:

- Gross sales = quantity × unit price.
- Discounted sales = quantity × unit price × (1 − discount percent / 100).
- Discounts = gross sales − discounted sales.
- Refund = returned quantity × unit price × (1 − discount percent / 100).
- Net revenue = discounted sales − refund.
- Net COGS = (quantity − returned quantity) × unit cost.
- Freight = source line's allocated shipping cost; it remains incurred after a return.
- Contribution = net revenue − net COGS − freight.
- Contribution margin = sum(contribution) / sum(net revenue), **not the average of line percentages**.

Freight is generated per order then divided equally across lines and rounded. The source line allocation is authoritative for this exercise; there is no separate shipping invoice table. Equal allocation can differ from the original generated order charge by a cent or two because of rounding.

The semantic model exposes source columns `Contribution` and `Freight` as `ContributionAmount` and `FreightAmount` to avoid colliding with the measure names. The CSV and Delta column names remain unchanged.

## Counts and rates

| Metric | Definition |
|---|---|
| Orders | Distinct OrderID among selected lines, including fully returned orders |
| Units | Sum of original Quantity, before returns |
| AOV | Net revenue / distinct orders |
| Returned orders | Distinct selected OrderID having at least one selected line with ReturnedQty > 0 |
| Return rate | Returned orders / orders; an order rate, not a unit return rate |
| Shipped orders | Distinct OrderID with Channel Web or Marketplace |
| Late orders | Distinct shipped OrderID with DeliveredDate > PromisedDate |
| On-time rate | 1 − late orders / shipped orders |
| Active customers | Distinct CustomerKey among selected lines |
| Repeat buyers | Customers with more than one distinct order **within the selected period and filters** |
| Repeat buyer rate | Repeat buyers / active customers |
| Revenue per customer | Net revenue / active customers |

A zero denominator displays blank or “—”, not an invented 0% performance result. Order and customer counts are **not additive** across products/categories because the same person or basket can appear more than once. Selecting Winter includes only Winter lines for money and counts orders containing those lines. It does not silently include the full value of the rest of the basket.

Order-level date, customer, channel, store and delivery metadata must be consistent across an order's lines. Silver validates this. Store purchases have no shipping SLA and are excluded from on-time calculations.

## Interaction rules

All browser sales filters combine with AND. Date boundaries are inclusive. Search matches an OrderID or product name without case sensitivity and applies on Order explorer. CSV export uses the current selected lines, including search on that page. Order inspection intentionally opens the **whole basket** from the full snapshot; the dialog labels that behavior.

The browser scenario adds a percentage to selected freight only: scenario contribution = actual contribution − actual freight × scenario percentage. It does not alter actuals, assume volume changes, or predict customer behavior. It is browser-only in this version.

The Power BI report uses four synchronized slicers (YearMonth, Region, Channel, Category). Segment can be filtered in the Filters pane or customer visuals. It does not reproduce every browser interaction; the order modal and CSV button are browser features. Power BI native selection and export capabilities depend on Desktop/service settings.

## Quality and security

The disconnected DataQuality table describes the full batch and ignores sales slicers. Quarantine is kept in the download and silver layer; it is not loaded into the semantic model. The example RLS role filters DimStore to South and propagates to FactSales. DataQuality remains global even under that role. Treat this as a demonstration, not a completed user-access design.
