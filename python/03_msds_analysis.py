"""
03_msds_analysis.py
-------------------
Analysis of synthetic Maternity Services Data Set (MSDS v2.0) data.

Key analytical questions addressed:
  1. Antenatal booking timeliness (% booked by 10 weeks)
  2. Mode of delivery breakdown (vaginal, instrumental, caesarean)
  3. Preterm birth rate
  4. Smoking status at booking
  5. Breastfeeding initiation rates
  6. Continuity of carer pathway
  7. Deprivation inequalities (IMD decile analysis)
  8. Maternity length of stay

References:
  MSDS v2.0 – NHS England
  https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-sets/maternity-services-data-set
  Better Births (National Maternity Review, 2016)
  Saving Babies Lives Care Bundle v3 (SBLCBv3)
"""

import pandas as pd
import numpy as np
import os

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "synthetic_msds.csv")


# ── Load data ─────────────────────────────────────────────────────────────────

def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(
        path,
        parse_dates=["AntenatalBooking_Date", "Delivery_Date", "Postnatal_Discharge_Date"]
    )
    print(f"Loaded MSDS: {df.shape[0]:,} maternity pathway records, {df.shape[1]} fields")
    return df


# ── 1. Booking timeliness ─────────────────────────────────────────────────────

def booking_timeliness(df: pd.DataFrame) -> dict:
    """
    % of women with first antenatal booking appointment by 10 weeks gestation.
    NHS target: 90% booked by 10 weeks.
    Field: BookedBy10Weeks (derived from Gestation_At_Booking_Wks, MSD101)
    """
    pct_by_10 = df["BookedBy10Weeks"].mean() * 100
    mean_gestation = df["Gestation_At_Booking_Wks"].mean()

    gestation_distribution = (
        df.groupby("Gestation_At_Booking_Wks")
          .size()
          .reset_index(name="Count")
    )

    return {
        "pct_booked_by_10_weeks": round(pct_by_10, 1),
        "mean_gestation_at_booking": round(mean_gestation, 1),
        "gestation_distribution": gestation_distribution,
    }


# ── 2. Mode of delivery ───────────────────────────────────────────────────────

def delivery_mode_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Breakdown of delivery methods.
    Field: DeliveryMethod_Code / DeliveryMethod_Desc (MSD301)
    Key groupings: spontaneous vaginal, instrumental, elective CS, emergency CS
    """
    # Group into higher-level categories for reporting
    def delivery_category(code):
        categories = {
            "0": "Spontaneous Vaginal",
            "1": "Spontaneous Vaginal",
            "2": "Instrumental",
            "3": "Instrumental",
            "4": "Instrumental",
            "5": "Vaginal Breech",
            "6": "Vaginal Breech",
            "7": "Elective Caesarean",
            "8": "Emergency Caesarean",
        }
        return categories.get(str(code), "Unknown")

    df["Delivery_Category"] = df["DeliveryMethod_Code"].astype(str).map(
        lambda c: delivery_category(c)
    )

    mode_counts = (
        df.groupby(["Delivery_Category", "DeliveryMethod_Desc"])
          .size()
          .reset_index(name="Count")
          .sort_values("Count", ascending=False)
    )
    mode_counts["Pct"] = (mode_counts["Count"] / mode_counts["Count"].sum() * 100).round(1)

    caesarean_rate = (
        df["DeliveryMethod_Code"].astype(str).isin(["7", "8"])
    ).mean() * 100

    return mode_counts, round(caesarean_rate, 1)


# ── 3. Preterm birth rate ─────────────────────────────────────────────────────

def preterm_analysis(df: pd.DataFrame) -> dict:
    """
    Preterm birth rate (< 37 weeks gestation).
    Field: Preterm_Birth, Gestation_At_Delivery_Wks (MSD301)
    Key indicator for Saving Babies Lives Care Bundle (SBLCBv3).
    """
    preterm_rate  = df["Preterm_Birth"].mean() * 100
    gestation_summary = df["Gestation_At_Delivery_Wks"].describe()

    return {
        "preterm_rate_pct":  round(preterm_rate, 1),
        "gestation_summary": gestation_summary,
    }


# ── 4. Smoking at booking ─────────────────────────────────────────────────────

def smoking_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Smoking status recorded at booking appointment.
    Field: SmokingStatus_Code / Desc (MSD201)
    Key indicator for SBLCBv3 Element 2 (carbon monoxide testing).
    """
    smoking_summary = (
        df.groupby(["SmokingStatus_Code", "SmokingStatus_Desc"])
          .size()
          .reset_index(name="Count")
          .sort_values("Count", ascending=False)
    )
    smoking_summary["Pct"] = (smoking_summary["Count"] / smoking_summary["Count"].sum() * 100).round(1)
    return smoking_summary


# ── 5. Breastfeeding initiation ───────────────────────────────────────────────

def breastfeeding_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Breastfeeding initiation rates.
    Field: Breastfeeding_Code / Desc (MSD501)
    NHS Long Term Plan target: increase breastfeeding initiation rates.
    """
    bf_summary = (
        df.groupby(["Breastfeeding_Code", "Breastfeeding_Desc"])
          .size()
          .reset_index(name="Count")
          .sort_values("Count", ascending=False)
    )
    bf_summary["Pct"] = (bf_summary["Count"] / bf_summary["Count"].sum() * 100).round(1)
    bf_initiated_pct = (
        df["Breastfeeding_Code"] == "1"
    ).mean() * 100

    return bf_summary, round(bf_initiated_pct, 1)


# ── 6. Continuity of carer ────────────────────────────────────────────────────

def continuity_of_carer_analysis(df: pd.DataFrame) -> dict:
    """
    % of women placed on continuity of carer pathway.
    Field: Continuity_Of_Carer (MSD201)
    NHS ambition: >75% of women on continuity pathway by 2024.
    """
    pct_continuity = df["Continuity_Of_Carer"].mean() * 100

    # Breakdown by deprivation – equity metric
    by_imd = (
        df.groupby("IMD_Decile")["Continuity_Of_Carer"]
          .mean()
          .reset_index(name="Pct_Continuity")
    )
    by_imd["Pct_Continuity"] = (by_imd["Pct_Continuity"] * 100).round(1)

    # Breakdown by ethnicity
    by_ethnicity = (
        df.groupby("Ethnicity_Desc")["Continuity_Of_Carer"]
          .mean()
          .reset_index(name="Pct_Continuity")
          .sort_values("Pct_Continuity")
    )
    by_ethnicity["Pct_Continuity"] = (by_ethnicity["Pct_Continuity"] * 100).round(1)

    return {
        "overall_pct":   round(pct_continuity, 1),
        "by_imd":        by_imd,
        "by_ethnicity":  by_ethnicity,
    }


# ── 7. Low birth weight ───────────────────────────────────────────────────────

def birth_weight_analysis(df: pd.DataFrame) -> dict:
    """
    Low birth weight rate (< 2,500g).
    Field: Birth_Weight_Grams, LowBirthWeight (MSD401)
    """
    lbw_rate = df["LowBirthWeight"].mean() * 100
    mean_bw  = df["Birth_Weight_Grams"].mean()
    return {
        "lbw_rate_pct":      round(lbw_rate, 1),
        "mean_birth_weight": round(mean_bw, 0),
    }


# ── 8. Length of stay ─────────────────────────────────────────────────────────

def los_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Postnatal length of stay (days) by delivery method category.
    Field: LOS_Days (MSD501)
    """
    df["Delivery_Category"] = df["DeliveryMethod_Code"].astype(str).map({
        "0": "Spontaneous Vaginal",
        "1": "Spontaneous Vaginal",
        "2": "Instrumental",
        "3": "Instrumental",
        "4": "Instrumental",
        "5": "Vaginal Breech",
        "6": "Vaginal Breech",
        "7": "Elective Caesarean",
        "8": "Emergency Caesarean",
    })

    los_by_delivery = (
        df.groupby("Delivery_Category")["LOS_Days"]
          .agg(["mean", "median"])
          .reset_index()
    )
    los_by_delivery.columns = ["Delivery_Category", "Mean_LOS", "Median_LOS"]
    los_by_delivery["Mean_LOS"]   = los_by_delivery["Mean_LOS"].round(1)
    los_by_delivery["Median_LOS"] = los_by_delivery["Median_LOS"].round(1)
    return los_by_delivery


# ── Summary report ────────────────────────────────────────────────────────────

def print_summary(df: pd.DataFrame) -> None:
    print("\n" + "="*60)
    print("MSDS ANALYSIS SUMMARY")
    print("="*60)

    booking     = booking_timeliness(df)
    mode, cs_rate = delivery_mode_analysis(df)
    preterm     = preterm_analysis(df)
    smoking     = smoking_analysis(df)
    bf, bf_pct  = breastfeeding_analysis(df)
    continuity  = continuity_of_carer_analysis(df)
    bw          = birth_weight_analysis(df)
    los         = los_analysis(df)

    print(f"\n[Booking Timeliness]")
    print(f"  Total maternities:           {len(df):,}")
    print(f"  % booked by 10 weeks:        {booking['pct_booked_by_10_weeks']}%")
    print(f"  Mean gestation at booking:   {booking['mean_gestation_at_booking']} weeks")

    print(f"\n[Mode of Delivery]")
    print(f"  Caesarean section rate:      {cs_rate}%")
    for _, row in mode.iterrows():
        print(f"  {row['DeliveryMethod_Desc']:<45} {row['Count']:>5}  ({row['Pct']}%)")

    print(f"\n[Birth Outcomes]")
    print(f"  Preterm birth rate:          {preterm['preterm_rate_pct']}%")
    print(f"  Low birth weight rate:       {bw['lbw_rate_pct']}%")
    print(f"  Mean birth weight:           {int(bw['mean_birth_weight'])}g")

    print(f"\n[Smoking Status at Booking]")
    for _, row in smoking.iterrows():
        print(f"  {row['SmokingStatus_Desc']:<40} {row['Count']:>5}  ({row['Pct']}%)")

    print(f"\n[Breastfeeding Initiation]")
    print(f"  Overall initiation rate:     {bf_pct}%")
    for _, row in bf.iterrows():
        print(f"  {row['Breastfeeding_Desc']:<45} {row['Count']:>5}  ({row['Pct']}%)")

    print(f"\n[Continuity of Carer]")
    print(f"  Overall % on pathway:        {continuity['overall_pct']}%")
    print(f"\n  By deprivation decile (IMD 1=most deprived):")
    for _, row in continuity["by_imd"].iterrows():
        print(f"  Decile {int(row['IMD_Decile'])}: {row['Pct_Continuity']}%")

    print(f"\n[Postnatal Length of Stay]")
    print(f"  {'Delivery Category':<30} {'Mean LOS':>10} {'Median LOS':>12}")
    for _, row in los.iterrows():
        print(f"  {row['Delivery_Category']:<30} {row['Mean_LOS']:>8.1f}d  {row['Median_LOS']:>8.1f}d")

    print("\n" + "="*60)


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    df = load_data(DATA_PATH)
    print_summary(df)
