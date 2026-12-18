
from medifact.db.database import initialize_database
from medifact.services.patients import (
    create_patient,
    get_patient,
    get_all_patients,
    search_patients,
    update_patient,
)

# Initialize database
initialize_database()

# Register a demonstration patient
patient_id = create_patient(
    first_name="Ahmed",
    last_name="Khan",
    date_of_birth="1990-05-15",
    sex="Male",
    phone="03000000000",
    email="ahmed@example.com",
    blood_group="O+",
    allergies="Not documented",
    chronic_conditions="Not documented",
)

print("\nPATIENT REGISTERED")
print("------------------")

patient = get_patient(patient_id)

print("Patient ID:", patient["patient_code"])
print("Name:", patient["first_name"], patient["last_name"])

# Test search
print("\nSEARCH RESULTS")
print("--------------")

results = search_patients("Ahmed")

for item in results:
    print(item["patient_code"], item["first_name"])

# Test update
update_patient(
    patient_id,
    {"phone": "03111111111"}
)

updated = get_patient(patient_id)

print("\nUPDATED PHONE:", updated["phone"])

# Test patient count
print("\nTOTAL PATIENTS:", len(get_all_patients()))
