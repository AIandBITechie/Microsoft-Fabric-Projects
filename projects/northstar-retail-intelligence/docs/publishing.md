# Publish when the project is ready

The project source is published in [Microsoft Fabric Projects](https://github.com/AIandBITechie/Microsoft-Fabric-Projects), with a [public browser demo](https://aiandbitechie.github.io/Microsoft-Fabric-Projects/). Fabric workspace execution and native Power BI app publication remain separate, uncompleted steps. No LinkedIn post is created by this repository.

## Free public browser demo

The static browser app can be hosted with your existing GitHub Pages portfolio. Publish **only `dashboard/dist/`** to a project subfolder such as `projects/northstar/`, or use a separate project repository and a Pages build workflow. Keep its index, scripts, stylesheet and `data.json` together. Test the resulting URL on a phone and desktop before linking it from LinkedIn.

The dashboard is deliberately self-contained: there is no analytics tracker, remote script, remote font, API credential or server database. The included content-security policy restricts loaded resources to the same origin. Use HTTPS on the public host. This is a small static demonstration, not a security guarantee against every hosting or browser issue.

All data in a public JavaScript app is public. A filter, hidden tab or obscured URL cannot protect confidential data. Keep this version synthetic. Do not replace its file with real client or customer information.

A repository description could be:

> Northstar Retail Intelligence Lab: a reproducible Microsoft Fabric and Power BI learning project with synthetic retail data, quality gates, an editable six-page report and an interactive browser demo.

Use an accurate project status: **local demo and source validated; native tenant deployment pending** until the Desktop and Fabric checks have actually passed. A public project demonstrates what a reviewer can inspect; it should not be described as a completed client implementation.

## Native Power BI app

After following the walkthrough and validating the native report:

1. Publish the report and semantic model from Desktop to the intended Fabric/Power BI workspace.
2. In the service, configure the semantic model's cloud connection/credentials for the Fabric SQL analytics endpoint. Keep authentication in the service, not in source code.
3. Run a model refresh and inspect the report. Confirm all-period and selected-period totals, slicers, page layout, tooltips and export behavior.
4. If using the example RLS role, assign only the intended test users under the model's security settings. Test with a Viewer/audience account; workspace editing roles are not a substitute for an RLS audience test. The disconnected quality audit remains full-batch.
5. Choose Create app from the workspace. Name it **Northstar · Retail Intelligence Lab**, give a clear synthetic-data description, select the report, define the intended audience and publish.
6. Open the app as an audience member. Confirm the app's content and access, not just the workspace owner's view. Update the app after subsequent report changes.
7. Refresh the import model only after successful gold publication and SQL endpoint synchronization. Avoid overlapping ingestion/model refresh runs.

App publishing generally requires Pro or PPU, and viewer requirements depend on licensing and capacity. Consult [Microsoft's app publishing guide](https://learn.microsoft.com/en-us/power-bi/collaborate-share/service-create-distribute-apps) and [license capabilities](https://learn.microsoft.com/en-us/power-bi/fundamentals/service-features-license-type). Do not assume a free account or small Fabric capacity makes app access free for every external recruiter.

Do not use Publish to web as a shortcut for confidential data. For this portfolio, the synthetic browser app is the accessible public demonstration; the authenticated native Power BI app can remain a separately tested deliverable.

## Suggested release evidence

- Screenshot of the validated native Power BI overview.
- Screenshot of a successful Fabric pipeline run and gold totals.
- A short clip showing a filter, a supporting detail and a business interpretation.
- GitHub README with the browser link, reproduction steps and explicit limitations.
- A specific explanation of one design choice: for example, why late orders use a distinct basket count instead of summing line-level flags.

## Useful next iterations

1. Move driver-based validation to distributed Spark and benchmark it with a larger generated dataset.
2. Add separate orders, shipment events and return transactions, with an agreed financial-period treatment.
3. Implement incremental loads with watermarks, late-arriving changes, deterministic MERGE keys and a restart test.
4. Compare the current Import model with Direct Lake in an actual Fabric workspace.
5. Add a user-region security mapping and verify it using real test identities.
6. Add a deployment pipeline and automated native refresh checks after a verified first deployment.

These are follow-on ideas, not claims about capabilities already implemented.
