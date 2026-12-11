# Portfolio: Shadrach B. Tokpah

Case studies from my work in health information systems, monitoring and evaluation, and technology leadership in Liberia. Program data is confidential, so these describe the problem, my approach and the results rather than sharing datasets.

---

## 1. Improving DHIS2 data quality on a USAID-funded HIV program

**Organisation:** Epic Liberia (FHI 360, USAID-funded), Lutheran Church · Monrovia · 2021–2022
**Role:** Data Analyst, DHIS2 and MEL
**Tools:** DHIS2 (Tracker, Maintenance app, Data Visualizer, Maps), Power BI, Tableau

**The problem**
Reports coming from subnational sites had frequent data entry errors and late submissions. That weakened the data used for USAID and PEPFAR reporting and program decisions.

**What I did**
- Built **100+ automated validation rules** in DHIS2 to catch errors at the point of entry, and ran routine data audits across reporting sites.
- Configured and maintained DHIS2 tracker programs, data elements, indicators and organisation units as donor requirements changed.
- Created **job aids** and led hands-on DHIS2 training for **20+ Ministry of Health officials and community health workers**.
- Built DHIS2 dashboards and GIS maps, and linked DHIS2 data to Power BI and Tableau for leadership reporting.
- Set up role-based access controls and wrote SOPs for rapid data restoration.

**Results**
- **80% reduction** in data entry anomalies
- **87% increase** in timely reporting compliance
- USAID and PEPFAR quarterly reports delivered on schedule

---

## 2. Designing a MEL database for a community health project

**Organisation:** YWCA / Ministry of Health SEED Project · Monrovia · March–July 2019
**Role:** Data Analyst
**Tools:** Excel, Power BI, Tableau, DHIS2 data standards

**The problem**
The project needed a reliable way to track indicators across target communities and beneficiary groups, and field data had accuracy problems.

**What I did**
- Designed and managed the project's core **MEL database** for tracking key indicators.
- Ran routine field monitoring, data cleaning cycles and new validation checks.
- Aligned project data with Ministry of Health standards so sub-national metrics could feed national systems such as DHIS2.
- Built dashboards showing spatial and demographic trends for project directors and Ministry stakeholders.
- Trained field officers and community volunteers, and created data collection toolkits.

**Results**
- **80% improvement** in field reporting accuracy
- Shorter reporting delays
- Statistical sections of quarterly and annual donor and government reports delivered

---

## 3. Moving core business systems to the cloud

**Organisation:** Stewart Corporation / UPS Liberia · Monrovia · 2020–2021
**Role:** Chief Technology Officer
**Tools:** AWS, Azure, zero-trust security architecture

**What I did**
- Set the company's technology strategy and budgeted roadmap.
- Led migration of legacy core systems to a secure hybrid cloud on AWS and Azure.
- Introduced zero-trust architecture and data governance protocols with the Cybersecurity and Risk Committee.
- Worked with product and business development leaders to launch customer-facing digital applications.

**Results**
- **5% improvement** in transaction processing efficiency and system uptime

---




## 4. ### Liberia Health Facility Access — Coverage Gap Analysis

A geographic access analysis built on the real, 533-facility LISGIS national
health facility dataset. For every point in the country, it computes the
straight-line distance to the nearest clinic, hospital, or health center
(using a KD-tree over 30,000+ grid points, solved in under a second), then
flags where coverage is weakest and ranks the best candidate sites for new
facilities — the kind of input a Ministry of Health or NGO planning team
uses before deciding where to invest.

**What makes it solid, not just a pretty map:**
- Runs on real national facility data, not invented sample points
- Excludes ocean/far-border grid points instead of wrongly scoring them as
  "underserved land" (no country-boundary file was available, so the
  service area is approximated from a buffered hull of the facility
  footprint itself)
- 14 passing unit tests covering distance math, nearest-facility lookup,
  and the area mask
- A hand-written, dependency-free shapefile reader (no `geopandas`
  available in this environment), built directly from the public ESRI
  shapefile spec
- README documents real limitations plainly: straight-line vs. real travel
  distance, no population weighting yet, approximate land boundary — and
  what a production version would add

[View the project →](https://github.com/ShadrachTokpah/ShadrachTokpah/tree/main/liberia-health-access)

---

## 5. ### DHIS2 API Data Pipeline

A production-style client for pulling and validating organisation unit
data from a DHIS2 instance via its Web API: retry logic with exponential
backoff, environment-variable credentials (no hardcoded secrets), a
reusable pager for any DHIS2 endpoint, and a data-quality module that
flags duplicate IDs, orphaned units, and incomplete records. Verified with
6 passing unit tests that need no live network connection.

[View the project →](https://github.com/ShadrachTokpah/ShadrachTokpah/tree/main/dhis2-api-demo)


## Contact
📧 stokpah506@gmail.com · 📞 +231 889 784 398 · [GitHub profile](https://github.com/ShadrachTokpah)
