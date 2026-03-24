"""
01_generate_data.py
-------------------
Generates synthetic data for three NHS datasets:
  - CSDS  (Community Services Data Set v1.6)
  - MSDS  (Maternity Services Data Set v2.0)
  - ECDS  (Emergency Care Data Set v4.0)

All field names and code values mirror real NHS Technical Output Specifications.
Data is fully synthetic — no real patient information.
"""

import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
import os

# ── Reproducibility ──────────────────────────────────────────────────────────
np.random.seed(42)
random.seed(42)

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
os.makedirs(OUTPUT_DIR, exist_ok=True)

N_CSDS = 2000   # referral records
N_MSDS = 1000   # maternity pathway records
N_ECDS = 3000   # emergency attendance records


# ── Helper functions ──────────────────────────────────────────────────────────

def random_date(start: datetime, end: datetime) -> datetime:
    delta = end - start
    return start + timedelta(days=random.randint(0, delta.days))

def random_nhs_number() -> str:
    """Generate a plausible fake NHS number (10 digits)."""
    return "".join([str(random.randint(0, 9)) for _ in range(10)])

def random_token_id() -> str:
    """Pseudonymised patient identifier used across NHS datasets."""
    return f"TOK{random.randint(100000, 999999)}"

def random_org_code() -> str:
    """Fake ODS provider code (3-char alpha + digit)."""
    letters = "ABCDEFGHJKLMNPQRSTVWXYZ"
    return random.choice(letters) + random.choice(letters) + random.choice(letters) + str(random.randint(1, 9))

def age_group(age: int) -> str:
    if age < 18: return "Under 18"
    if age < 35: return "18-34"
    if age < 50: return "35-49"
    if age < 65: return "50-64"
    if age < 75: return "65-74"
    return "75+"

# Reference code sets derived from NHS Data Dictionary / CSDS-MSDS-ECDS TOS

ETHNICITIES = {
    "A": "White - British",
    "B": "White - Irish",
    "C": "White - Other",
    "D": "Mixed - White and Black Caribbean",
    "E": "Mixed - White and Black African",
    "F": "Mixed - White and Asian",
    "G": "Mixed - Other",
    "H": "Asian - Indian",
    "J": "Asian - Pakistani",
    "K": "Asian - Bangladeshi",
    "L": "Asian - Other",
    "M": "Black - Caribbean",
    "N": "Black - African",
    "P": "Black - Other",
    "R": "Chinese",
    "S": "Other ethnic group",
    "Z": "Not stated",
    "99": "Not known",
}

GENDERS = {1: "Male", 2: "Female", 9: "Not specified"}

GP_PRACTICE_CODES = [f"G{random.randint(10000, 99999)}" for _ in range(50)]

# ── 1. CSDS – Community Services Data Set ─────────────────────────────────────
# Mirrors key fields from CYP101 (Referral), CYP102 (Service/Team), CYP201 (Care Contact)

def generate_csds(n: int) -> pd.DataFrame:
    """
    Simulates a flattened CSDS extract combining:
      CYP001  Patient demographics
      CYP101  Referral record
      CYP102  Service/team type referred to
      CYP104  Referral to treatment (RTT) period
      CYP201  Care contact summary (first contact)
    """

    # CSDS service types (SERVICE OR TEAM TYPE REFERRED TO FOR COMMUNITY CARE)
    service_types = {
        "01": "District Nursing",
        "02": "Health Visiting",
        "03": "Community Physiotherapy",
        "04": "Community Occupational Therapy",
        "05": "Speech and Language Therapy",
        "06": "Community Podiatry",
        "07": "Community Dietetics",
        "08": "Community Paediatrics",
        "09": "School Nursing",
        "10": "Tissue Viability",
        "11": "Community Mental Health (Adults)",
        "13": "Urgent Community Response",
        "32": "Weight Management",
    }

    # Source of referral codes (SOURCE OF REFERRAL FOR COMMUNITY)
    referral_sources = {
        "01": "Self Referral",
        "02": "GP",
        "03": "Other Primary Health Care",
        "04": "A&E Department",
        "05": "Consultant (Outpatient)",
        "06": "Inpatient Transfer",
        "07": "Community Nursing",
        "08": "Social Services",
        "17": "NHS 111",
        "18": "Pharmacy",
    }

    # Referral closure reasons
    closure_reasons = {
        "01": "Treatment Completed",
        "02": "Patient Declined Treatment",
        "03": "Referred to Another Service",
        "04": "Patient Moved",
        "05": "Did Not Attend",
        "10": "Death",
    }

    # Consultation mechanism codes (v1.6 – replaces 'Consultation Medium Used')
    consultation_mechanisms = {
        "01": "Face to face",
        "02": "Telephone",
        "03": "Telemedicine – video consultation",
        "04": "Talk type for person unable to speak",
        "98": "Other",
    }

    start_date = datetime(2023, 1, 1)
    end_date   = datetime(2024, 12, 31)

    records = []
    for _ in range(n):
        token_id       = random_token_id()
        age            = random.randint(0, 95)
        gender_code    = random.choices([1, 2, 9], weights=[48, 50, 2])[0]
        ethnicity_code = random.choices(list(ETHNICITIES.keys()),
                                        weights=[30,3,4,2,1,1,1,5,4,3,2,3,3,2,2,3,10,1])[0]
        imd_decile     = random.randint(1, 10)
        gp_code        = random.choice(GP_PRACTICE_CODES)
        org_code       = random_org_code()

        referral_date  = random_date(start_date, end_date)
        service_code   = random.choices(list(service_types.keys()),
                                        weights=[15,12,12,8,7,5,5,5,5,4,8,6,3])[0]
        source_code    = random.choices(list(referral_sources.keys()),
                                        weights=[5,35,10,10,10,5,5,5,8,7])[0]

        # Waiting days (RTT) – skewed: most short, some long-waiters
        wait_days      = int(np.random.exponential(scale=14))
        wait_days      = min(wait_days, 365)
        rtt_start_date = referral_date
        first_contact_date = referral_date + timedelta(days=wait_days)

        # Whether referral is still open
        is_closed      = random.random() > 0.25
        closure_date   = first_contact_date + timedelta(days=random.randint(1, 180)) if is_closed else None
        closure_reason = random.choice(list(closure_reasons.keys())) if is_closed else None

        # DNA flag
        dna_flag       = random.random() < 0.08  # ~8% DNA rate

        consultation   = random.choices(list(consultation_mechanisms.keys()),
                                        weights=[55, 25, 12, 1, 7])[0]

        records.append({
            # Patient (CYP001)
            "Token_Person_ID":        token_id,
            "Age_At_Referral":        age,
            "Age_Group":              age_group(age),
            "Gender_Code":            gender_code,
            "Gender_Desc":            GENDERS[gender_code],
            "Ethnicity_Code":         ethnicity_code,
            "Ethnicity_Desc":         ETHNICITIES[ethnicity_code],
            "IMD_Decile":             imd_decile,
            # GP (CYP002)
            "GP_Practice_Code":       gp_code,
            # Referral (CYP101 / CYP102)
            "Provider_Org_Code":      org_code,
            "Referral_Date":          referral_date.date(),
            "SourceOfReferral_Code":  source_code,
            "SourceOfReferral_Desc":  referral_sources[source_code],
            "ServiceType_Code":       service_code,
            "ServiceType_Desc":       service_types[service_code],
            "Referral_CloseDate":     closure_date.date() if closure_date else None,
            "Referral_ClosureReason": closure_reasons.get(closure_reason, None),
            # RTT (CYP104)
            "RTT_StartDate":          rtt_start_date.date(),
            "WaitingDays_RTT":        wait_days,
            "WaitOver18Weeks":        wait_days > 126,
            # Care contact (CYP201)
            "Contact_Date":           first_contact_date.date() if first_contact_date <= end_date else None,
            "ConsultationMechanism":  consultation_mechanisms[consultation],
            "DNA_Flag":               dna_flag,
        })

    df = pd.DataFrame(records)
    df["Referral_Date"]   = pd.to_datetime(df["Referral_Date"])
    df["Contact_Date"]    = pd.to_datetime(df["Contact_Date"])
    df["RTT_StartDate"]   = pd.to_datetime(df["RTT_StartDate"])
    return df


# ── 2. MSDS – Maternity Services Data Set ─────────────────────────────────────
# Mirrors key fields from MSD001 (mother), MSD101 (booking), MSD301 (delivery), MSD401 (baby)

def generate_msds(n: int) -> pd.DataFrame:
    """
    Simulates a flattened MSDS extract combining:
      MSD001  Mother demographics
      MSD101  Booking appointment
      MSD201  Antenatal care contacts
      MSD301  Labour and delivery
      MSD401  Baby outcome
      MSD501  Postnatal care summary
    """

    # Delivery methods (METHOD OF DELIVERY)
    delivery_methods = {
        "0": "Spontaneous Vertex",
        "1": "Spontaneous Other Cephalic",
        "2": "Low Forceps – Not Breech",
        "3": "Other Forceps – Not Breech",
        "4": "Ventouse – Vacuum Extraction",
        "5": "Breech",
        "6": "Breech Extraction",
        "7": "Elective Caesarean Section",
        "8": "Emergency Caesarean Section",
    }

    # Onset of labour
    labour_onset = {
        "0": "Spontaneous",
        "1": "Augmented",
        "2": "Induced",
        "3": "Planned Caesarean – No Labour",
        "4": "Unplanned Caesarean – No Labour",
    }

    # Antenatal smoking status
    smoking_status = {
        "0": "Non Smoker",
        "1": "Light Smoker (1-9/day)",
        "2": "Moderate Smoker (10-19/day)",
        "3": "Heavy Smoker (20+/day)",
        "4": "Ex-Smoker",
        "9": "Not Known",
    }

    # Breastfeeding initiation
    breastfeeding = {
        "1": "Breastfeeding Initiated",
        "2": "Not Initiated – Social Reasons",
        "3": "Not Initiated – Medical Reasons (Mother)",
        "4": "Not Initiated – Medical Reasons (Baby)",
        "9": "Not Known",
    }

    start_date = datetime(2023, 1, 1)
    end_date   = datetime(2024, 12, 31)

    records = []
    for _ in range(n):
        token_id         = random_token_id()
        age              = random.randint(15, 45)
        ethnicity_code   = random.choices(list(ETHNICITIES.keys()),
                                          weights=[30,3,4,2,1,1,1,5,4,3,2,3,3,2,2,3,10,1])[0]
        imd_decile       = random.randint(1, 10)
        gp_code          = random.choice(GP_PRACTICE_CODES)
        org_code         = random_org_code()

        # Booking appointment
        booking_date     = random_date(start_date, end_date)
        gestation_booking= random.randint(6, 18)   # weeks gestation at booking
        booked_by_10wks  = gestation_booking <= 10

        # Antenatal contacts count
        antenatal_contacts = random.randint(4, 14)

        # Continuity of carer – assigned pathway
        continuity       = random.random() < 0.42  # ~42% nationally

        # Delivery
        edd              = booking_date + timedelta(weeks=(40 - gestation_booking))
        delivery_offset  = random.randint(-14, 14)
        delivery_date    = edd + timedelta(days=delivery_offset)
        gestation_delivery = gestation_booking + int((delivery_date - booking_date).days / 7)
        gestation_delivery = max(24, min(43, gestation_delivery))

        preterm          = gestation_delivery < 37

        delivery_code    = random.choices(
            list(delivery_methods.keys()),
            weights=[45, 5, 3, 2, 6, 3, 1, 15, 20]
        )[0]
        onset_code       = random.choices(
            list(labour_onset.keys()),
            weights=[40, 10, 20, 15, 15]
        )[0]

        smoke_code       = random.choices(
            list(smoking_status.keys()),
            weights=[65, 5, 3, 2, 10, 15]
        )[0]
        bf_code          = random.choices(
            list(breastfeeding.keys()),
            weights=[55, 20, 5, 5, 15]
        )[0]

        # Baby outcome
        baby_alive       = random.random() > 0.005
        birth_weight_g   = int(np.random.normal(3350, 500))
        birth_weight_g   = max(400, min(6000, birth_weight_g))

        # Postnatal discharge
        los_days         = random.choices([1, 2, 3, 4, 5, 7, 10], weights=[30, 30, 15, 10, 7, 5, 3])[0]
        discharge_date   = delivery_date + timedelta(days=los_days)

        records.append({
            # Mother (MSD001)
            "Token_Person_ID":          token_id,
            "Mother_Age_At_Booking":    age,
            "Ethnicity_Code":           ethnicity_code,
            "Ethnicity_Desc":           ETHNICITIES[ethnicity_code],
            "IMD_Decile":               imd_decile,
            "GP_Practice_Code":         gp_code,
            "Provider_Org_Code":        org_code,
            # Booking (MSD101)
            "AntenatalBooking_Date":    booking_date.date(),
            "Gestation_At_Booking_Wks": gestation_booking,
            "BookedBy10Weeks":          booked_by_10wks,
            # Antenatal (MSD201)
            "Antenatal_Contacts_Count": antenatal_contacts,
            "Continuity_Of_Carer":      continuity,
            "SmokingStatus_Code":       smoke_code,
            "SmokingStatus_Desc":       smoking_status[smoke_code],
            # Delivery (MSD301)
            "Delivery_Date":            delivery_date.date(),
            "Gestation_At_Delivery_Wks":gestation_delivery,
            "Preterm_Birth":            preterm,
            "DeliveryMethod_Code":      delivery_code,
            "DeliveryMethod_Desc":      delivery_methods[delivery_code],
            "LabourOnset_Code":         onset_code,
            "LabourOnset_Desc":         labour_onset[onset_code],
            # Baby (MSD401)
            "Baby_Alive_At_Discharge":  baby_alive,
            "Birth_Weight_Grams":       birth_weight_g,
            "LowBirthWeight":           birth_weight_g < 2500,
            # Postnatal (MSD501)
            "Breastfeeding_Code":       bf_code,
            "Breastfeeding_Desc":       breastfeeding[bf_code],
            "Postnatal_Discharge_Date": discharge_date.date(),
            "LOS_Days":                 los_days,
        })

    df = pd.DataFrame(records)
    df["AntenatalBooking_Date"]    = pd.to_datetime(df["AntenatalBooking_Date"])
    df["Delivery_Date"]            = pd.to_datetime(df["Delivery_Date"])
    df["Postnatal_Discharge_Date"] = pd.to_datetime(df["Postnatal_Discharge_Date"])
    return df


# ── 3. ECDS – Emergency Care Data Set ─────────────────────────────────────────
# Mirrors key fields from the ECDS v4.0 ATOS (Analytical Technical Output Specification)

def generate_ecds(n: int) -> pd.DataFrame:
    """
    Simulates an ECDS analytical extract with patient demographics,
    arrival/departure times, acuity, chief complaint, diagnosis and disposal.
    """

    # Acuity – Manchester Triage Score (ACUITY_SNOMED)
    # Represented here as numeric score 1-5 for readability
    acuity_levels = {
        1: "Immediate",
        2: "Very Urgent",
        3: "Urgent",
        4: "Standard",
        5: "Non-Urgent",
    }

    # Chief complaint – representative SNOMED CT concepts
    chief_complaints = {
        "73425007":  "Chest pain",
        "25064002":  "Headache",
        "267036007": "Breathlessness",
        "57676002":  "Joint pain",
        "422587007": "Nausea",
        "386661006": "Fever",
        "300359004": "Abdominal pain",
        "125605004": "Fracture",
        "312608009": "Laceration",
        "267102003": "Dizziness",
        "230145002": "Difficulty breathing",
        "416940007": "Collapse",
    }

    # Disposal codes (DISCHARGE_DESTINATION_SNOMED / legacy disposal)
    disposal_codes = {
        "01": "Discharged – No Follow-up",
        "02": "Discharged – GP Follow-up",
        "03": "Discharged – Outpatient Follow-up",
        "04": "Referred to Minor Injuries Unit",
        "10": "Admitted to Same Hospital",
        "11": "Admitted – Intensive Care",
        "12": "Admitted – Mental Health",
        "40": "Left Before Treatment",
        "50": "Died in Department",
        "98": "Other",
    }

    # Attendance source codes (SOURCE_OF_REFERRAL)
    attendance_sources = {
        "01": "Self Referral / Walk-in",
        "02": "GP",
        "03": "999 Ambulance",
        "04": "NHS 111",
        "05": "Police",
        "06": "Other Emergency Services",
        "08": "Other Healthcare Provider",
        "09": "Outpatient Referral",
    }

    start_date = datetime(2023, 1, 1)
    end_date   = datetime(2024, 12, 31)

    records = []
    for _ in range(n):
        token_id         = random_token_id()
        age              = int(np.random.choice(
            range(0, 101),
            p=_age_attendance_distribution()
        ))
        gender_code      = random.choices([1, 2, 9], weights=[49, 49, 2])[0]
        ethnicity_code   = random.choices(list(ETHNICITIES.keys()),
                                          weights=[30,3,4,2,1,1,1,5,4,3,2,3,3,2,2,3,10,1])[0]
        imd_decile       = random.randint(1, 10)
        org_code         = random_org_code()

        # Arrival (hour-weighted toward afternoon/evening peaks)
        arrival_date     = random_date(start_date, end_date)
        arrival_hour     = random.choices(range(24), weights=_hourly_attendance_weights())[0]
        arrival_minutes  = random.randint(0, 59)
        arrival_dt       = arrival_date.replace(hour=arrival_hour, minute=arrival_minutes)

        # Acuity
        acuity           = random.choices([1, 2, 3, 4, 5], weights=[3, 10, 25, 40, 22])[0]

        # Time in department (minutes) – varies by acuity
        base_minutes = {1: 240, 2: 180, 3: 150, 4: 120, 5: 90}
        time_in_dept = int(np.random.normal(base_minutes[acuity], 60))
        time_in_dept = max(5, min(720, time_in_dept))

        departure_dt     = arrival_dt + timedelta(minutes=time_in_dept)
        breach_4hr       = time_in_dept > 240   # over 4 hours

        # Left without being seen
        lwbs             = random.random() < 0.03  # ~3%

        # Chief complaint and diagnosis (simplified – real data uses full SNOMED CT)
        complaint_snomed = random.choice(list(chief_complaints.keys()))
        diagnosis_snomed = random.choice(list(chief_complaints.keys()))  # simplified

        # Disposal
        if lwbs:
            disposal = "40"
        elif acuity <= 2:
            disposal = random.choices(["10", "11", "50"], weights=[85, 10, 5])[0]
        else:
            disposal = random.choices(["01", "02", "03", "10", "40"], weights=[40, 25, 15, 15, 5])[0]

        source_code      = random.choices(
            list(attendance_sources.keys()),
            weights=[35, 15, 20, 15, 2, 1, 7, 5]
        )[0]

        records.append({
            # Patient
            "Token_Person_ID":         token_id,
            "Age_At_Arrival":          age,
            "Age_Group":               age_group(age),
            "Gender_Code":             gender_code,
            "Gender_Desc":             GENDERS[gender_code],
            "Ethnicity_Code":          ethnicity_code,
            "Ethnicity_Desc":          ETHNICITIES[ethnicity_code],
            "IMD_Decile":              imd_decile,
            # Provider
            "Provider_Org_Code":       org_code,
            # Attendance
            "Arrival_DateTime":        arrival_dt,
            "Arrival_Date":            arrival_dt.date(),
            "Arrival_Hour":            arrival_hour,
            "Departure_DateTime":      departure_dt,
            "TimeInDept_Mins":         time_in_dept,
            "Breach_4Hour":            breach_4hr,
            # Clinical
            "Acuity_Score":            acuity,
            "Acuity_Desc":             acuity_levels[acuity],
            "ChiefComplaint_SNOMED":   complaint_snomed,
            "ChiefComplaint_Desc":     chief_complaints[complaint_snomed],
            "Diagnosis_SNOMED":        diagnosis_snomed,
            "Diagnosis_Desc":          chief_complaints[diagnosis_snomed],
            # Outcome
            "AttendanceSource_Code":   source_code,
            "AttendanceSource_Desc":   attendance_sources[source_code],
            "Disposal_Code":           disposal,
            "Disposal_Desc":           disposal_codes[disposal],
            "LeftWithoutBeingSeen":    lwbs,
        })

    df = pd.DataFrame(records)
    df["Arrival_DateTime"]   = pd.to_datetime(df["Arrival_DateTime"])
    df["Departure_DateTime"] = pd.to_datetime(df["Departure_DateTime"])
    df["Arrival_Date"]       = pd.to_datetime(df["Arrival_Date"])
    return df


def _age_attendance_distribution() -> list:
    """
    Returns a probability distribution across ages 0-100 for ED attendance.
    Peaks in elderly (75+) and young children (0-4).
    """
    probs = np.ones(101)
    probs[0:5]  *= 3.0   # young children
    probs[75:]  *= 3.5   # elderly
    probs[18:35]*= 1.2   # young adults
    probs /= probs.sum()
    return probs.tolist()


def _hourly_attendance_weights() -> list:
    """
    Returns hourly weights for ED arrivals.
    Peak around 10:00-14:00 and 17:00-20:00; trough 03:00-06:00.
    """
    base = [2, 1, 1, 1, 2, 3, 5, 7, 9, 10, 11, 11,
            10, 10, 9,  8, 9, 10, 10, 9,  8,  6,  4, 3]
    return base


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("Generating synthetic CSDS data...")
    csds_df = generate_csds(N_CSDS)
    csds_path = os.path.join(OUTPUT_DIR, "synthetic_csds.csv")
    csds_df.to_csv(csds_path, index=False)
    print(f"  Saved {len(csds_df):,} records → {csds_path}")

    print("Generating synthetic MSDS data...")
    msds_df = generate_msds(N_MSDS)
    msds_path = os.path.join(OUTPUT_DIR, "synthetic_msds.csv")
    msds_df.to_csv(msds_path, index=False)
    print(f"  Saved {len(msds_df):,} records → {msds_path}")

    print("Generating synthetic ECDS data...")
    ecds_df = generate_ecds(N_ECDS)
    ecds_path = os.path.join(OUTPUT_DIR, "synthetic_ecds.csv")
    ecds_df.to_csv(ecds_path, index=False)
    print(f"  Saved {len(ecds_df):,} records → {ecds_path}")

    print("\nDone. All synthetic data files written to /data/")
    print("\nColumn summary:")
    for name, df in [("CSDS", csds_df), ("MSDS", msds_df), ("ECDS", ecds_df)]:
        print(f"  {name}: {df.shape[0]:,} rows × {df.shape[1]} columns")
