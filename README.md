# Real-Time Healthcare Claims Fraud, Waste & Abuse (FWA) Streaming Pipeline

An end-to-end, event-driven **AWS Lambda Architecture** data engineering pipeline that ingests synthetic healthcare billing claims in real time, flags suspicious **Fraud, Waste, and Abuse (FWA)** patterns in sub-second latency, and archives 100% of raw claims into a compressed **Apache Parquet** data lake for SQL analytics.

---

## Architecture Overview

Every incoming healthcare claim splits into **two parallel processing paths** upon entering Amazon Kinesis Data Streams:

```text
[Python + Faker Producer] ──▶ [Amazon Kinesis Data Streams] (Partitioned by patient_id)
                                          │
                        ┌─────────────────┴─────────────────┐
                        ▼ (Hot Path: < 1s Latency)          ▼ (Cold Path: 60s Micro-Batch)
               [AWS Lambda Consumer]             [Amazon Data Firehose]
          (Stateful & Stateless FWA Rules)       (JSON ──▶ Apache Parquet via Glue)
                        │                                   │
                        ▼                                   ▼
               [Amazon DynamoDB]                      [Amazon S3]
          (flaggedhealthcareclaims)              (Parquet Data Lake)
                                                            │
                                                            ▼
                                                     [Amazon Athena]
                                                (historical analysis)
```

### Dual-Path Design Rationale
* **Hot Path (Real-Time Operational Alerting):** `Kinesis Data Streams` → `AWS Lambda` → `Amazon DynamoDB` evaluates incoming claims in milliseconds and persists only flagged FWA alerts so payers can intervene before improper payouts occur.
* **Cold Path (Historical Data Lake & Analytics):** `Kinesis Data Streams` → `Amazon Data Firehose` → `AWS Glue Data Catalog` → `Amazon S3` → `Amazon Athena` buffers 100% of claims, converts raw JSON into Snappy-compressed **Apache Parquet**, and enables cost-efficient analytical SQL queries.

---

## Tech Stack

| Layer | Technology / AWS Service | Purpose |
| :--- | :--- | :--- |
| **Data Generation** | Python 3, `Faker`, `boto3` | Simulates HIPAA-safe healthcare claims on the fly using realistic CPT & ICD-10 medical codes |
| **Streaming Ingestion** | Amazon Kinesis Data Streams | High-throughput ingestion partitioned by `patient_id` to preserve per-patient event ordering |
| **Stream Processing** | AWS Lambda (Python 3.12) | Evaluates real-time FWA rules using both stateless inspection and stateful DynamoDB lookups |
| **Operational Alert Store** | Amazon DynamoDB | Low-latency NoSQL storage (`flaggedhealthcareclaims`) for immediate fraud triage |
| **Batch Delivery & Schema** | Amazon Data Firehose & AWS Glue | Micro-batches raw JSON and converts records to Apache Parquet using `healthcarest_db.raw_claims` |
| **Data Lake & Analytics** | Amazon S3 & Amazon Athena | Stores partitioned Parquet files (`s3://health-stream-realtime/claims/`) for serverless SQL querying |

---

## Healthcare Domain & FWA Detection Rules

Insurance claims pair **ICD-10** diagnosis codes (why care was needed) with **CPT** procedure codes (what service was billed). The Lambda consumer (`claims-detector-fwa`) evaluates four automated rules:

1. **Upcoding Detection (Abuse):** Flags routine office visits (`CPT 99213` / `99214`) billed above **\$1,500.00**.
2. **Geographic Mismatch (Fraud):** Flags `ROUTINE` care where `patient_state != provider_state`.
3. **Watchlist Provider Screening (Fraud):** Flags claims submitted under high-risk National Provider Identifiers (`provider_npi` starting with `999`).
4. **Stateful Duplicate Claim Detection (Waste/Abuse):** Queries DynamoDB in real time using `patient_id` (Partition Key) and `claim_timestamp` (Sort Key) to detect if the exact same `cpt_code` was already billed for that patient on the same date.

---

## Repository Structure

```text
healthcare-streaming/
├── fakertest.py              # Synthetic claim generator with ICD-10/CPT pairs & anomaly injection
├── kinesis_producer.py      # Boto3 producer streaming JSON payloads to Kinesis Data Streams
├── lambda_function.py       # AWS Lambda FWA rule engine & stateful DynamoDB duplicate checker
├── athena_queries.sql       # Analytical SQL queries for provider & CPT billing outlier analysis
├── screenshots/             # End-to-end execution proofs across AWS services
└── README.md
```

---

## Setup & Execution Guide

### 1. Prerequisites
* AWS Account (`us-east-1`) with IAM permissions for Kinesis, Lambda, DynamoDB, Firehose, Glue, S3, and Athena.
* Python 3.9+ and AWS CLI configured locally (`aws configure`).

```bash
pip install faker boto3
```

### 2. Provision AWS Infrastructure
1. **Amazon DynamoDB:** Create table `flaggedhealthcareclaims` with Partition Key `patient_id` (`String`) and Sort Key `claim_timestamp` (`String`).
2. **Amazon S3 & AWS Glue:** Create S3 bucket `health-stream-realtime` and Glue catalog table `healthcarest_db.raw_claims` pointing to `s3://health-stream-realtime/claims/`.
3. **Amazon Kinesis Data Streams:** Create stream `healthrealstream` (1 shard) and attach it as an event source trigger (`Starting position: Latest`) to Lambda function `claims-detector-fwa`.
4. **Amazon Data Firehose:** Create delivery stream reading from `healthrealstream`, converting JSON to **Apache Parquet** via `healthcarest_db.raw_claims` (`64 MiB` buffer size / `60s` buffer interval), and writing to `s3://health-stream-realtime/claims/`.

### 3. Run the Live Stream
```bash
python3 kinesis_producer.py
```

### 4. Query Historical Parquet Data in Amazon Athena
```sql
SELECT 
    cpt_code,
    claim_type,
    COUNT(*) AS total_claims,
    ROUND(AVG(billed_amount), 2) AS avg_billed_amount,
    MAX(billed_amount) AS max_billed_amount
FROM healthcarest_db.raw_claims
GROUP BY cpt_code, claim_type
ORDER BY max_billed_amount DESC;
```

---

## Pipeline Execution Screenshots

* **Live Producer Stream:** `screenshots/01_producer_stream.png`
* **Kinesis Ingestion Metrics:** `screenshots/02_kinesis_metrics1,2.png`
* **Lambda Trigger & FWA Rules:** `screenshots/03_lambda_fwa_rules.png`
* **DynamoDB Flagged Alerts:** `screenshots/04_dynamodb_alerts.png`
* **S3 Parquet Data Lake:** `screenshots/05_s3_parquet_lake.png`
* **Athena SQL Analytics:** `screenshots/06_athena_res1,2,3,4.png`

---


