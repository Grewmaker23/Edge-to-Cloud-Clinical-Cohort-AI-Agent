import json
import os
import random
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

DATA_DIR = Path(os.getenv("FHIR_DATA_DIR", "./sim_fhir_bundles")).expanduser().resolve()
DATA_DIR.mkdir(parents=True, exist_ok=True)

surgeries = ["Appendectomy", "Laparoscopic Cholecystectomy", "Coronary Bypass", "Knee Arthroplasty"]

for i in range(1, 121):
    gender = random.choice(["male", "female"])
    birth_year = random.randint(1945, 2004)
    has_surg = random.random() < 0.65
    has_iver = random.random() < 0.35
    # Inject a realistic statistical pattern so tests detect real signal
    comp = 1 if (has_surg and (2026 - birth_year > 62) and random.random() < 0.45) else int(random.random() < 0.08)

    entries = [
        {
            "resource": {
                "resourceType": "Patient",
                "id": f"PAT-{1000+i}",
                "name": [{"family": f"SecretLastName{i}", "given": [f"SecretFirst{i}"]}],
                "telecom": [{"system": "phone", "value": f"+91-98000{i:05d}"}],
                "gender": gender,
                "birthDate": f"{birth_year}-06-15",
            }
        }
    ]
    if has_surg:
        entries.append({"resource": {"resourceType": "Procedure", "code": {"text": random.choice(surgeries)}}})
    if has_iver:
        entries.append({"resource": {"resourceType": "MedicationRequest", "medicationCodeableConcept": {"text": "Ivermectin 12mg Oral Tablet"}}})
    entries.append({"resource": {"resourceType": "Observation", "code": {"text": "PostOp_Complication"}, "valueInteger": comp}})

    with (DATA_DIR / f"bundle_{i:03d}.json").open("w", encoding="utf-8") as f:
        json.dump({"resourceType": "Bundle", "type": "collection", "entry": entries}, f)

print(f"Generated 120 FHIR R4 JSON bundles in {DATA_DIR}")
