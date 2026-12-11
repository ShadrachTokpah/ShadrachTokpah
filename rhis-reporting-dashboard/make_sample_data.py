"""
Generate a SAMPLE monthly reporting dataset for demo purposes, using real
facility names (borrowed from the liberia-health-access project's LISGIS
data, if available) but entirely synthetic reporting numbers.

This exists only so the dashboard has something realistic to render for a
demo. A real deployment points dhis2_client.py at an actual DHIS2 instance
instead — see README.md.
"""
import csv
import os
import random

random.seed(42)

REAL_FACILITY_NAMES = [
    "Dagweh Town Clinic", "Votor Clinic", "Beh Town Clinic", "Dr Barcolleh Health Center",
    "Redemption Hospital", "Phebe Hospital", "JFK Memorial Hospital", "Tubmanburg Health Center",
    "Ganta United Methodist Hospital", "C.B. Dunbar Maternity Hospital", "Bensonville Clinic",
    "Fishtown Clinic", "Zwedru Government Hospital", "Sanniquellie Government Hospital",
    "Tappita Clinic", "Bopolu Health Center", "Kakata Clinic", "Buchanan Government Hospital",
    "Robertsport Clinic", "Voinjama Health Center", "Pleebo Health Center", "Harper Hospital",
    "Gbarnga Government Hospital", "Barclayville Clinic",
]

PERIODS = [f"2026-{m:02d}" for m in range(1, 8)]  # Jan-Jul 2026


def generate(out_path, n_facilities=20):
    facilities = random.sample(REAL_FACILITY_NAMES, min(n_facilities, len(REAL_FACILITY_NAMES)))
    # Give each facility a baseline reliability (most are good, a handful are weak reporters)
    reliability = {f: random.choice([0.95, 0.95, 0.9, 0.85, 0.6, 0.5]) for f in facilities}
    baseline_cases = {f: random.randint(15, 60) for f in facilities}

    rows = []
    for facility in facilities:
        rel = reliability[facility]
        base = baseline_cases[facility]
        for period in PERIODS:
            expected = 1
            submitted = 1 if random.random() < rel else 0
            on_time = 1 if (submitted and random.random() < 0.85) else 0
            # normal month-to-month noise
            value = max(0, int(random.gauss(base, base * 0.08))) if submitted else 0
            rows.append([facility, period, expected, submitted, on_time, value])

    # Inject one obvious data-entry-style spike for the outlier detector to catch
    spike_facility = facilities[0]
    spike_period = PERIODS[-1]
    for row in rows:
        if row[0] == spike_facility and row[1] == spike_period:
            row[4] = 1  # make sure it was submitted and on time
            row[3] = 1
            row[5] = baseline_cases[spike_facility] * 10  # e.g. an extra zero typed in

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["facility", "period", "expected_reports", "reports_submitted",
                          "reports_on_time", "indicator_value"])
        writer.writerows(rows)
    print(f"Wrote {len(rows)} sample rows for {len(facilities)} facilities to {out_path}")


if __name__ == "__main__":
    generate(os.path.join(os.path.dirname(__file__), "sample_data", "sample_reporting_data.csv"))
