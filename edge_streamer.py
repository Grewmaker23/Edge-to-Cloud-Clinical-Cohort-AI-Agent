from __future__ import annotations
import hashlib
import json
import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

DEFAULT_DATA_DIR = Path(os.getenv("FHIR_DATA_DIR", "./sim_fhir_bundles")).expanduser().resolve()


def _get_hash_salt() -> str:
    salt = os.getenv("EDGE_HASH_SALT")
    if not salt:
        raise RuntimeError("EDGE_HASH_SALT is required; set it in your .env before streaming FHIR data.")
    return salt

def calc_age(birth_date_str: str) -> int:
    born = date.fromisoformat(birth_date_str)
    today = date.today()
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))

def extract_and_chunk(data_dir: str | Path = DEFAULT_DATA_DIR, chunk_size: int = 25):
    """Streams FHIR JSON bundles with minimal RAM, strips PHI, and yields anonymized chunks."""
    data_path = Path(data_dir).expanduser().resolve()
    salt = _get_hash_salt()
    batch = []
    for filepath in sorted(data_path.glob("*.json")):
        with open(filepath, "r", encoding="utf-8") as f:
            bundle = json.load(f)

        patient_info = {"anon_id": None, "gender": "unknown", "age": None}
        surgeries = []
        ivermectin_exposed = False
        medications = []
        outcome_flag = 0

        for entry in bundle.get("entry", []):
            res = entry.get("resource", {})
            rtype = res.get("resourceType")

            if rtype == "Patient":
                raw_id = res.get("id", "unknown")
                patient_info["anon_id"] = hashlib.sha256(f"{salt}:{raw_id}".encode()).hexdigest()[:12]
                patient_info["gender"] = res.get("gender", "unknown")
                if "birthDate" in res:
                    patient_info["age"] = calc_age(res["birthDate"])
                # Notice: name, address, telecom, MRN are never read or transmitted

            elif rtype == "Procedure":
                proc_text = res.get("code", {}).get("text", "Unspecified Procedure")
                surgeries.append(proc_text)

            elif rtype == "MedicationRequest":
                med_text = res.get("medicationCodeableConcept", {}).get("text", "").lower()
                medications.append(med_text)
                if "ivermectin" in med_text:
                    ivermectin_exposed = True

            elif rtype == "Observation":
                if res.get("code", {}).get("text") == "PostOp_Complication":
                    outcome_flag = int(res.get("valueInteger", 0))

        if patient_info["anon_id"] and patient_info["age"] is not None:
            age = patient_info["age"]
            bracket = "18-39" if age < 40 else ("40-59" if age < 60 else "60+")
            batch.append({
                "anon_id": patient_info["anon_id"],
                "gender": patient_info["gender"],
                "age": age,
                "age_bracket": bracket,
                "has_surgery": int(len(surgeries) > 0),
                "surgery_types": surgeries,
                "ivermectin_exposed": int(ivermectin_exposed),
                "medications": medications,
                "complication": outcome_flag,
            })

        if len(batch) >= chunk_size:
            yield batch
            batch = []

    if batch:
        yield batch
