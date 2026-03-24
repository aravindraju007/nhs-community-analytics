-- ecds_queries.sql
-- SQL analysis queries for Emergency Care Data Set (ECDS v4.0)
-- Designed for use with the synthetic_ecds.csv dataset
--
-- Key fields (from ECDS Analytical TOS):
--   Patient demographics  | Arrival/Departure datetime
--   Acuity (MTS)          | Chief complaint (SNOMED CT)
--   Diagnosis (SNOMED CT) | Attendance source | Disposal code
--
-- Reference: ECDS v4.0, NHS England (CDS Type 011, mandated July 2024)
-- https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-sets/emergency-care-data-set-ecds/data-product


-- ─────────────────────────────────────────────────────────────────────────────
-- 1. 4-HOUR STANDARD PERFORMANCE
--    % of patients spending ≤ 240 minutes (4 hours) in the ED
--    Field: Breach_4Hour, TimeInDept_Mins
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    COUNT(*)                                                     AS Total_Attendances,
    SUM(CASE WHEN Breach_4Hour = 0 THEN 1 ELSE 0 END)           AS Within_4_Hours,
    ROUND(
        SUM(CASE WHEN Breach_4Hour = 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    1)                                                           AS Pct_Within_4_Hours,
    ROUND(AVG(TimeInDept_Mins), 0)                               AS Mean_Time_Mins,
    MIN(TimeInDept_Mins)                                         AS Min_Time_Mins,
    MAX(TimeInDept_Mins)                                         AS Max_Time_Mins
FROM synthetic_ecds;


-- Monthly 4-hour performance trend
SELECT
    strftime('%Y-%m', Arrival_Date)                              AS YearMonth,
    COUNT(*)                                                     AS Attendances,
    ROUND(
        SUM(CASE WHEN Breach_4Hour = 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    1)                                                           AS Pct_Within_4_Hours
FROM synthetic_ecds
GROUP BY YearMonth
ORDER BY YearMonth;


-- ─────────────────────────────────────────────────────────────────────────────
-- 2. HOURLY DEMAND PATTERN
--    Field: Arrival_Hour
--    Used for staffing and capacity planning
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    Arrival_Hour,
    COUNT(*)                                              AS Attendance_Count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1)   AS Pct_Of_Total,
    ROUND(AVG(TimeInDept_Mins), 0)                        AS Avg_Time_In_Dept_Mins
FROM synthetic_ecds
GROUP BY Arrival_Hour
ORDER BY Arrival_Hour;


-- ─────────────────────────────────────────────────────────────────────────────
-- 3. ACUITY (MANCHESTER TRIAGE SCORE) DISTRIBUTION
--    Field: Acuity_Score (1=Immediate, 5=Non-Urgent)
--    Understand clinical complexity and appropriate service use
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    Acuity_Score,
    Acuity_Desc,
    COUNT(*)                                              AS Count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1)   AS Pct_Of_Total,
    ROUND(AVG(TimeInDept_Mins), 0)                        AS Avg_Time_Mins,
    ROUND(
        SUM(CASE WHEN Breach_4Hour = 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    1)                                                    AS Pct_Within_4_Hours
FROM synthetic_ecds
GROUP BY Acuity_Score, Acuity_Desc
ORDER BY Acuity_Score;


-- ─────────────────────────────────────────────────────────────────────────────
-- 4. LEFT WITHOUT BEING SEEN (LWBS)
--    Field: LeftWithoutBeingSeen, Disposal_Code = '40'
--    Key quality/capacity indicator
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    ROUND(AVG(CAST(LeftWithoutBeingSeen AS FLOAT)) * 100, 1) AS LWBS_Rate_Pct,
    SUM(CASE WHEN LeftWithoutBeingSeen = 1 THEN 1 ELSE 0 END) AS LWBS_Count,
    COUNT(*)                                                  AS Total_Attendances
FROM synthetic_ecds;

-- LWBS by acuity – most clinically concerning is high-acuity LWBS
SELECT
    Acuity_Score,
    Acuity_Desc,
    COUNT(*)                                                        AS Total,
    SUM(CASE WHEN LeftWithoutBeingSeen = 1 THEN 1 ELSE 0 END)      AS LWBS_Count,
    ROUND(
        SUM(CASE WHEN LeftWithoutBeingSeen = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    1)                                                              AS LWBS_Pct
FROM synthetic_ecds
GROUP BY Acuity_Score, Acuity_Desc
ORDER BY Acuity_Score;


-- ─────────────────────────────────────────────────────────────────────────────
-- 5. ATTENDANCE SOURCE
--    Field: AttendanceSource_Code, AttendanceSource_Desc
--    Understand demand drivers: 999, GP, NHS 111, self-referral
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    AttendanceSource_Code,
    AttendanceSource_Desc,
    COUNT(*)                                          AS Count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS Pct_Of_Total,
    ROUND(AVG(TimeInDept_Mins), 0)                    AS Avg_Time_Mins,
    ROUND(
        SUM(CASE WHEN Breach_4Hour = 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    1)                                                AS Pct_Within_4_Hours
FROM synthetic_ecds
GROUP BY AttendanceSource_Code, AttendanceSource_Desc
ORDER BY Count DESC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 6. DISPOSAL (OUTCOME) ANALYSIS
--    Field: Disposal_Code, Disposal_Desc
--    Admission rate is a key operational metric
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    Disposal_Code,
    Disposal_Desc,
    COUNT(*)                                          AS Count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS Pct
FROM synthetic_ecds
GROUP BY Disposal_Code, Disposal_Desc
ORDER BY Count DESC;

-- Admission rate headline
SELECT
    ROUND(
        SUM(CASE WHEN Disposal_Code IN ('10','11','12') THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    1) AS Admission_Rate_Pct
FROM synthetic_ecds;


-- ─────────────────────────────────────────────────────────────────────────────
-- 7. CHIEF COMPLAINT DISTRIBUTION (SNOMED CT)
--    Field: ChiefComplaint_SNOMED, ChiefComplaint_Desc
--    ECDS v4.0 uses SNOMED CT for all clinical coding (replacing legacy A&E codes)
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    ChiefComplaint_SNOMED,
    ChiefComplaint_Desc,
    COUNT(*)                                          AS Count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS Pct
FROM synthetic_ecds
GROUP BY ChiefComplaint_SNOMED, ChiefComplaint_Desc
ORDER BY Count DESC
LIMIT 15;


-- ─────────────────────────────────────────────────────────────────────────────
-- 8. DEPRIVATION (IMD) ANALYSIS
--    Field: IMD_Decile (derived from postcode)
--    Decile 1 = most deprived; Decile 10 = least deprived
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    IMD_Decile,
    COUNT(*)                                                      AS Attendance_Count,
    ROUND(AVG(TimeInDept_Mins), 0)                                AS Avg_Time_Mins,
    ROUND(AVG(CAST(LeftWithoutBeingSeen AS FLOAT)) * 100, 1)      AS LWBS_Rate_Pct,
    ROUND(AVG(CAST(Breach_4Hour AS FLOAT)) * 100, 1)              AS Breach_Rate_Pct,
    ROUND(
        SUM(CASE WHEN Disposal_Code IN ('10','11','12') THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    1)                                                            AS Admission_Rate_Pct
FROM synthetic_ecds
GROUP BY IMD_Decile
ORDER BY IMD_Decile;


-- ─────────────────────────────────────────────────────────────────────────────
-- 9. ATTENDANCES BY AGE GROUP
--    Field: Age_Group
--    Elderly (75+) and young children (0-4) typically highest attenders
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    Age_Group,
    COUNT(*)                                          AS Attendance_Count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS Pct,
    ROUND(AVG(TimeInDept_Mins), 0)                    AS Avg_Time_Mins,
    ROUND(
        SUM(CASE WHEN Disposal_Code IN ('10','11','12') THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    1)                                                AS Admission_Rate_Pct
FROM synthetic_ecds
GROUP BY Age_Group
ORDER BY MIN(Age_At_Arrival);


-- ─────────────────────────────────────────────────────────────────────────────
-- 10. WINTER PRESSURE ANALYSIS
--     Monthly attendances with 4-hour breach and admission rates
--     Key for seasonal capacity planning
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    strftime('%Y-%m', Arrival_Date)                                AS YearMonth,
    COUNT(*)                                                       AS Attendances,
    ROUND(
        SUM(CASE WHEN Breach_4Hour = 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    1)                                                             AS Pct_Within_4_Hours,
    ROUND(
        SUM(CASE WHEN Disposal_Code IN ('10','11','12') THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    1)                                                             AS Admission_Rate_Pct,
    ROUND(AVG(CAST(LeftWithoutBeingSeen AS FLOAT)) * 100, 1)       AS LWBS_Rate_Pct
FROM synthetic_ecds
GROUP BY YearMonth
ORDER BY YearMonth;
