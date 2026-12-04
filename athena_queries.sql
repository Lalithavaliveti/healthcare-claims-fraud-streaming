-- ============================================================================
-- Real-Time Healthcare Claims FWA Analytics (Amazon Athena SQL)
-- Database: healthcarest_db | Table: raw_claims (Apache Parquet on S3)
-- ============================================================================

-- 1. Data Ingestion Sanity Check (Preview Latest Streamed Claims)
SELECT 
    claim_id,
    patient_id,
    provider_npi,
    icd10_code,
    cpt_code,
    claim_type,
    billed_amount,
    patient_state,
    provider_state,
    claim_timestamp
FROM healthcarest_db.raw_claims
ORDER BY claim_timestamp DESC
LIMIT 20;


-- 2. CPT Procedure Cost Distribution & Outlier Summary
-- Identifies procedures with extreme max-to-average billing spreads (Upcoding signals)
SELECT 
    cpt_code,
    claim_type,
    COUNT(*) AS total_claims,
    ROUND(MIN(billed_amount), 2) AS min_billed,
    ROUND(AVG(billed_amount), 2) AS avg_billed,
    ROUND(MAX(billed_amount), 2) AS max_billed,
    ROUND(SUM(billed_amount), 2) AS total_spend
FROM healthcarest_db.raw_claims
GROUP BY cpt_code, claim_type
ORDER BY max_billed DESC;


-- 3. Historical FWA Rule Audit Across the Parquet Data Lake
-- Categorizes all ingested claims by suspected Fraud, Waste, or Abuse type
SELECT 
    CASE 
        WHEN cpt_code IN ('99213', '99214') AND billed_amount > 1500.00 THEN 'Suspected Upcoding'
        WHEN patient_state <> provider_state AND claim_type = 'ROUTINE' THEN 'Geographic Mismatch'
        WHEN provider_npi LIKE '999%' THEN 'Watchlist Provider NPI'
        ELSE 'Normal Claim'
    END AS fwa_category,
    COUNT(*) AS claim_count,
    ROUND(SUM(billed_amount), 2) AS total_billed_amount,
    ROUND(AVG(billed_amount), 2) AS avg_claim_amount
FROM healthcarest_db.raw_claims
GROUP BY 1
ORDER BY total_billed_amount DESC;


-- 4. Top High-Risk Providers by Flagged Dollar Exposure
-- Ranks providers generating the largest dollar volume of anomalous routine claims
SELECT 
    provider_npi,
    provider_state,
    COUNT(*) AS flagged_claim_count,
    ROUND(SUM(billed_amount), 2) AS flagged_exposure_usd
FROM healthcarest_db.raw_claims
WHERE (cpt_code IN ('99213', '99214') AND billed_amount > 1500.00)
   OR (patient_state <> provider_state AND claim_type = 'ROUTINE')
   OR (provider_npi LIKE '999%')
GROUP BY provider_npi, provider_state
ORDER BY flagged_exposure_usd DESC
LIMIT 10;
