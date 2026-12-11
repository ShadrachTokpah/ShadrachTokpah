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

## 4. DHIS2 Web API data pull and cleaning demo

**Tools:** Python, pandas, requests

I wrote a script that authenticates to a DHIS2 instance, pages through the Web API to pull organisation unit data, cleans it with pandas, and prints a summary by level (national, county, district, facility). It's built against DHIS2's own public Play demo server, so anyone can run it.

This is the data-pulling half of the DHIS2 skill I already use inside the platform: instead of exporting reports by hand, the data comes out programmatically, ready for custom analysis DHIS2's built-in tools don't do.

📂 [View the code](dhis2-api-demo/)

---

## 5. Liberia health facility coverage map (demo)

**Tools:** Python, pandas, matplotlib

A scripted map of sample health facility coverage across Liberia's counties: dot size shows the number of facilities, colour shows a coverage percentage. **The figures are invented sample data for demonstration**, not real Ministry of Health or DHIS2 numbers.

This stands in for a full QGIS workflow while I train on QGIS. The plan: once I have the real county boundary files and facility data, rebuild this as a proper choropleth map in QGIS.

📂 [View the code](liberia-facility-map/)

## Contact
📧 stokpah506@gmail.com · 📞 +231 889 784 398 · [GitHub profile](https://github.com/ShadrachTokpah)
