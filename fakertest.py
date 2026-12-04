import json
import time
import random
from datetime import datetime, timezone
from faker import Faker

fake = Faker()

# (ICD-10 Diagnosis, CPT Procedure, Normal Price)
MEDICAL_CODES = [
    ("J06.9", "99213", 180.00),   # Common cold -> Routine office visit
    ("I10", "99214", 250.00),     # High blood pressure -> Detailed visit
    ("E11.9", "83036", 65.00),    # Type 2 diabetes -> HbA1c lab test
    ("M54.5", "72148", 1200.00),  # Lower back pain -> Lumbar MRI
    ("S83.511A", "29888", 6500.00)# ACL tear -> Knee surgery
]

def generate_claim():
    icd10, cpt, normal_price = random.choice(MEDICAL_CODES)
    patient_state = fake.state_abbr()
    provider_state = patient_state
    provider_npi = f"1{random.randint(100000000, 999999999)}"
    billed_amount = round(random.uniform(normal_price * 0.8, normal_price * 1.15), 2)
    claim_type = "ROUTINE" if cpt in ["99213", "99214", "83036"] else "SPECIALTY"

    # Inject a fraud/waste anomaly ~20% of the time
    if random.random() < 0.20:
        anomaly_type = random.choice(["UPCODE", "GEO", "NPI"])
        if anomaly_type == "UPCODE":
            cpt = "99213"
            claim_type = "ROUTINE"
            billed_amount = round(random.uniform(1800.00, 4500.00), 2)
        elif anomaly_type == "GEO":
            claim_type = "ROUTINE"
            provider_state = "FL" if patient_state != "FL" else "NY"
        elif anomaly_type == "NPI":
            provider_npi = f"999{random.randint(1000000, 9999999)}"

    return {
        "claim_id": f"CLM-{fake.uuid4()[:8].upper()}",
        "patient_id": f"PAT-{random.randint(1000, 1050)}",
        "provider_npi": provider_npi,
        "icd10_code": icd10,
        "cpt_code": cpt,
        "claim_type": claim_type,
        "billed_amount": billed_amount,
        "patient_state": patient_state,
        "provider_state": provider_state,
        "claim_timestamp": datetime.now(timezone.utc).isoformat()
    }

