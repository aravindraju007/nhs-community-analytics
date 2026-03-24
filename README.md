# NHS Community Analytics Portfolio

A portfolio project demonstrating working knowledge of three key NHS datasets:
- **CSDS** – Community Services Data Set (v1.6)
- **MSDS** – Maternity Services Data Set (v2.0)
- **ECDS** – Emergency Care Data Set (v4.0)

Built using **Python** and **SQL** with fully synthetic data that mirrors real NHS field structures and submission tables.

---

## Project Structure

```
nhs-community-analytics/
│
├── README.md
├── data/
│   ├── synthetic_csds.csv        # Community services referrals, contacts, caseload
│   ├── synthetic_msds.csv        # Maternity pathway: booking to discharge
│   └── synthetic_ecds.csv        # Emergency department attendances
│
├── sql/
│   ├── csds_queries.sql           # Referral demand, wait times, caseload analysis
│   ├── msds_queries.sql           # Antenatal contacts, booking timeliness, outcomes
│   └── ecds_queries.sql           # ED attendances, acuity, disposal analysis
│
├── python/
│   ├── 01_generate_data.py        # Synthetic data generator for all 3 datasets
│   ├── 02_csds_analysis.py        # Demand & trend analysis – community services
│   ├── 03_msds_analysis.py        # Maternity pathway analysis
│   └── 04_ecds_analysis.py        # Emergency care attendance analysis
│
└── notebooks/
    ├── csds_exploration.ipynb     # Narrative walkthrough of CSDS data
    ├── msds_exploration.ipynb     # Narrative walkthrough of MSDS data
    └── ecds_exploration.ipynb     # Narrative walkthrough of ECDS data
```

---

## Dataset Overview

### CSDS – Community Services Data Set
- **Source:** NHS England (DAPB1069, v1.6 – live from January 2023)
- **Submission:** Monthly via SDCS Cloud
- **Coverage:** All publicly funded community health services in England
- **Key tables modelled:**
  - `CYP001` – Patient demographics
  - `CYP002` – GP practice
  - `CYP101` – Referral details (source, date, service type, RTT)
  - `CYP102` – Service/team type referred to
  - `CYP104` – Referral to treatment (RTT) period
  - `CYP201` – Care contacts (date, time, consultation mechanism)
- **Key analytical questions:** Referral demand, wait time performance, caseload by service type, did-not-attend (DNA) rates, urgent community response (UCR) 2-hour standard

### MSDS – Maternity Services Data Set
- **Source:** NHS England (v2.0 – live from April 2019)
- **Submission:** Monthly via SDCS Cloud
- **Coverage:** All NHS-funded maternity services from first antenatal booking to discharge
- **Key tables modelled:**
  - `MSD001` – Mother demographics
  - `MSD101` – Booking appointment details (gestation at booking)
  - `MSD201` – Antenatal care contacts
  - `MSD301` – Labour and delivery
  - `MSD401` – Baby demographics and outcomes
  - `MSD501` – Postnatal care
- **Key analytical questions:** Booking timeliness (<10 weeks), continuity of carer, mode of delivery, smoking status, breastfeeding initiation, deprivation-linked inequalities

### ECDS – Emergency Care Data Set
- **Source:** NHS England (CDS Type 011, v4.0 – mandated July 2024)
- **Submission:** Daily via SUS+ (Secondary Uses Service)
- **Coverage:** All urgent and emergency care providers in England
- **Key fields modelled:**
  - Patient demographics (age, gender, ethnicity, IMD decile)
  - `Arrival_Date`, `Arrival_Time`, `Departure_Date`, `Departure_Time`
  - `AcuityCode` – Manchester Triage Score (1–5)
  - `ChiefComplaint_SNOMED` – Chief complaint (SNOMED CT)
  - `Diagnosis_SNOMED` – Diagnosis (SNOMED CT)
  - `DisposalCode` – Outcome (admitted, discharged, referred, etc.)
  - `AttendanceSource` – How the patient arrived/was referred
- **Key analytical questions:** 4-hour standard, acuity distribution, left without being seen (LWBS), attendance source (GP, 999, self-referral), seasonal demand

---

## How to Run

### Prerequisites
```bash
pip install pandas numpy matplotlib seaborn faker
```

### Generate synthetic data
```bash
python python/01_generate_data.py
```
This creates all three `.csv` files in the `data/` folder.

### Run analysis scripts
```bash
python python/02_csds_analysis.py
python python/03_msds_analysis.py
python python/04_ecds_analysis.py
```

### SQL queries
Load any of the CSV files into SQLite (or your preferred engine) and run the queries in `sql/`.

---

## Learning Notes

This project was built to develop working knowledge of NHS community datasets. Key learning points:

- CSDS and MSDS share structural similarities — both use a patient-level, output-based model submitted monthly to SDCS Cloud
- ECDS is submitted daily via SUS+ and replaced the older HES A&E dataset from April 2020
- All three datasets use pseudonymised patient identifiers (Token_Person_ID) to enable linkage
- SNOMED CT is the clinical coding standard across ECDS (diagnoses, chief complaints); CSDS and MSDS use a mix of national code sets
- Information governance and UK GDPR apply to all secondary uses of these datasets

---

## References

- [CSDS v1.6 – NHS England](https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-sets/community-services-data-set)
- [MSDS v2.0 – NHS England](https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-sets/maternity-services-data-set)
- [ECDS – NHS England](https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-sets/emergency-care-data-set-ecds/data-product)
- [NHS Data Model and Dictionary](https://www.datadictionary.nhs.uk/)

---

*All data in this repository is fully synthetic and does not represent real patients or organisations.*
