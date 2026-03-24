"""
04_ecds_analysis.py
-------------------
Analysis of synthetic Emergency Care Data Set (ECDS v4.0) data.

Key analytical questions addressed:
  1. 4-hour standard performance (% discharged/admitted within 4 hours)
  2. Attendance volume and hourly/daily demand patterns
  3. Acuity (Manchester Triage Score) distribution
  4. Left Without Being Seen (LWBS) rate
  5. Attendance source (GP, 999, self-referral, NHS 111)
  6. Disposal (outcome) analysis
  7. Deprivation (IMD) analysis
  8. Chief complaint distribution

References:
  ECDS v4.0 – NHS England (CDS Type 011, mandated July 2024)
  https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-sets/emergency-care-data-set-ecds/data-product
  ECDS Analytical Technical Output Specification (ATOS)
"""

import pandas as pd
import numpy as np
import os

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "synthetic_ecds.csv")


# ── Load data ─────────────────────────────────────────────────────────────────

def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(
        path,
        parse_dates=["Arrival_DateTime", "Departure_DateTime", "Arrival_Date"]
    )
    print(f"Loaded ECDS: {df.shape[0]:,} attendance records, {df.shape[1]} fields")
    print(f"Date range: {df['Arrival_Date'].min().date()} to {df['Arrival_Date'].max().date()}")
    return df


# ── 1. 4-hour standard ────────────────────────────────────────────────────────

def four_hour_standard(df: pd.DataFrame) -> dict:
    """
    NHS 4-hour standard: % of patients spending ≤ 4 hours in ED.
    Field: Breach_4Hour, TimeInDept_Mins
    Note: As of 2023/24, NHS England moved toward the 'System P' metrics
    but the 4-hour standard remains widely monitored.
    """
    total              = len(df)
    within_4hr         = (~df["Breach_4Hour"]).sum()
    pct_within_4hr     = within_4hr / total * 100
    median_time        = df["TimeInDept_Mins"].median()
    p90_time           = np.percentile(df["TimeInDept_Mins"], 90)

    # By month
    df["YearMonth"] = df["Arrival_Date"].dt.to_period("M")
    monthly_perf = (
        df.groupby("YearMonth")
          .apply(lambda x: (~x["Breach_4Hour"]).mean() * 100)
          .reset_index(name="Pct_Within_4Hr")
    )
    monthly_perf["YearMonth"] = monthly_perf["YearMonth"].astype(str)

    return {
        "pct_within_4hr":  round(pct_within_4hr, 1),
        "median_time_mins": round(median_time, 0),
        "p90_time_mins":    round(p90_time, 0),
        "monthly_perf":    monthly_perf,
    }


# ── 2. Demand patterns ────────────────────────────────────────────────────────

def demand_patterns(df: pd.DataFrame) -> dict:
    """
    Hourly and day-of-week attendance demand.
    Field: Arrival_DateTime, Arrival_Hour
    Used for capacity planning and staffing.
    """
    hourly_demand = (
        df.groupby("Arrival_Hour")
          .size()
          .reset_index(name="Attendance_Count")
    )

    df["DayOfWeek"] = pd.to_datetime(df["Arrival_Date"]).dt.day_name()
    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    daily_demand = (
        df.groupby("DayOfWeek")
          .size()
          .reindex(day_order)
          .reset_index(name="Attendance_Count")
    )

    peak_hour = hourly_demand.loc[hourly_demand["Attendance_Count"].idxmax(), "Arrival_Hour"]
    peak_day  = daily_demand.loc[daily_demand["Attendance_Count"].idxmax(), "DayOfWeek"]

    return {
        "hourly_demand": hourly_demand,
        "daily_demand":  daily_demand,
        "peak_hour":     int(peak_hour),
        "peak_day":      peak_day,
    }


# ── 3. Acuity distribution ────────────────────────────────────────────────────

def acuity_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Manchester Triage Score (MTS) distribution.
    1 = Immediate, 2 = Very Urgent, 3 = Urgent, 4 = Standard, 5 = Non-Urgent
    Field: Acuity_Score, Acuity_Desc
    Useful for understanding clinical complexity and appropriate service use.
    """
    acuity_counts = (
        df.groupby(["Acuity_Score", "Acuity_Desc"])
          .size()
          .reset_index(name="Count")
          .sort_values("Acuity_Score")
    )
    acuity_counts["Pct"] = (acuity_counts["Count"] / acuity_counts["Count"].sum() * 100).round(1)

    # Mean time in department by acuity
    time_by_acuity = (
        df.groupby("Acuity_Score")["TimeInDept_Mins"]
          .agg(["mean", "median"])
          .reset_index()
    )
    time_by_acuity.columns = ["Acuity_Score", "Mean_Mins", "Median_Mins"]
    time_by_acuity = time_by_acuity.round(0)

    return acuity_counts, time_by_acuity


# ── 4. Left Without Being Seen (LWBS) ─────────────────────────────────────────

def lwbs_analysis(df: pd.DataFrame) -> dict:
    """
    Left Without Being Seen (LWBS) rate.
    Field: LeftWithoutBeingSeen
    Disposal_Code = '40' (Left Before Treatment)
    High LWBS rates may indicate capacity issues or long waits.
    """
    lwbs_rate = df["LeftWithoutBeingSeen"].mean() * 100

    # LWBS by acuity – higher acuity LWBS is most clinically concerning
    lwbs_by_acuity = (
        df.groupby(["Acuity_Score", "Acuity_Desc"])["LeftWithoutBeingSeen"]
          .agg(["sum", "count", "mean"])
          .reset_index()
    )
    lwbs_by_acuity.columns = ["Acuity_Score", "Acuity_Desc", "LWBS_Count", "Total", "LWBS_Rate"]
    lwbs_by_acuity["LWBS_Rate_Pct"] = (lwbs_by_acuity["LWBS_Rate"] * 100).round(1)

    return {
        "overall_lwbs_pct": round(lwbs_rate, 1),
        "by_acuity":        lwbs_by_acuity,
    }


# ── 5. Attendance source ──────────────────────────────────────────────────────

def attendance_source_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    How patients arrived / were referred.
    Field: AttendanceSource_Code, AttendanceSource_Desc
    Useful for understanding pathway and demand drivers.
    """
    source_counts = (
        df.groupby(["AttendanceSource_Code", "AttendanceSource_Desc"])
          .size()
          .reset_index(name="Count")
          .sort_values("Count", ascending=False)
    )
    source_counts["Pct"] = (source_counts["Count"] / source_counts["Count"].sum() * 100).round(1)
    return source_counts


# ── 6. Disposal analysis ──────────────────────────────────────────────────────

def disposal_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Patient disposal (outcome) distribution.
    Field: Disposal_Code, Disposal_Desc
    Key groupings: discharged, admitted, left without being seen, died.
    """
    disposal_counts = (
        df.groupby(["Disposal_Code", "Disposal_Desc"])
          .size()
          .reset_index(name="Count")
          .sort_values("Count", ascending=False)
    )
    disposal_counts["Pct"] = (disposal_counts["Count"] / disposal_counts["Count"].sum() * 100).round(1)

    # Admission rate (key operational metric)
    admitted_codes  = ["10", "11", "12"]
    admission_rate  = df["Disposal_Code"].isin(admitted_codes).mean() * 100

    return disposal_counts, round(admission_rate, 1)


# ── 7. Deprivation analysis ───────────────────────────────────────────────────

def imd_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Attendance rates and time in department by IMD decile.
    Field: IMD_Decile (derived from postcode, ECDS patient demographics)
    IMD 1 = most deprived; IMD 10 = least deprived.
    """
    imd_summary = (
        df.groupby("IMD_Decile")
          .agg(
              Attendance_Count = ("Token_Person_ID", "count"),
              Mean_Time_Mins   = ("TimeInDept_Mins", "mean"),
              LWBS_Rate        = ("LeftWithoutBeingSeen", "mean"),
              Breach_Rate      = ("Breach_4Hour", "mean"),
          )
          .reset_index()
    )
    imd_summary["Mean_Time_Mins"] = imd_summary["Mean_Time_Mins"].round(0)
    imd_summary["LWBS_Pct"]       = (imd_summary["LWBS_Rate"] * 100).round(1)
    imd_summary["Breach_Pct"]     = (imd_summary["Breach_Rate"] * 100).round(1)
    return imd_summary


# ── 8. Chief complaint distribution ──────────────────────────────────────────

def chief_complaint_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Most common chief complaints (SNOMED CT coded in real ECDS).
    Field: ChiefComplaint_SNOMED, ChiefComplaint_Desc
    ECDS v4.0 uses SNOMED CT for all clinical coding.
    """
    complaint_counts = (
        df.groupby(["ChiefComplaint_SNOMED", "ChiefComplaint_Desc"])
          .size()
          .reset_index(name="Count")
          .sort_values("Count", ascending=False)
    )
    complaint_counts["Pct"] = (complaint_counts["Count"] / complaint_counts["Count"].sum() * 100).round(1)
    return complaint_counts


# ── Summary report ────────────────────────────────────────────────────────────

def print_summary(df: pd.DataFrame) -> None:
    print("\n" + "="*60)
    print("ECDS ANALYSIS SUMMARY")
    print("="*60)

    perf         = four_hour_standard(df)
    demand       = demand_patterns(df)
    acuity, time = acuity_analysis(df)
    lwbs         = lwbs_analysis(df)
    sources      = attendance_source_analysis(df)
    disposal, adm_rate = disposal_analysis(df)
    imd          = imd_analysis(df)
    complaints   = chief_complaint_analysis(df)

    print(f"\n[Attendance Volume]")
    print(f"  Total attendances:           {len(df):,}")
    print(f"  Peak hour:                   {perf['monthly_perf']['YearMonth'].iloc[0]} peak")

    print(f"\n[4-Hour Standard]")
    print(f"  % within 4 hours:            {perf['pct_within_4hr']}%")
    print(f"  Median time in dept:         {int(perf['median_time_mins'])} mins")
    print(f"  90th percentile time:        {int(perf['p90_time_mins'])} mins")

    print(f"\n[Demand Patterns]")
    print(f"  Peak arrival hour:           {demand['peak_hour']:02d}:00")
    print(f"  Peak day of week:            {demand['peak_day']}")

    print(f"\n[Acuity Distribution (Manchester Triage)]")
    for _, row in acuity.iterrows():
        bar = "█" * int(row["Pct"] / 2)
        print(f"  {row['Acuity_Score']} {row['Acuity_Desc']:<15} {row['Count']:>6}  ({row['Pct']:>5}%)  {bar}")

    print(f"\n[Left Without Being Seen]")
    print(f"  Overall LWBS rate:           {lwbs['overall_lwbs_pct']}%")

    print(f"\n[Attendance Source]")
    for _, row in sources.iterrows():
        print(f"  {row['AttendanceSource_Desc']:<40} {row['Count']:>6}  ({row['Pct']}%)")

    print(f"\n[Disposal / Outcomes]")
    print(f"  Admission rate:              {adm_rate}%")
    for _, row in disposal.head(6).iterrows():
        print(f"  {row['Disposal_Desc']:<40} {row['Count']:>6}  ({row['Pct']}%)")

    print(f"\n[Chief Complaints (top 8)]")
    for _, row in complaints.head(8).iterrows():
        print(f"  {row['ChiefComplaint_Desc']:<30} "
              f"SNOMED: {row['ChiefComplaint_SNOMED']}  ({row['Pct']}%)")

    print(f"\n[IMD – deprivation analysis]")
    print(f"  {'Decile':<10} {'Attendances':>12} {'Mean Mins':>12} {'LWBS%':>8} {'Breach%':>10}")
    for _, row in imd.iterrows():
        print(f"  {int(row['IMD_Decile']):<10} {int(row['Attendance_Count']):>12} "
              f"{int(row['Mean_Time_Mins']):>10}m  {row['LWBS_Pct']:>6.1f}%  {row['Breach_Pct']:>8.1f}%")

    print("\n" + "="*60)


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    df = load_data(DATA_PATH)
    print_summary(df)
