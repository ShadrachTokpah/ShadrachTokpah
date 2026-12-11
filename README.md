# RHIS Reporting Dashboard — Data Quality & Donor Reporting Tool

A tool that turns raw facility reporting data (from DHIS2 or any routine
health information system) into the two things an M&E/HMIS team actually
needs every month:

1. **A dashboard** showing which facilities are reporting completely and
   on time, and which data points look like errors worth checking before
   they go in a report.
2. **A one-page PDF summary** ready to attach to a donor report.

This is built to match real, current job duties in Liberia's health data
sector — "facilitate monthly data review meetings," "prepare monitoring
summaries for donor reporting," "support HMIS/DHIS2 data entry,
validation, and analysis" (these are from real current Data Visibility
Advisor postings — see the pitch section below).

## What it computes

- **Completeness %** — of expected reports, how many were actually submitted.
- **Timeliness %** — of submitted reports, how many arrived on time.
- **Outlier detection** — flags indicator values that are unusual relative
  to *that facility's own history*, using a robust median/MAD z-score
  (not a fixed number), because a hospital and a small clinic have very
  different normal ranges. Importantly, months with **no submitted
  report are excluded from outlier detection** — a missing report is a
  completeness problem, not a data-value anomaly, and conflating the two
  was an actual bug caught and fixed during testing (see tests).

## Why this is sellable, not just a demo

- **It's genuinely useful on day one.** Point `dhis2_client.py` at a real
  DHIS2 instance (credentials via environment variables, already has
  retry/backoff built in from the dhis2-api-demo project) or hand it a
  CSV export, and it produces real output.
- **20 passing unit tests** cover the rate formulas, facility flagging,
  outlier detection — including a regression test proving the tool does
  *not* falsely flag missing reports as data outliers (a bug caught by
  testing, not invented after the fact) — plus the DHIS2 Analytics API
  reshaping logic in `pull_reporting_data.py`.
- **A real pull script, not just a client.** `pull_reporting_data.py`
  pulls reporting-rate and indicator data from a live DHIS2 instance via
  its Analytics API and reshapes it directly into the format
  `build_dashboard.py` needs — this used to be a manual step described in
  prose; now it's one command.
- **No paid dependencies.** Pandas, NumPy, Matplotlib, ReportLab — all
  free, all already used elsewhere in this portfolio.
- **Output formats match how NGOs actually work:** an HTML dashboard for
  screen-sharing in a data review meeting, a PDF for a donor report
  attachment, and CSVs for further analysis in Excel or Stata.

## Honest limitations

- **Outlier detection is a screening tool, not a verdict.** A flagged
  value needs a human to check it (was it a real event, or a typo?). It
  will also miss genuine but comparatively small-magnitude errors that
  stay within a facility's observed range.
- **This does not replace DHIS2's own built-in reporting-rate analytics**
  — it's a lighter, more customizable layer on top, useful when a project
  needs a shareable summary that doesn't require DHIS2 login access
  (e.g. for a donor who shouldn't have system access).
- **The sample data in `sample_data/` is synthetic**, generated from real
  Liberia facility names (borrowed from the `liberia-health-access`
  project) but invented reporting numbers — clearly labeled as sample
  throughout, including in the dashboard's own title field.
- **`pull_reporting_data.py` has not been run against a live DHIS2
  server**, because this sandbox has no general internet access. It's
  written against DHIS2's documented Analytics API response format
  (headers/rows/metaData — a stable, widely-used contract) and the
  reshaping logic is tested against hand-built fixture responses that
  match that shape (`tests/test_pull_reporting_data.py`), but "matches
  the documented format" is not the same as "verified against a real
  server." **Before using it for a real client, run it once against their
  DHIS2 instance (or the public `play.dhis2.org` demo) and check a
  handful of rows by hand** against what you'd see in DHIS2's own
  reporting-rate dashboard.

## Running it

```bash
pip install -r requirements.txt
python3 -m unittest discover tests -v        # 20 tests, all offline

# regenerate the sample dataset (optional - one is already included)
python3 make_sample_data.py

# build the dashboard + PDF from sample data
python3 build_dashboard.py --input sample_data/sample_reporting_data.csv --output-dir output
python3 build_pdf_summary.py --input sample_data/sample_reporting_data.csv --output-dir output
```

To run against a real DHIS2 instance:

```bash
export DHIS2_BASE_URL="https://your-instance.org/api"
export DHIS2_USERNAME="..."
export DHIS2_PASSWORD="..."   # never hardcode credentials in a script

python3 pull_reporting_data.py \
    --dataset-uid <your dataSet UID> \
    --data-element-uid <your data element UID> \
    --org-unit <org unit or org unit group UID> \
    --periods LAST_6_MONTHS \
    --output reporting_data.csv

python3 build_dashboard.py --input reporting_data.csv --output-dir output
python3 build_pdf_summary.py --input reporting_data.csv --output-dir output
```

Remember to verify a handful of rows by hand the first time against a
real server (see Honest Limitations above).

---

## Pitching this to an NGO (for the person building this, not the client)

This tool is positioned to match specific, currently active roles in
Liberia's health data sector:

- **Pact's ACHIEVE project** is actively hiring multiple **Data
  Visibility Advisor** / **County MNCH Data Visibility Lead** roles
  across Liberian counties, built around exactly this work: HMIS/DHIS2
  validation, monthly data review meetings, donor reporting summaries.
- **Last Mile Health** has run paid short-term consultancies on DHIS2-
  based data quality and geospatial work.
- **FHI 360 (EpiC)**, **Jhpiego**, and others post HIS/M&E roles with
  overlapping requirements.

**A realistic way to sell this**, since none of these organizations will
buy "software" outright from an unknown vendor sight unseen:

1. **Lead with the free demo.** Show the dashboard and PDF built on
   sample data (or, better, data from a short unpaid pilot on one
   county's real reporting data, with their permission) in an interview
   or a direct pitch email.
2. **Sell the service, not the code.** Most of these organizations pay
   for a person (consultant/advisor) who happens to bring this tool, not
   a software license — so frame it as "I bring this dashboard as part
   of the work," not "buy my app." This matches how the actual job
   postings are structured (paid consultancy days/roles, not software
   licensing).
3. **A plausible pricing structure if a smaller NGO wants it as a
   standalone service:** a one-time setup/customization fee (connecting
   it to their specific DHIS2 instance and indicators) plus either a
   monthly retainer for generating the reports, or training their own
   staff to run it (`python3 build_dashboard.py ...` is a single command
   once set up) and charging only for setup + support.
4. **Don't oversell the outlier detection as "AI" or "automatic error
   detection."** Being precise about what it actually does (flags values
   worth a second look, using transparent statistics) is more credible
   to a technical reviewer than inflated claims — and these job postings
   specifically value "familiarity with MOH information systems" and
   "data quality protocols," i.e. a demonstrated understanding of the
   domain, not just a flashy demo.
