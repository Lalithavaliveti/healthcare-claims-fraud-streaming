import json
import base64
import boto3
from decimal import Decimal

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('flaggedhealthcareclaims')

def lambda_handler(event, context):
    for record in event['Records']:
        payload = base64.b64decode(record['kinesis']['data']).decode('utf-8')
        claim = json.loads(payload, parse_float=Decimal)
        
        reasons = []
        
        # Rule 1: Upcoding (Routine visit billed > $1,500)
        if claim.get('cpt_code') in ['99213', '99214'] and claim.get('billed_amount', 0) > Decimal('1500.00'):
            reasons.append("Suspected Upcoding: High amount for routine CPT")
            
        # Rule 2: Geographic mismatch for routine care
        if claim.get('patient_state') != claim.get('provider_state') and claim.get('claim_type') == 'ROUTINE':
            reasons.append("Geographic Mismatch: Out-of-state routine claim")
            
        # Rule 3: Watchlist Provider NPI
        if str(claim.get('provider_npi', '')).startswith('999'):
            reasons.append("Watchlist Provider NPI")

        if reasons:
            claim['alert_reasons'] = reasons
            table.put_item(Item=claim)
            print(f"FWA ALERT: {claim['claim_id']} | {', '.join(reasons)}")
            
    return {'statusCode': 200, 'body': f"Evaluated {len(event['Records'])} claims"}