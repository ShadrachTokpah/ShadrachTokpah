# DHIS2 Web API data pull, cleaning and quality-check tool

A small Python tool that connects to DHIS2, pulls organisation unit data through the Web API, cleans it, runs data quality checks, and saves a tidy CSV — rather than exporting reports by hand.

## What this demonstrates
- A reusable `DHIS2Client` class with **retry and exponential backoff**, since field internet connections drop mid-request
- **No hardcoded credentials** — the base URL, username and password are read from environment variables (`DHIS2_BASE_URL`, `DHIS2_USERNAME`, `DHIS2_PASSWORD`), falling back to the public demo login
- **Proper logging** instead of scattered print statements
- A **data quality module** (`data_quality.py`) that checks for duplicate IDs, orphaned organisation units (a child pointing to a parent that doesn't exist), blank or suspiciously short names, and an overall completeness score
- **Unit tests with no network required** (`tests/test_data_quality.py`) — 6 tests, run in milliseconds, proving the logic is correct without needing a live server
- A command-line interface (`--output`, `--level`, `--verbose`)

## Why it matters
At EpiC Liberia I built 100+ validation rules *inside* DHIS2 itself. This project is the other half of that skill: pulling data *out* of DHIS2 for the kind of custom data quality analysis DHIS2's own apps don't do, written the way a real data engineering team would structure it — testable, configurable, and safe to hand to someone else to run.

## How to run it
This defaults to DHIS2's public **Play demo server** (`play.dhis2.org/demo`, login `admin`/`district`), built by DHIS2 for exactly this kind of practice. It needs internet access, so run it on your own computer:

```bash
pip install -r requirements.txt
python pull_org_units.py --output org_units_clean.csv

# Run the tests (no internet needed)
python -m unittest discover tests -v

# Filter to just facility-level units and see detailed logs
python pull_org_units.py --level 4 --output facilities_only.csv --verbose
```

To point it at a different DHIS2 instance (never put real credentials in the code):
```bash
export DHIS2_BASE_URL="https://your-instance.org/api"
export DHIS2_USERNAME="your_username"
export DHIS2_PASSWORD="your_password"
python pull_org_units.py
```

## Files
- `dhis2_client.py` — the reusable API client (retries, logging, pagination)
- `data_quality.py` — the data quality checks
- `pull_org_units.py` — the command-line tool that ties it together
- `tests/test_data_quality.py` — unit tests (no network needed)
- `requirements.txt`
- `sample_output.csv` — example of the cleaned output, reviewable without running anything

## Honest note
I wrote and unit-tested this tool's logic, but the environment I'm writing it in has no internet access beyond code package registries, so I could not run it live against the demo server myself. Run the two commands above to see it work end to end.
