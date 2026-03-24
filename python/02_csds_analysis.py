"""
02_csds_analysis.py
-------------------
Analysis of synthetic Community Services Data Set (CSDS v1.6) data.

Key analytical questions addressed:
  1. Referral demand by service type and month
  2. Wait time performance (RTT) – % seen within 18 weeks
  3. Caseload by service type
  4. DNA (Did Not Attend) rates by service and consultation mechanism
  5. Referral source distribution
  6. Urgent Community Response (UCR) – service type 13 analysis
  7. Deprivation (IMD) analysis of demand

References:
  CSDS v1.6 TOS – DAPB1069 Amd 82/2021
  https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-sets/community-services-data-set
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import os

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "synthetic_csds.csv")

# ── Load data ─────────────────────────────────────────────────────────────────

def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["Referral_Date", "Contact_Date", "RTT_StartDate"])
    print(f"Loaded CSDS: {df.shape[0]:,} referral records, {df.shape[1]} fields")
    print(f"Date range: {df['Referral_Date'].min().date()} to {df['Referral_Date'].max().date()}")
    return df


# ── 1. Referral demand by month ───────────────────────────────────────────────

def referral_demand_by_month(df: pd.DataFrame) -> pd.DataFrame:
    """Monthly referral counts — core demand metric for operational planning."""
    df["YearMonth"] = df["Referral_Date"].dt.to_period("M")
    monthly = (
        df.groupby("YearMonth")
          .size()
          .reset_index(name="Referral_Count")
    )
    monthly["YearMonth_dt"] = monthly["YearMonth"].dt.to_timestamp()
    return monthly


# ── 2. RTT wait time performance ──────────────────────────────────────────────

def rtt_performance(df: pd.DataFrame) -> dict:
    """
    RTT (Referral to Treatment) performance summary.
    NHS standard: % of patients seen within 18 weeks (126 days).
    Field: WaitingDays_RTT, WaitOver18Weeks
    """
    total       = len(df)
    within_18wk = (~df["WaitOver18Weeks"]).sum()
    pct_within  = within_18wk / total * 100

    wait_by_service = (
        df.groupby("ServiceType_Desc")["WaitingDays_RTT"]
          .agg(["mean", "median", lambda x: np.percentile(x, 90)])
          .reset_index()
    )
    wait_by_service.columns = ["ServiceType", "Mean_Wait", "Median_Wait", "P90_Wait"]

    within_18wk_by_service = (
        df.groupby("ServiceType_Desc")
          .apply(lambda x: (~x["WaitOver18Weeks"]).mean() * 100)
          .reset_index(name="Pct_Within_18Wks")
    )

    return {
        "pct_within_18wk":         round(pct_within, 1),
        "wait_by_service":         wait_by_service,
        "within_18wk_by_service":  within_18wk_by_service,
    }


# ── 3. Referral source analysis ───────────────────────────────────────────────

def referral_source_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Distribution of referral sources.
    Field: SourceOfReferral_Desc (CYP101)
    Useful for understanding demand pathways — e.g., GP vs self-referral vs 111.
    """
    source_counts = (
        df.groupby("SourceOfReferral_Desc")
          .size()
          .reset_index(name="Count")
          .sort_values("Count", ascending=False)
    )
    source_counts["Pct"] = (source_counts["Count"] / source_counts["Count"].sum() * 100).round(1)
    return source_counts


# ── 4. DNA rate analysis ──────────────────────────────────────────────────────

def dna_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Did Not Attend (DNA) rates by service type and consultation mechanism.
    High DNA rates impact capacity planning and caseload management.
    Field: DNA_Flag, ConsultationMechanism (CYP201)
    """
    dna_by_service = (
        df.groupby("ServiceType_Desc")["DNA_Flag"]
          .mean()
          .reset_index(name="DNA_Rate")
          .sort_values("DNA_Rate", ascending=False)
    )
    dna_by_service["DNA_Rate_Pct"] = (dna_by_service["DNA_Rate"] * 100).round(1)

    dna_by_mechanism = (
        df.groupby("ConsultationMechanism")["DNA_Flag"]
          .agg(["sum", "count", "mean"])
          .reset_index()
    )
    dna_by_mechanism.columns = ["Mechanism", "DNA_Count", "Total", "DNA_Rate"]
    dna_by_mechanism["DNA_Rate_Pct"] = (dna_by_mechanism["DNA_Rate"] * 100).round(1)

    return dna_by_service, dna_by_mechanism


# ── 5. Urgent Community Response analysis ─────────────────────────────────────

def ucr_analysis(df: pd.DataFrame) -> dict:
    """
    Urgent Community Response (UCR) – service type code '13'.
    NHS standard: response within 2 hours.
    This analysis examines wait time distribution for UCR referrals.
    Field: ServiceType_Code = '13', WaitingDays_RTT
    """
    ucr = df[df["ServiceType_Code"] == "13"].copy()
    if ucr.empty:
        return {"message": "No UCR records found"}

    # For UCR, RTT is measured in hours not days in real CSDS
    # Here we simulate: WaitingDays_RTT < 1 day treated as within 2-hour standard
    ucr["WaitHours_Approx"] = ucr["WaitingDays_RTT"] * 24
    within_2hr = (ucr["WaitHours_Approx"] <= 2).mean() * 100

    return {
        "ucr_referrals":     len(ucr),
        "pct_within_2hr":    round(within_2hr, 1),
        "median_wait_hours": ucr["WaitHours_Approx"].median().round(1),
    }


# ── 6. Deprivation (IMD) analysis ─────────────────────────────────────────────

def imd_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Demand and wait times by deprivation decile.
    IMD Decile 1 = most deprived; Decile 10 = least deprived.
    Field: IMD_Decile (derived from patient postcode, CYP001)
    Useful for equity analysis and population health intelligence.
    """
    imd_summary = (
        df.groupby("IMD_Decile")
          .agg(
              Referral_Count   = ("Token_Person_ID", "count"),
              Mean_Wait_Days   = ("WaitingDays_RTT", "mean"),
              DNA_Rate         = ("DNA_Flag", "mean"),
          )
          .reset_index()
    )
    imd_summary["Mean_Wait_Days"] = imd_summary["Mean_Wait_Days"].round(1)
    imd_summary["DNA_Rate_Pct"]   = (imd_summary["DNA_Rate"] * 100).round(1)
    return imd_summary


# ── Summary report ────────────────────────────────────────────────────────────

def print_summary(df: pd.DataFrame) -> None:
    print("\n" + "="*60)
    print("CSDS ANALYSIS SUMMARY")
    print("="*60)

    rtt   = rtt_performance(df)
    dna_s, dna_m = dna_analysis(df)
    ucr   = ucr_analysis(df)
    imd   = imd_analysis(df)
    src   = referral_source_analysis(df)

    print(f"\n[Referral Volume]")
    print(f"  Total referrals:          {len(df):,}")
    print(f"  Unique service types:     {df['ServiceType_Desc'].nunique()}")

    print(f"\n[RTT Performance]")
    print(f"  % seen within 18 weeks:   {rtt['pct_within_18wk']}%")
    print(f"\n  Wait time by service (median days):")
    for _, row in rtt["wait_by_service"].sort_values("Median_Wait").iterrows():
        print(f"    {row['ServiceType']:<40} {row['Median_Wait']:.0f} days")

    print(f"\n[Referral Sources (top 5)]")
    for _, row in src.head(5).iterrows():
        print(f"  {row['SourceOfReferral_Desc']:<40} {row['Count']:>5} ({row['Pct']}%)")

    print(f"\n[DNA Rates by service (top 5 highest)]")
    for _, row in dna_s.head(5).iterrows():
        print(f"  {row['ServiceType_Desc']:<40} {row['DNA_Rate_Pct']}%")

    print(f"\n[Urgent Community Response]")
    if "ucr_referrals" in ucr:
        print(f"  UCR referrals:            {ucr['ucr_referrals']:,}")
        print(f"  % within 2 hours:         {ucr['pct_within_2hr']}%")
        print(f"  Median wait (approx hrs): {ucr['median_wait_hours']}")

    print(f"\n[IMD – referral count & DNA rate by deprivation decile]")
    print(f"  {'Decile':<10} {'Referrals':>10} {'Mean Wait':>12} {'DNA Rate':>10}")
    for _, row in imd.iterrows():
        print(f"  {int(row['IMD_Decile']):<10} {int(row['Referral_Count']):>10} "
              f"{row['Mean_Wait_Days']:>10.1f}d  {row['DNA_Rate_Pct']:>8.1f}%")

    print("\n" + "="*60)


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    df = load_data(DATA_PATH)
    print_summary(df)

    # Example: export a referral demand summary table
    monthly = referral_demand_by_month(df)
    print("\nMonthly referral demand (first 6 months):")
    print(monthly.head(6).to_string(index=False))
