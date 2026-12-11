# DHIS2 Web API data pull and cleaning demo

A small Python project showing how I pull data out of DHIS2 through its Web API, clean it, and summarise it with pandas, rather than exporting reports by hand.

## What this demonstrates
- Authenticating to the DHIS2 API
- Paging through organisation unit and data value results (DHIS2 caps each API response, so a real pull has to loop)
- Cleaning messy fields (blank values, inconsistent names) with pandas
- Producing a simple summary table a program manager could read

## Why it matters
At EpiC Liberia I built 100+ validation rules inside DHIS2 itself. This project shows the other half of that skill: pulling data *out* of DHIS2 for analysis that the built-in DHIS2 apps don't do, such as custom data quality checks or combining DHIS2 data with other sources.

## How to run it
This script is written against the public **DHIS2 Play demo server** (`https://play.dhis2.org/demo`), which anyone can use to practice, with the standard demo login `admin` / `district`. It needs internet access, so run it on your own computer:

```bash
pip install requests pandas
python pull_org_units.py
```

It will save a cleaned CSV of organisation units to `org_units_clean.csv` and print a summary of how many facilities are in each level (national, county, district, facility).

## Files
- `pull_org_units.py` — pulls and cleans the data
- `sample_output.csv` — example of what the cleaned output looks like, so this is reviewable without running the script

## Notes
No real patient or program data is used anywhere in this project. The demo server is DHIS2's own public training instance, built for exactly this kind of practice.
