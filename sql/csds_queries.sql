-- csds_queries.sql
-- SQL analysis queries for Community Services Data Set (CSDS v1.6)
-- Designed for use with the synthetic_csds.csv dataset loaded into SQLite or similar
--
-- Key tables modelled (flattened extract):
--   CYP001 Patient demographics | CYP101 Referral | CYP102 Service/Team
--   CYP104 RTT period           | CYP201 Care contacts
--
-- Reference: CSDS v1.6 DAPB1069, NHS England
-- https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-sets/community-services-data-set


-- ─────────────────────────────────────────────────────────────────────────────
-- 1. MONTHLY REFERRAL DEMAND
--    Core operational metric: how many referrals arrived each month?
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    strftime('%Y-%m', Referral_Date)  AS YearMonth,
    COUNT(*)                           AS Referral_Count,
    COUNT(DISTINCT Token_Person_ID)    AS Unique_Patients
FROM synthetic_csds
GROUP BY YearMonth
ORDER BY YearMonth;


-- ─────────────────────────────────────────────────────────────────────────────
-- 2. REFERRAL DEMAND BY SERVICE TYPE
--    CYP102: ServiceType_Code / ServiceType_Desc
--    Identifies which services are under most pressure
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    ServiceType_Code,
    ServiceType_Desc,
    COUNT(*)                                        AS Referral_Count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS Pct_Of_Total,
    ROUND(AVG(WaitingDays_RTT), 1)                  AS Avg_Wait_Days,
    ROUND(AVG(CAST(WaitOver18Weeks AS FLOAT)) * 100, 1) AS Pct_Over_18Wks
FROM synthetic_csds
GROUP BY ServiceType_Code, ServiceType_Desc
ORDER BY Referral_Count DESC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 3. RTT (REFERRAL TO TREATMENT) PERFORMANCE
--    CYP104: WaitingDays_RTT, WaitOver18Weeks
--    NHS standard: % seen within 18 weeks (126 days)
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    ServiceType_Desc,
    COUNT(*)                                                    AS Total_Referrals,
    SUM(CASE WHEN WaitOver18Weeks = 0 THEN 1 ELSE 0 END)       AS Within_18_Wks,
    SUM(CASE WHEN WaitOver18Weeks = 1 THEN 1 ELSE 0 END)       AS Over_18_Wks,
    ROUND(
        SUM(CASE WHEN WaitOver18Weeks = 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    1)                                                          AS Pct_Within_18_Wks,
    ROUND(AVG(WaitingDays_RTT), 1)                              AS Mean_Wait_Days
FROM synthetic_csds
GROUP BY ServiceType_Desc
ORDER BY Pct_Within_18_Wks ASC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 4. SOURCE OF REFERRAL ANALYSIS
--    CYP101: SourceOfReferral_Code, SourceOfReferral_Desc
--    Understand demand pathways: GP vs self-referral vs NHS 111 etc.
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    SourceOfReferral_Code,
    SourceOfReferral_Desc,
    COUNT(*)                                        AS Count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS Pct_Of_Total,
    ROUND(AVG(WaitingDays_RTT), 1)                  AS Avg_Wait_Days
FROM synthetic_csds
GROUP BY SourceOfReferral_Code, SourceOfReferral_Desc
ORDER BY Count DESC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 5. DNA (DID NOT ATTEND) RATE BY SERVICE AND CONSULTATION MECHANISM
--    CYP201: DNA_Flag, ConsultationMechanism
--    High DNA rates affect capacity; telephone/video may differ from face-to-face
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    ServiceType_Desc,
    ConsultationMechanism,
    COUNT(*)                                              AS Total_Contacts,
    SUM(CASE WHEN DNA_Flag = 1 THEN 1 ELSE 0 END)        AS DNA_Count,
    ROUND(
        SUM(CASE WHEN DNA_Flag = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    1)                                                    AS DNA_Rate_Pct
FROM synthetic_csds
WHERE Contact_Date IS NOT NULL
GROUP BY ServiceType_Desc, ConsultationMechanism
ORDER BY DNA_Rate_Pct DESC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 6. URGENT COMMUNITY RESPONSE (UCR) – SERVICE TYPE 13
--    NHS standard: 2-hour response for urgent community response
--    CYP102: ServiceType_Code = '13'
--    CYP104: RTT start/wait (approximated as WaitingDays_RTT here)
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    strftime('%Y-%m', Referral_Date)            AS YearMonth,
    COUNT(*)                                     AS UCR_Referrals,
    -- In real CSDS: RTT measured in hours for UCR; approximated here
    SUM(CASE WHEN WaitingDays_RTT < 1 THEN 1 ELSE 0 END)  AS Within_2Hr_Approx,
    ROUND(
        SUM(CASE WHEN WaitingDays_RTT < 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    1)                                           AS Pct_Within_2Hr
FROM synthetic_csds
WHERE ServiceType_Code = '13'
GROUP BY YearMonth
ORDER BY YearMonth;


-- ─────────────────────────────────────────────────────────────────────────────
-- 7. DEPRIVATION (IMD) ANALYSIS
--    IMD_Decile derived from patient postcode (CYP001)
--    Decile 1 = most deprived, Decile 10 = least deprived
--    Equity analysis: are deprived populations waiting longer?
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    IMD_Decile,
    COUNT(*)                                              AS Referral_Count,
    ROUND(AVG(WaitingDays_RTT), 1)                        AS Avg_Wait_Days,
    ROUND(AVG(CAST(DNA_Flag AS FLOAT)) * 100, 1)          AS DNA_Rate_Pct,
    ROUND(AVG(CAST(WaitOver18Weeks AS FLOAT)) * 100, 1)   AS Pct_Over_18Wks
FROM synthetic_csds
GROUP BY IMD_Decile
ORDER BY IMD_Decile;


-- ─────────────────────────────────────────────────────────────────────────────
-- 8. OPEN CASELOAD SNAPSHOT
--    Referrals without a closure date = currently open caseload
--    CYP101: Referral_CloseDate
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    ServiceType_Desc,
    COUNT(*)                    AS Open_Referrals,
    ROUND(AVG(WaitingDays_RTT), 1) AS Avg_Days_Open
FROM synthetic_csds
WHERE Referral_CloseDate IS NULL
   OR Referral_CloseDate = ''
GROUP BY ServiceType_Desc
ORDER BY Open_Referrals DESC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 9. REFERRAL CLOSURE REASONS
--    CYP101: Referral_ClosureReason
--    Understand why pathways are ending
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    Referral_ClosureReason,
    COUNT(*)                                          AS Count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS Pct
FROM synthetic_csds
WHERE Referral_ClosureReason IS NOT NULL
  AND Referral_ClosureReason != ''
GROUP BY Referral_ClosureReason
ORDER BY Count DESC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 10. CONSULTATION MECHANISM TREND (v1.6 field)
--     CYP201: ConsultationMechanism (replaced 'Consultation Medium Used' in v1.6)
--     Face-to-face vs remote contact trends over time
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    strftime('%Y-%m', Referral_Date)  AS YearMonth,
    ConsultationMechanism,
    COUNT(*)                           AS Contact_Count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (
        PARTITION BY strftime('%Y-%m', Referral_Date)
    ), 1)                              AS Pct_Of_Month
FROM synthetic_csds
WHERE ConsultationMechanism IS NOT NULL
GROUP BY YearMonth, ConsultationMechanism
ORDER BY YearMonth, Contact_Count DESC;
