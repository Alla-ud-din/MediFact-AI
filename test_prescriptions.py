
from datetime import date

from medifact.db.database import initialize_database
from medifact.services.patients import get_all_patients
from medifact.services.prescriptions import (
    create_prescription,
    get_prescription,
    get_patient_prescriptions,
    update_verification_status,
)
from medifact.services.medications import (
    get_patient_medications,
    record_medication_event,
    get_medication_events,
    update_medication_status,
)

initialize_database()

# Use the synthetic patient created in the earlier test.
patients = get_all_patients()

if not patients:
    raise RuntimeError(
        "No patient found. Run test_patients.py first."
    )

patient = patients[0]
patient_id = patient["id"]

print("PATIENT:", patient["first_name"], patient["last_name"])
print("PATIENT CODE:", patient["patient_code"])

# Create one prescription with two medicines.
result = create_prescription(
    patient_id=patient_id,
    prescription_date=date.today().isoformat(),
    prescriber="Dr. Demo",
    source="Demonstration entry",
    original_text="Original prescription wording for demonstration.",
    notes="Synthetic test record.",
    medications=[
        {
            "medicine_name": "Medicine A",
            "strength": "500 mg",
            "dosage": "As documented",
            "frequency": "As documented",
            "route": "Oral",
            "duration": "As documented",
            "instructions": "Demonstration only",
        },
        {
            "medicine_name": "Medicine B",
            "strength": "10 mg",
            "dosage": "As documented",
            "frequency": "As documented",
            "route": "Oral",
            "duration": "As documented",
            "instructions": "Demonstration only",
        },
    ],
)

prescription_id = result["prescription_id"]
medication_ids = result["medication_ids"]

print("\nPRESCRIPTION CREATED")
print("Prescription ID:", prescription_id)
print("Medication count:", len(medication_ids))

# Retrieve prescription and associated medicines.
prescription = get_prescription(prescription_id)

print("\nPRESCRIPTION DETAILS")
print("Original text:", prescription["original_text"])
print("Verification:", prescription["verification_status"])

for medicine in prescription["medications"]:
    print(
        medicine["medicine_name"],
        "|",
        medicine["strength"],
        "|",
        medicine["status"],
    )

# Record a human review status.
update_verification_status(
    prescription_id,
    "Needs Review",
    user_name="Demo Reviewer",
    notes="Synthetic test review.",
)

print(
    "\nUPDATED VERIFICATION:",
    get_prescription(prescription_id)["verification_status"],
)

# Record a medication event.
event_id = record_medication_event(
    medication_id=medication_ids[0],
    event_date=date.today().isoformat(),
    event_time="09:00",
    status="Taken",
    notes="Synthetic demonstration event.",
    user_name="Demo Staff",
)

print("\nMEDICATION EVENT CREATED:", event_id)

# Retrieve event history.
events = get_medication_events(medication_ids[0])

print("EVENT HISTORY COUNT:", len(events))
print("LATEST EVENT STATUS:", events[0]["status"])

# Update medication status.
update_medication_status(
    medication_ids[1],
    "Paused",
    user_name="Demo Staff",
    notes="Synthetic test status update.",
)

# Retrieve patient-level records.
print(
    "\nPATIENT PRESCRIPTION COUNT:",
    len(get_patient_prescriptions(patient_id)),
)

print(
    "PATIENT MEDICATION COUNT:",
    len(get_patient_medications(patient_id)),
)

print("\nALL PRESCRIPTION AND MEDICATION TESTS COMPLETED.")
