# Microsoft Fabric Projects

Practical analytics case studies by **Mohith Reddy**. Start with the business question, inspect the data, and follow the implementation through to a usable reporting experience.

## Featured project: Northstar Retail Intelligence Lab

Northstar is growing sales, but its margin rate is slipping and delivery promises are getting harder to keep. This fictional retail case study follows those questions from source exports through Microsoft Fabric and Power BI project source.

**[Explore the live interactive demo](https://aiandbitechie.github.io/Microsoft-Fabric-Projects/)** · **[Follow the beginner walkthrough](projects/northstar-retail-intelligence/docs/walkthrough.md)** · **[Download the complete project](northstar-fabric-v1.0.zip)**

![Northstar dashboard](projects/northstar-retail-intelligence/docs/screenshots/desktop-preview.png)

| Explore | Included |
|---|---|
| Sample business data | 13,812 orders; 27,788 accepted order lines; deliberate quality issues |
| Fabric implementation | Bronze, silver and gold notebooks; Data Factory pipeline template; SQL reconciliation |
| Power BI source | Six pages, 55 native visuals, 20 DAX measures and an example RLS role |
| Interactive browser demo | Six views, shared filters, order details, CSV export and a freight scenario |
| Learning guide | Architecture, metric definitions, data dictionary and a step-by-step walkthrough |

[Browse all project files](projects/northstar-retail-intelligence/) · [Read the project README](projects/northstar-retail-intelligence/README.md) · [See validation evidence](projects/northstar-retail-intelligence/docs/validation.md)

The browser demo is a custom public demonstration using synthetic data, not an embedded Power BI report. Fabric execution and native Power BI Desktop/service validation are still pending. No production client outcomes are claimed.

## Repository layout

```text
projects/
  northstar-retail-intelligence/   Complete source, data, notebooks and Power BI project
northstar-fabric-v1.0.zip          Downloadable project package
.github/workflows/               Validation and free GitHub Pages deployment
```

To run locally, open the project folder and follow its README. The public demo requires no Microsoft sign-in. Native Microsoft services have their own licensing requirements.

[Mohith Reddy’s portfolio](https://aiandbitechie.github.io/) · [LinkedIn](https://www.linkedin.com/in/mohithpatlolla/) · Code and synthetic data: [MIT license](projects/northstar-retail-intelligence/LICENSE)
