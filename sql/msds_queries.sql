-- msds_queries.sql
-- SQL analysis queries for Maternity Services Data Set (MSDS v2.0)
-- Designed for use with the synthetic_msds.csv dataset
--
-- Key tables modelled (flattened extract):
--   MSD001 Mother demographics  | MSD101 Booking appointment
--   MSD201 Antenatal contacts   | MSD301 Labour & delivery
--   MSD401 Baby demographics    | MSD501 Postnatal care
--
-- Reference: MSDS v2.0, NHS England
-- https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-sets/maternity-services-data-set


-- ─────────────────────────────────────────────────────────────────────────────
-- 1. ANTENATAL BOOKING TIMELINESS
--    MSD101: Gestation_At_Booking_Wks, BookedBy10Weeks
--    NHS target: 90% of women to have first booking appointment by 10 weeks
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    COUNT(*)                                                      AS Total_Maternities,
    SUM(CASE WHEN BookedBy10Weeks = 1 THEN 1 ELSE 0 END)         AS Booked_By_10_Weeks,
    ROUND(
        SUM(CASE WHEN BookedBy10Weeks = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    1)                                                            AS Pct_By_10_Weeks,
    ROUND(AVG(Gestation_At_Booking_Wks), 1)                      AS Mean_Gestation_At_Booking,
    MIN(Gestation_At_Booking_Wks)                                 AS Min_Gestation,
    MAX(Gestation_At_Booking_Wks)                                 AS Max_Gestation
FROM synthetic_msds;


-- ─────────────────────────────────────────────────────────────────────────────
-- 2. BOOKING TIMELINESS BY DEPRIVATION (EQUITY ANALYSIS)
--    MSD001: IMD_Decile
--    Are women from deprived areas booking later?
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    IMD_Decile,
    COUNT(*)                                                    AS Maternities,
    ROUND(AVG(Gestation_At_Booking_Wks), 1)                    AS Avg_Gestation_At_Booking,
    ROUND(
        SUM(CASE WHEN BookedBy10Weeks = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    1)                                                          AS Pct_Booked_By_10_Weeks
FROM synthetic_msds
GROUP BY IMD_Decile
ORDER BY IMD_Decile;


-- ─────────────────────────────────────────────────────────────────────────────
-- 3. MODE OF DELIVERY BREAKDOWN
--    MSD301: DeliveryMethod_Code, DeliveryMethod_Desc
--    Key clinical audit metric
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    DeliveryMethod_Code,
    DeliveryMethod_Desc,
    COUNT(*)                                          AS Count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS Pct_Of_Total
FROM synthetic_msds
GROUP BY DeliveryMethod_Code, DeliveryMethod_Desc
ORDER BY Count DESC;


-- Caesarean section rate (elective + emergency combined)
SELECT
    ROUND(
        SUM(CASE WHEN DeliveryMethod_Code IN ('7', '8') THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    1) AS Caesarean_Rate_Pct,
    ROUND(
        SUM(CASE WHEN DeliveryMethod_Code = '7' THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    1) AS Elective_CS_Pct,
    ROUND(
        SUM(CASE WHEN DeliveryMethod_Code = '8' THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    1) AS Emergency_CS_Pct
FROM synthetic_msds;


-- ─────────────────────────────────────────────────────────────────────────────
-- 4. PRETERM BIRTH RATE
--    MSD301: Preterm_Birth, Gestation_At_Delivery_Wks
--    Saving Babies Lives Care Bundle v3 (SBLCBv3) key indicator
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    CASE
        WHEN Gestation_At_Delivery_Wks < 28 THEN 'Extremely Preterm (<28 wks)'
        WHEN Gestation_At_Delivery_Wks < 32 THEN 'Very Preterm (28-31 wks)'
        WHEN Gestation_At_Delivery_Wks < 37 THEN 'Moderate/Late Preterm (32-36 wks)'
        ELSE 'Term (37+ wks)'
    END                                                      AS Gestation_Category,
    COUNT(*)                                                 AS Count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1)      AS Pct
FROM synthetic_msds
GROUP BY Gestation_Category
ORDER BY MIN(Gestation_At_Delivery_Wks);


-- ─────────────────────────────────────────────────────────────────────────────
-- 5. SMOKING STATUS AT BOOKING
--    MSD201: SmokingStatus_Code, SmokingStatus_Desc
--    SBLCBv3 Element 2: Carbon Monoxide testing at first contact
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    SmokingStatus_Code,
    SmokingStatus_Desc,
    COUNT(*)                                          AS Count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS Pct
FROM synthetic_msds
GROUP BY SmokingStatus_Code, SmokingStatus_Desc
ORDER BY Count DESC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 6. BREASTFEEDING INITIATION
--    MSD501: Breastfeeding_Code, Breastfeeding_Desc
--    NHS Long Term Plan: increase breastfeeding initiation rates
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    Breastfeeding_Code,
    Breastfeeding_Desc,
    COUNT(*)                                          AS Count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS Pct
FROM synthetic_msds
GROUP BY Breastfeeding_Code, Breastfeeding_Desc
ORDER BY Count DESC;

-- Initiation rate headline figure
SELECT
    ROUND(
        SUM(CASE WHEN Breastfeeding_Code = '1' THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    1) AS Breastfeeding_Initiation_Rate_Pct
FROM synthetic_msds;


-- ─────────────────────────────────────────────────────────────────────────────
-- 7. CONTINUITY OF CARER
--    MSD201: Continuity_Of_Carer
--    NHS ambition: >75% of women on continuity pathway
--    Breakdown by ethnicity and deprivation for equity monitoring
-- ─────────────────────────────────────────────────────────────────────────────

-- Overall rate
SELECT
    ROUND(AVG(CAST(Continuity_Of_Carer AS FLOAT)) * 100, 1) AS Pct_On_Continuity_Pathway
FROM synthetic_msds;

-- By deprivation (equity analysis)
SELECT
    IMD_Decile,
    COUNT(*)                                                     AS Maternities,
    ROUND(AVG(CAST(Continuity_Of_Carer AS FLOAT)) * 100, 1)    AS Pct_Continuity
FROM synthetic_msds
GROUP BY IMD_Decile
ORDER BY IMD_Decile;

-- By ethnicity
SELECT
    Ethnicity_Desc,
    COUNT(*)                                                     AS Maternities,
    ROUND(AVG(CAST(Continuity_Of_Carer AS FLOAT)) * 100, 1)    AS Pct_Continuity
FROM synthetic_msds
GROUP BY Ethnicity_Desc
ORDER BY Pct_Continuity ASC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 8. BIRTH WEIGHT ANALYSIS
--    MSD401: Birth_Weight_Grams, LowBirthWeight
--    Low birth weight < 2,500g; very low < 1,500g
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    CASE
        WHEN Birth_Weight_Grams < 1500 THEN 'Very Low (<1500g)'
        WHEN Birth_Weight_Grams < 2500 THEN 'Low (1500-2499g)'
        WHEN Birth_Weight_Grams < 4000 THEN 'Normal (2500-3999g)'
        ELSE 'High (4000g+)'
    END                                                      AS Weight_Category,
    COUNT(*)                                                 AS Count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1)      AS Pct
FROM synthetic_msds
GROUP BY Weight_Category
ORDER BY MIN(Birth_Weight_Grams);


-- ─────────────────────────────────────────────────────────────────────────────
-- 9. POSTNATAL LENGTH OF STAY BY DELIVERY METHOD
--    MSD501: LOS_Days; MSD301: DeliveryMethod_Code
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    CASE DeliveryMethod_Code
        WHEN '0' THEN 'Spontaneous Vaginal'
        WHEN '1' THEN 'Spontaneous Vaginal'
        WHEN '2' THEN 'Instrumental'
        WHEN '3' THEN 'Instrumental'
        WHEN '4' THEN 'Instrumental'
        WHEN '5' THEN 'Vaginal Breech'
        WHEN '6' THEN 'Vaginal Breech'
        WHEN '7' THEN 'Elective Caesarean'
        WHEN '8' THEN 'Emergency Caesarean'
        ELSE 'Unknown'
    END                              AS Delivery_Category,
    COUNT(*)                         AS Count,
    ROUND(AVG(LOS_Days), 1)          AS Mean_LOS_Days,
    MIN(LOS_Days)                    AS Min_LOS,
    MAX(LOS_Days)                    AS Max_LOS
FROM synthetic_msds
GROUP BY Delivery_Category
ORDER BY Mean_LOS_Days DESC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 10. MONTHLY DELIVERY VOLUMES
--     Demand planning: how many deliveries per month?
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    strftime('%Y-%m', Delivery_Date)  AS YearMonth,
    COUNT(*)                           AS Delivery_Count,
    SUM(CASE WHEN Preterm_Birth = 1 THEN 1 ELSE 0 END) AS Preterm_Count,
    ROUND(
        SUM(CASE WHEN Preterm_Birth = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
    1)                                 AS Preterm_Rate_Pct
FROM synthetic_msds
GROUP BY YearMonth
ORDER BY YearMonth;
