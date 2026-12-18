
from medifact.db.database import initialize_database
from medifact.services.patients import create_patient
from medifact.services.safety import (
    create_safety_flag,
    get_patient_flags,
    review_safety_flag,
    check_patient_data_quality,
)
from medifact.services.laboratory import (
    create_laboratory_report,
    add_laboratory_result,
    get_patient_laboratory_history,
)

initialize_database()

# Create demonstration patient
patient_id = create_patient(
    first_name="Sara",
    last_name="Ahmed",
    date_of_birth="1995-04-12",
    sex="Female",
    phone="03000000001",
)

# SAFETY TEST
flag_id = create_safety_flag(
    patient_id=patient_id,
    flag_type="Documentation",
    description="Contact information requires staff verification.",
)

print("\nSAFETY FLAG CREATED:", flag_id)

flags = get_patient_flags(patient_id)
print("PATIENT FLAGS:", len(flags))

review_safety_flag(
    flag_id,
    reviewed_by="Demo Staff",
    decision="Reviewed",
)

print("FLAG REVIEW STATUS:", get_patient_flags(patient_id)[0]["status"])

issues = check_patient_data_quality(patient_id)
print("DATA QUALITY ISSUES:", len(issues))

# LABORATORY TEST
report_id = create_laboratory_report(
    patient_id=patient_id,
    report_date="2026-12-18",
    laboratory_name="Demo Laboratory",
    report_type="Blood Test",
)

print("\nLABORATORY REPORT CREATED:", report_id)

result_id = add_laboratory_result(
    report_id=report_id,
    test_name="Hemoglobin",
    result_value="13.5",
    unit="g/dL",
    reference_range="As printed on original report",
    recorded_interpretation=None,
)

print("LAB RESULT CREATED:", result_id)

history = get_patient_laboratory_history(patient_id)

print("LAB HISTORY COUNT:", len(history))
print("LATEST TEST:", history[0]["test_name"])
print("RECORDED VALUE:", history[0]["result_value"])

print("\nSAFETY AND LABORATORY TESTS COMPLETED.")
