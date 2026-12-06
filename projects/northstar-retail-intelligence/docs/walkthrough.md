# Build Northstar, one layer at a time

You do not need to learn every Fabric feature before starting. First make the numbers understandable. Then move the same logic into a repeatable data flow.

## 1. Read the business brief

Northstar Outfitters sells outdoor clothing and equipment in eight US stores, through its website, and through a marketplace. The commercial director asks: “Sales are up. Why is the margin rate down, and where are we letting customers down?”

Your deliverable is one place to inspect revenue, contribution, delivery, returns and the source records behind those numbers. Success means a manager can compare like-for-like periods, identify a weaker channel or region, and trace the result to order detail. It does not mean declaring a cause from a correlation.

Start with the five-minute tour in the README and the metric contract. All names and transactions are fabricated for this exercise.

## 2. Explore without a cloud account

Extract the download, open a terminal in the project folder and run `python3 scripts/serve.py` (Windows: `py scripts/serve.py`). Open the displayed localhost link. There is no build step and no cloud connection.

Try selecting a region, switching pages, and resetting. In Order explorer, search for an order, open its full basket and export the filtered data. Check that the data-quality page remains the full-batch audit even when sales filters are active.

The browser demonstrates the analytical experience. The remaining steps build its Microsoft Fabric / Power BI counterpart.

## 3. Understand the files before uploading

There are five source files in `data/raw/`:

| File | Meaning | Raw records |
|---|---|---:|
| order_lines.csv | Order items, prices, discounts, returns and delivery dates | 27,809 |
| products.csv | Product names, categories and reference prices/costs | 24 |
| stores.csv | Store names and regions | 8 |
| customers.csv | Anonymous customer IDs and segments | 500 |
| channels.csv | Store, Web, Marketplace | 3 |

A `LineID` is unique after deduplication. A repeated identical line is an export retry, not another sale. A repeated ID with changed values is ambiguous and must fail the load. Nine deliberately bad lines go to quarantine.

Run `python3 scripts/transform.py` locally if you want to watch the raw data become the seven gold CSV tables. The script prints reconciliation totals. The files already included in the download were generated this way.

## 4. Open the Power BI project locally (Windows)

1. Install a current Power BI Desktop from Microsoft. Power BI Desktop does not run natively on macOS; use a Windows computer or an appropriately licensed Windows environment for these steps.
2. Extract the entire project, for example under `C:/Northstar`. Keep `Northstar.Report` and `Northstar.SemanticModel` beside `Northstar.pbip`.
3. Open `powerbi/Northstar.pbip`. If your Desktop build asks for the Power BI project or enhanced report-format preview feature, enable it in Options → Preview features, restart, and reopen. An older unsupported Desktop version can reject newer report definitions.
4. Open Transform data → Manage parameters. Set `DataFolder` to your full **data/gold** path, without a trailing slash. Keep `SourceMode` exactly `Local`.
5. Apply changes and refresh. If the initial file lookup fails before parameters are set, choose Edit/Transform data and correct the folder. Do not replace the model with a blank report.
6. Confirm 27,788 fact rows. Clear slicers: Net Revenue should be $5,263,723.24 and Contribution $2,030,058.50 before visual rounding.
7. Use the YearMonth slicer to select January through November 2026. Confirm the README's 2026 totals. The four date/region/channel/category slicers synchronize across sales pages.
8. Visit all six pages. Import `Northstar-theme.json` under View → Themes → Browse for themes for the intended palette. Adjust visual styling only after confirming the data loads.
9. In Model view, confirm five many-to-one relationships from FactSales to the five dimensions, with single-direction filtering toward the fact. DataQuality is intentionally disconnected. The measure folder contains 20 measures.
10. Use Modeling → View as → SouthRegionExample. Sales should reduce to Dallas and Austin, while the full-batch audit remains global. Stop View as afterward. This test role is illustrative; no real user has been assigned to it.
11. Save. You can save a `.pbix` from Desktop after a successful refresh if you need a packaged native file. The supplied PBIP does not contain a pre-refreshed data cache.

**Checkpoint:** DAX execution and native visual rendering must be verified here. The supplied validation record covers file structure, field references and metric parity, not execution in Desktop.

## 5. Prepare an isolated Fabric workspace

Use an organizational account and a workspace assigned an eligible Fabric capacity or trial. An account that can view Power BI reports alone does not necessarily provide Fabric Spark compute. Check current licensing with your administrator before enabling paid resources.

1. Create or choose a **dedicated learning workspace**, for example `Northstar-Lab`.
2. Create a Lakehouse named `lh_northstar`. Use its default schema (`dbo`) for the gold tables in this tutorial.
3. In its Files area create `northstar/incoming` and upload the five CSV files from `data/raw`. Do not upload `quarantine.csv` or gold tables into this source folder.
4. Import the three `.ipynb` files from `fabric/notebooks`. Keep their `00_`, `01_`, `02_` prefixes.
5. Attach `lh_northstar` as the **default Lakehouse** to each notebook. The notebooks use `/lakehouse/default/Files/northstar` through Fabric's default Lakehouse mount.
6. Confirm the first code cell (`batch_id = "demo_2026_11"`) is marked as the parameter cell in each notebook. Reapply the parameter-cell toggle if import does not preserve the tag.

Use the same workspace, default Lakehouse and batch ID in all three notebooks. The lab writes fixed table names and replaces them. Do not attach a Lakehouse holding real business tables with those names.

## 6. Run the notebooks manually once

### 00_bronze_snapshot

Run all cells. Five source files are copied into `Files/northstar/bronze/demo_2026_11/`. `manifest.json` records SHA-256 hashes and a capture timestamp. Running again with the same source bytes reuses the batch. Different source bytes under the same batch name are rejected.

### 01_silver_transform

Run all cells. The same reference transformation used locally validates the data. Expect **27,788 accepted**, **12 exact duplicates**, and **9 quarantined** rows. Row accounting must balance, and a rejection rate above 1% stops publication. A conflicting duplicate stops the load even if the rejection rate is low.

Six silver Delta tables retain accepted source fields, dimensions and quarantine; source fields are deliberately strings to preserve their original representations. Typed gold-ready snapshots and their hashes are written under `Files/northstar/staged/demo_2026_11/`. This split makes it possible to inspect a batch before exposing it to reports.

### 02_gold_publish

Run all cells. It checks stage hashes, dimension uniqueness, foreign keys, unique line IDs and the monetary identity before publishing. Currency uses Spark `DecimalType(18,2)` and date uses `DateType`.

The gold tables are `factsales`, `dimdate`, `dimproduct`, `dimstore`, `dimcustomer`, `dimchannel`, and `dataquality`. Row counts and four monetary totals are checked again after the writes. `Files/northstar/last_success.json` records the completed batch and totals only after those checks pass.

**Checkpoint:** run `fabric/reconcile.sql` in the SQL analytics endpoint. Wait for table/metadata synchronization if a newly created table is not visible yet. Compare with the full-period acceptance totals in the README.

The starter is a full-snapshot replacement. It is idempotent for the same input, not an incremental CDC solution. Writes across multiple tables are not one transaction. Do not run concurrent batches or refresh a report midway through publication. If a write fails, fix the cause, rerun the same batch and reconcile before refreshing the model.

## 7. Orchestrate with Data Factory

Start with the manual upload from step 5 so that connection setup does not hide a transformation problem.

1. Create a Data pipeline in the same workspace, named `pl_northstar_snapshot`.
2. Add a Notebook activity for `00_bronze_snapshot`. Select the imported notebook and pass a string base parameter `batch_id` = `demo_2026_11`.
3. Add Notebook activities for `01_silver_transform` and `02_gold_publish`, using the same parameter.
4. Connect Bronze → Silver → Gold using **On success** dependencies. A failure must stop the chain.
5. Set a suitable timeout (the template uses one hour) and one retry with a 60-second interval. Run once and inspect each activity's output. Spark startup can take time.
6. Keep runs sequential. Use a new immutable batch ID for a different export, consistently across all three activities.
7. Only after Gold succeeds and the SQL endpoint shows the updated tables, refresh the semantic model. Add a semantic-model refresh activity after successful publication if it is available and configured in your tenant; otherwise refresh manually. The supplied template intentionally does not guess a semantic-model ID or connection.

### Optional: replace manual upload with Copy activities

You can ingest the published synthetic raw CSVs from this repository, or use your own fork. Pin the commit SHA you intend to reproduce before configuring Copy activities.

For each of the five filenames, add a Copy activity before Bronze:

- Source: an HTTP connection using the actual raw-file HTTPS URL from your repository. For a public repository, use anonymous authentication; never paste a private token into the pipeline definition.
- Relative source path, if the connection uses a base URL: `AIandBITechie/Microsoft-Fabric-Projects/YOUR_COMMIT_SHA/projects/northstar-retail-intelligence/data/raw/products.csv` (substitute each filename). Pin a commit so a changed branch cannot silently alter the teaching batch.
- Copy as **Binary** for a byte-preserving file copy. If using delimited text instead, enable the first-row header and preserve every source column; its bytes may differ, so use a new batch ID.
- Destination: the same Lakehouse's **Files** location `northstar/incoming`, with the exact filename such as `products.csv`.
- Run and preview/inspect the destination file. Repeat for stores, customers, channels and order_lines.
- Connect all five successful Copy activities to Bronze. Do not start Bronze while another copy is still updating incoming files. Freeze the source export during the run.

### Definition template for experienced readers

`fabric/pipelines/pipeline-content.template.json` contains three Notebook activities with On success dependencies. Its workspace/notebook IDs are deliberate placeholders. It is not ready for deployment until replaced.

```sh
python3 scripts/render_pipeline.py --workspace YOUR_WORKSPACE_GUID --bronze YOUR_BRONZE_NOTEBOOK_GUID --silver YOUR_SILVER_NOTEBOOK_GUID --gold YOUR_GOLD_NOTEBOOK_GUID --batch demo_2026_11 --output pipeline-content.json
```

The helper validates GUIDs and writes a definition file; it neither authenticates nor deploys. Use Fabric's supported item-definition import/update process for your environment, or use the UI steps above. Copy activities and semantic-model refresh are configured separately because they require tenant-specific connections. No pipeline was deployed or run as part of this local release.

## 8. Connect Power BI to the gold tables

1. Copy the Lakehouse SQL analytics endpoint's SQL connection string/server address and database name from Fabric. Do not use a OneLake file URL as the SQL server.
2. In Desktop's Manage parameters, set `SourceMode` exactly `Fabric`, `FabricServer` to the endpoint server, and `FabricDatabase` to the actual database name. `DataFolder` is then unused.
3. Refresh and authenticate through the normal Microsoft organizational-account flow. Do not put credentials in M, GitHub or the browser app. The account needs appropriate read access to the endpoint and its tables.
4. The M queries read `dbo.factsales`, `dbo.dimdate`, etc. If your Lakehouse uses another schema, update the schema reference in all seven queries deliberately.
5. Compare all-period and January–November 2026 totals with the local version. Check the six pages and RLS role again.

This model imports the endpoint's data. It will not change live when a notebook finishes: a successful model refresh is required. Direct Lake is a separate possible extension, not the storage mode of this supplied model.

## 9. Publish a Power BI app after verification

See [publishing.md](publishing.md). Publish the validated report and model to the intended workspace, configure source credentials and refresh, test permissions as an audience member, then create the app. A public browser portfolio and a Power BI service app have different access and licensing rules.

## When something fails

| Symptom | Check |
|---|---|
| Browser says it cannot load data | Use the localhost server, keep `data.json` beside `index.html`, and check the terminal/browser console |
| Desktop file-not-found error | `DataFolder` must point to gold CSVs, not the project root or raw folder |
| PBIP/report format error | Update Desktop and check relevant preview-format options; the report sources use PBIR 4.0 |
| Lakehouse path does not exist | Attach the correct default Lakehouse to that notebook and verify the Files folder |
| Batch source changed | Preserve the original bronze batch; choose a new batch ID for the new incoming export |
| Conflict or quarantine gate fails | Inspect source rows and reasons; resolve the input issue rather than disabling the gate |
| Missing SQL table | Confirm Gold succeeded and allow the SQL endpoint to synchronize; check database/schema/access |
| Browser and Power BI totals differ | Align dates and all filters, clear RLS, refresh the native model, then compare exact cents |
| Pipeline failed during Gold | Do not refresh the report; rerun and reconcile the same snapshot to complete publication |

## Official references

- [Power BI project report files and PBIR](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report)
- [Power BI semantic-model project files](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-dataset)
- [Fabric Copy activity](https://learn.microsoft.com/en-us/fabric/data-factory/copy-data-activity)
- [Lakehouse Copy connector](https://learn.microsoft.com/en-us/fabric/data-factory/connector-lakehouse-copy-activity)
- [Microsoft's notebook/pipeline learning lab](https://microsoftlearning.github.io/mslearn-fabric/Instructions/Labs/04-ingest-pipeline.html)
- [Fabric DataPipeline definition](https://learn.microsoft.com/en-us/rest/api/fabric/articles/item-management/definitions/datapipeline-definition)
- [Microsoft's TridentNotebook parameter example](https://github.com/microsoft/skills-for-fabric/blob/main/plugins/fabric-skills/skills/pipeline-migration/resources/notebook-activity-migration.md)

Menus and licensing can change. Follow the current Microsoft documentation for the environment where you deploy.
