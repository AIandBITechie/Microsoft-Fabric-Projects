# Validation record · 2026-12-06

This is the local-first release. The table below distinguishes observed results from work that still needs a Microsoft environment.

| Check | Result | Evidence / boundary |
|---|---|---|
| Reference transformation | Passed | Fixed full-batch counts and monetary totals match; all source rows accounted for |
| Quality failures | Passed | Exact duplicates removed; conflicting duplicates and duplicate dimension keys fail; invalid records quarantined |
| Monetary edge cases | Passed | Partial/full refunds, cent rounding and retained freight checked against hand-calculated expectations |
| Referential integrity | Passed | Unique accepted line IDs; no orphan dimension keys; consistent order headers |
| Source snapshot | Passed locally | Bronze notebook code exercised with a temporary local folder: repeat unchanged batch is safe; changed input is rejected |
| Notebook source | Passed | Code cells compile; Silver embeds the same reference transformation used for local output |
| Browser calculations | Passed | Six Node tests including fixed totals, distinct order delivery, filter composition, weighted margins, search and empty selections |
| Python suite | Passed | Twelve tests; no failures |
| PBIP/PBIR JSON structure | Passed | 67 schema-based files validated against 12 official Microsoft schemas |
| Report source references | Passed | 55 visuals reference existing model columns/measures; bounds fit six page canvases; no same-table column/measure name collisions |
| Desktop browser layout | Passed in the local browser | Overview visually inspected at desktop width; cards fit; no document-wide overflow; screenshot included |
| Mobile browser layout | Passed in the local browser | All six views checked at a narrow 351px viewport (336px content area with scrollbar); no document-wide overflow or overflowing KPI text; tables scroll inside their containers |
| Browser interactions | Passed | Shared region filter, clickable category filter, six pages, 50% freight scenario, full-basket dialog, metric dialog, pagination, search, reset, reversed dates and empty search |
| CSV download | Passed | Searching O006063 exported exactly its two lines; net revenue $496.94 |
| Browser console | Passed | No error or warning entries at the end of the checks |
| Architecture image | Passed | SVG visually reviewed; PNG version included |
| Fabric Spark execution | **Not run** | No tenant/capacity used; Delta writes and endpoint behavior require workspace testing |
| Data Factory deployment/run | **Not run** | Template and UI guide supplied; IDs/connections still need your workspace |
| Power BI Desktop refresh/render | **Not run** | No Windows Desktop runtime used; DAX/M execution and visual rendering still require native validation |
| Power BI service app / audience RLS | **Not run** | Publishing, credentials, refresh, licenses and actual audience access remain deployment steps |
| Public hosting / GitHub Actions | **Not run** | Local package only; the workflow is supplied for a future repository |

Screenshots show the **custom browser demonstration**, not a native Power BI report or a Fabric pipeline execution.

## Repeat the checks

From the extracted project folder:

```sh
python3 -m unittest discover -s tests -v
node --test tests/metrics.test.mjs
```

For optional official-schema validation, use a virtual environment:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install 'jsonschema>=4.22,<5'
.venv/bin/python scripts/validate_powerbi_schema.py
```

On Windows, use `.venv\Scripts\python.exe` instead. The first schema check downloads public JSON schemas from [Microsoft's repository](https://github.com/microsoft/json-schemas); later checks use the temporary cache. Schemas validate file structure, not business semantics or native rendering. `model.bim` is checked by project-specific reference tests, not by those report JSON schemas.

## Native acceptance checklist

Before describing this as deployed, complete these checks in your own environment:

- Open and refresh the PBIP in Power BI Desktop; inspect every page and slicer.
- Run all three notebooks in a dedicated Fabric Lakehouse, then rerun the unchanged batch.
- Confirm gold row counts and monetary totals using `fabric/reconcile.sql`.
- Exercise a failed pipeline input; confirm Gold/model refresh does not run after failure.
- Refresh the model through the SQL endpoint; compare the exact same date/filter selections.
- Check the SouthRegionExample role and its full-batch audit behavior.
- Publish the intended app, configure credentials/refresh and test with an actual audience account.

A successful local test is useful evidence; it is not proof of a successful native deployment.
