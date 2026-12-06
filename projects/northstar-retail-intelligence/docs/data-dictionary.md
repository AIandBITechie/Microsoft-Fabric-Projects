# Data dictionary and model map

## Source exports

All IDs are synthetic. None of the files contains a person's name, email, address or other real customer information. Dates and delivery outcomes are invented. Currency is USD.

| File / key | Fields and meaning |
|---|---|
| products.csv / ProductKey | Product, Category, ListPrice, UnitCost; 24 products across Trail, Camp, Everyday, Winter |
| stores.csv / StoreKey | Store, Region; 8 store locations across South, West, Central, East |
| customers.csv / CustomerKey | Customer label (`Customer 0001`), Segment (Explorer, Family, Pro) |
| channels.csv / ChannelKey | 1 Store, 2 Web, 3 Marketplace |
| order_lines.csv / LineID | Order-level foreign keys repeated on each item line; detailed below |

| Source order-line field | Meaning / validation |
|---|---|
| LineID | Unique accepted order-line identifier; identical repeats removed, conflicting repeats fail |
| OrderID | Shared basket identifier; used for distinct order counts |
| OrderDate | ISO date in supported 2025–2026 calendar |
| ProductKey / StoreKey / CustomerKey / ChannelKey | Must match a source dimension |
| Quantity | Positive integer sold quantity |
| ReturnedQty | Integer from zero through Quantity |
| UnitPrice / UnitCost | Nonnegative source transaction price/cost; no currency conversion |
| DiscountPct | Decimal percentage between 0 and 100 |
| Freight | Nonnegative, allocated line freight; already rounded in the source |
| PromisedDate / DeliveredDate | ISO dates no earlier than OrderDate; lateness compares delivery with promise |

The generator adds 12 duplicate rows and 9 invalid rows at the end of the export. Invalid fixtures comprise 3 negative quantities, 3 unknown ProductKey values, and 3 invalid OrderDate strings.

## Gold tables

`docs/table-contract.json` is the machine-readable column/type contract used by the Fabric generator. Gold CSV filenames use PascalCase; Lakehouse table names use lowercase to match the Power BI SQL queries.

| Table | Rows | Key / relationship |
|---|---:|---|
| FactSales / factsales | 27,788 | LineID unique; many rows per OrderID |
| DimDate / dimdate | 730 | DateKey unique; FactSales.DateKey → DimDate.DateKey |
| DimProduct / dimproduct | 24 | ProductKey unique |
| DimStore / dimstore | 8 | StoreKey unique |
| DimCustomer / dimcustomer | 500 | CustomerKey unique |
| DimChannel / dimchannel | 3 | ChannelKey unique |
| DataQuality / dataquality | 4 | Rule label; no relationship to FactSales |

Each fact-to-dimension relationship is many-to-one. Dimensions filter the fact in one direction. There are no many-to-many bridges or bidirectional relationships.

Additional FactSales fields:

| Field | Type / meaning |
|---|---|
| DateKey | Integer YYYYMMDD from OrderDate |
| GrossSales, DiscountAmount, RefundAmount | Decimal(18,2) monetary amounts |
| NetRevenue, NetCOGS, Freight, Contribution | Decimal(18,2); definitions in metric-contract.md |
| ShippedOrder | Integer 1 for Web/Marketplace, otherwise 0 |
| LateOrder | Integer 1 when DeliveredDate > PromisedDate, otherwise 0 |
| DeliveryDays | Calendar days between order and delivery |

DimDate includes Date, Year, Month, MonthName, YearMonth and Quarter. MonthName sorts by numeric Month in Power BI. DimProduct contains reference ListPrice and UnitCost; financial measures use transaction amounts in the fact, not dimension price averages.

## Other artifacts

- `data/gold/quarantine.csv`: nine original rejected rows plus a Reason. Not part of the semantic model.
- `silver_order_lines`: deduplicated accepted source representations, stored as string columns for inspection.
- `silver_quarantine`: original rejected source representations and Reason.
- `silver_products`, `silver_stores`, `silver_customers`, `silver_channels`: source dimensions, string typed in Silver.
- Bronze `manifest.json`: immutable source-file hashes and capture time for one batch.
- Staged `manifest.json`: table counts, content hashes and corresponding bronze hashes.
- `last_success.json`: successful batch ID, completion time, counts and financial totals. It is a completion marker, not a complete historical monitoring system.
- `dashboard/dist/data.json`: a denormalized browser-friendly projection of the same fact and dimensions, with audit and quarantine data. It is public sample data, not an authorization boundary.

## Deliberate limitations

Single currency, full snapshots, fixed two-year calendar, one final return quantity per line, no inventory fact, no fee ledger, no slowly changing dimensions, no live API, no streaming and no forecasting model. Customer sampling creates high repeat purchasing; it is useful for demonstrating measures, not for establishing retail benchmarks. A future production version would need schema evolution, source contracts, monitoring, partition/incremental strategy, business-approved return accounting, realistic demand modeling and access control.
