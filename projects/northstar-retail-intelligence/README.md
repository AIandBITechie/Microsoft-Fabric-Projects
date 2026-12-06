# Northstar Outfitters · Retail Intelligence Lab

**An end-to-end Microsoft Fabric portfolio project by Mohith Reddy**  
Data Factory → OneLake/Lakehouse → validated Delta tables → Power BI

Northstar is selling more. The finance team is less convinced that it is keeping enough of that growth. Marketplace promotions are getting deeper, freight is becoming more expensive, and the western region is missing delivery promises.

This project starts with that conversation. It follows a fictional retailer from messy CSV exports to a report that helps a commercial manager decide what to investigate next. The company, customers and transactions are entirely synthetic. The findings are learning examples, not claims about a real employer or client.

![Northstar browser dashboard](docs/screenshots/desktop-overview.png)

[**Explore the live interactive demo**](https://aiandbitechie.github.io/Microsoft-Fabric-Projects/) · [Mohith’s portfolio](https://aiandbitechie.github.io/#projects)

## Start here

**Want to explore the result?** Start the browser demo below. No Microsoft account, paid service or JavaScript package installation is required.

**Want to build it yourself?** Follow the [beginner walkthrough](docs/walkthrough.md). Start locally, open the editable Power BI project on Windows, then move the same data flow into your own Fabric workspace.

**Want to review the engineering?** Read the [metric contract](docs/metric-contract.md), [data dictionary](docs/data-dictionary.md), [validation record](docs/validation.md) and three notebooks in `fabric/notebooks/`.

### Run the browser demo

1. Extract this entire folder. Keep its subfolders together.
2. Install Python 3.9 or later if needed.
3. In a terminal, change to the extracted `northstar-fabric` folder.
4. Run:

```sh
python3 scripts/serve.py
```

On Windows, use `py scripts/serve.py` if `python3` is unavailable. Open **http://127.0.0.1:8770/** if the browser does not open automatically. Stop the server with Ctrl+C. If the port is occupied, use `--port 8771`. Opening `index.html` by double-click will not load the dataset reliably; use the local server.

The demo has six views: executive overview, sales and margin, fulfillment, customers, data quality, and order exploration. Filters carry across views. Click a chart label to narrow the data, inspect an order, export the selected lines, or try a freight-cost scenario. The data-quality page always shows the complete ingestion batch.

**The browser app is a custom demonstration, not embedded Power BI.** It uses the same gold data and metric definitions. The download also includes a separate, editable six-page native Power BI project. That project still needs a Power BI Desktop refresh and visual inspection before publication.

## What is included

| Area | Deliverable |
|---|---|
| Business case | A fictional retail margin and delivery investigation with a five-minute guided tour |
| Sample data | 13,812 orders; 27,788 accepted order lines; 24 products; 8 stores; 500 anonymous customers; 3 channels |
| Source quality | 12 exact duplicate rows and 9 invalid rows deliberately included in the 27,809-row raw export |
| Fabric engineering | Three importable notebooks, immutable batch manifests, quarantine, typed Delta publication and reconciliation |
| Data Factory | Copy-activity setup instructions, a three-notebook pipeline definition template, and an ID-rendering helper |
| Semantic model | Star schema, 20 DAX measures, local/Fabric source parameters, and an example regional RLS role |
| Power BI report | PBIP/PBIR source: 6 pages and 55 native visuals, including synchronized slicers |
| Browser experience | 6 responsive views, shared filters, order inspection, CSV export and freight scenario |
| Documentation | Beginner walkthrough, architecture, metric contract, data dictionary, testing record and release guide |

The report is source code (`.pbip` / `.pbir` / `model.bim`), **not an exported `.pbix` file or an already published Power BI service app**. Fabric compute and tenant publishing have not been executed for this local-first release.

## Architecture

![Northstar architecture](docs/architecture.svg)

The notebooks use a dedicated `lh_northstar` Lakehouse. Bronze preserves the source bytes. Silver removes duplicates, validates records and stores rejected rows separately. Gold contains the fact and dimension tables used by the semantic model. The browser build is generated from the same reference transformation, so reviewers can explore the result without a tenant login.

This starter deliberately uses an **Import model through the SQL analytics endpoint**, not Direct Lake. It makes the local CSV and Fabric paths easy to compare. Direct Lake, incremental ingestion and deployment automation are sensible follow-on exercises; they are not represented as completed features.

## A five-minute tour

1. **Overview:** keep the default January–November 2026 selection. Net revenue is **$2,909,914.57**, contribution is **$1,098,286.25**, and contribution margin is **37.7%**. Cards round currency to whole dollars.
2. **Compare fairly:** change the dates to January–November 2025. Revenue was **$2,172,502.55** and margin **39.6%**. Compare the same months, not eleven months with a full year. Growth is real in this synthetic dataset; the margin percentage is lower.
3. **Sales & margin:** restore 2026 and choose Marketplace. Its contribution margin is **30.8%**, versus **38.8%** in the same months of 2025. Examine discounts, returns and freight before suggesting a promotion change. The scenario slider changes a hypothetical result only.
4. **Fulfillment:** select West, July–November 2026. On-time delivery is **73.0%** across **651 shipped orders**. Open a late order to see the underlying lines. This is a lead for investigation, not proof of a specific operational cause.
5. **Returns:** choose Web and Winter for January–November 2026. **15.1%** of selected orders include a returned Winter item. Category selection changes which lines and orders enter the calculation.
6. **Data quality:** find the 12 duplicate removals and 9 quarantined lines. A trustworthy report needs a way to explain what was excluded.

There are no fabricated ROI claims or claimed production outcomes. The dataset deliberately plants patterns to make the exercises useful.

## Open the native Power BI report

Use a current Power BI Desktop installation on **Windows**. Extract the project somewhere accessible, then open `powerbi/Northstar.pbip`. Enable Power BI project / enhanced report-format preview options if your Desktop version requires them, and restart Desktop if prompted.

In **Transform data → Manage parameters**, keep `SourceMode` = `Local` and set `DataFolder` to the absolute path of `data/gold`, for example `C:/Northstar/data/gold`. Apply and refresh. Do not rename the CSV files. Import `powerbi/Northstar-theme.json` under View → Themes if desired.

The native report initially includes **all dates**; the browser starts with January–November 2026. Align the period before comparing totals. Detailed opening, Fabric connection, RLS and app-publishing steps are in the [walkthrough](docs/walkthrough.md).

## Reproduce and verify

The shipped data is ready to explore. Rebuilding is optional:

```sh
python3 scripts/build_data.py
python3 scripts/transform.py
python3 scripts/build_powerbi.py
python3 scripts/build_fabric.py
python3 -m unittest discover -s tests -v
node --test tests/metrics.test.mjs
```

Python scripts use the standard library. Node.js 20+ is needed only for the JavaScript test command. The fixed random seed is 4096. Financial calculations use decimal arithmetic and cent rounding in the transformation; browser display uses JavaScript numbers and is tested to cent-level totals.

Full-period acceptance totals:

| Check | Expected |
|---|---:|
| Accepted lines | 27,788 |
| Distinct orders | 13,812 |
| Net revenue | $5,263,723.24 |
| Net COGS | $3,121,875.14 |
| Freight | $111,789.60 |
| Contribution | $2,030,058.50 |
| Refunds | $257,354.63 |
| Removed duplicates / quarantined lines | 12 / 9 |

The tests contain fixed expected totals rather than merely trusting regenerated output. See [validation](docs/validation.md) for what has and has not been exercised.

## Repository map

```text
northstar-fabric/
  data/raw/                  Five reproducible source exports
  data/gold/                 Seven reporting tables plus quarantine
  dashboard/dist/            Self-contained browser app and data
  fabric/notebooks/          Bronze, silver and gold notebooks
  fabric/pipelines/          Tenant-specific pipeline template
  fabric/reconcile.sql       SQL endpoint acceptance queries
  powerbi/                   Native report and semantic-model project
  scripts/                   Builders, local server and pipeline renderer
  tests/                     Data-quality and browser-metric tests
  docs/                      Walkthrough, contracts, architecture, evidence
```

## Cost, privacy and scope

Local exploration costs no cloud compute. The browser has no analytics trackers, API keys, login forms, external scripts or external fonts. The local server binds to this computer only. All browser data can be downloaded and is intentionally synthetic.

Executing the Fabric notebooks needs an eligible Fabric capacity or trial. Power BI app creation and audience access depend on your licenses and capacity. The downloadable code does not make those services permanently free. See the [release guide](docs/publishing.md) before publishing.

The reference ETL uses small Python collections for clarity, with Spark used to write typed Delta tables in Fabric. It is not a production-scale distributed ingestion framework. Returns are a simplified retrospective snapshot, not an accounting ledger; customers are synthetic and unusually repeat-heavy; inventory and acquisition costs are outside scope.

Created for [Mohith Reddy](https://www.linkedin.com/in/mohithpatlolla/) · [Portfolio](https://aiandbitechie.github.io/) · MIT licensed code and synthetic data. Independent educational work, not a Microsoft-endorsed solution.
