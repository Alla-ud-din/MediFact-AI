
import pandas as pd
import streamlit as st
from datetime import date

from medifact.services.patients import get_all_patients
from medifact.services.prescriptions import (
    create_prescription,
    get_patient_prescriptions,
    get_prescription,
    update_verification_status,
    VALID_VERIFICATION_STATUSES,
)


def patient_options():
    patients = get_all_patients()

    options = {}

    for patient in patients:
        label = (
            f'{patient["patient_code"]} - '
            f'{patient["first_name"]} '
            f'{patient.get("last_name") or ""}'
        ).strip()

        options[label] = patient["id"]

    return options


def render():

    st.title("Prescription Management")

    st.caption(
        "Record prescriptions, manage medication details "
        "and document human verification."
    )

    tab_new, tab_history, tab_review = st.tabs(
        [
            "New Prescription",
            "Prescription History",
            "Verification Review",
        ]
    )

    # ========================================================
    # NEW PRESCRIPTION
    # ========================================================

    with tab_new:

        st.subheader("Create New Prescription")

        patients = patient_options()

        if not patients:
            st.info("Register a patient before creating a prescription.")

        else:

            with st.form("new_prescription_form"):

                selected_patient = st.selectbox(
                    "Select Patient",
                    list(patients.keys()),
                )

                prescription_date = st.date_input(
                    "Prescription Date",
                    value=date.today(),
                    max_value=date.today(),
                    format="YYYY-MM-DD",
                )

                prescriber = st.text_input(
                    "Prescribing Clinician"
                )

                source = st.text_input(
                    "Prescription Source",
                    placeholder="e.g. Hospital, Clinic, Uploaded document",
                )

                original_text = st.text_area(
                    "Original Prescription Text",
                    placeholder="Enter the original prescription wording exactly as documented.",
                    height=120,
                )

                notes = st.text_area(
                    "Additional Notes",
                    height=80,
                )

                st.divider()

                st.markdown("#### Medication Details")

                medication_count = st.number_input(
                    "Number of medicines",
                    min_value=1,
                    max_value=10,
                    value=1,
                    step=1,
                )

                medications = []

                for i in range(int(medication_count)):

                    st.markdown(f"**Medicine {i + 1}**")

                    col1, col2 = st.columns(2)

                    with col1:

                        medicine_name = st.text_input(
                            "Medicine Name *",
                            key=f"medicine_name_{i}",
                        )

                        strength = st.text_input(
                            "Strength",
                            key=f"strength_{i}",
                            placeholder="e.g. 500 mg",
                        )

                        dosage = st.text_input(
                            "Dosage as prescribed",
                            key=f"dosage_{i}",
                            placeholder="Enter exactly as written",
                        )

                        frequency = st.text_input(
                            "Frequency",
                            key=f"frequency_{i}",
                            placeholder="e.g. As written on prescription",
                        )

                    with col2:

                        route = st.text_input(
                            "Route",
                            key=f"route_{i}",
                            placeholder="e.g. Oral",
                        )

                        duration = st.text_input(
                            "Duration",
                            key=f"duration_{i}",
                            placeholder="e.g. 5 days",
                        )

                        instructions = st.text_area(
                            "Additional Instructions",
                            key=f"instructions_{i}",
                            height=90,
                        )

                    medications.append({
                        "medicine_name": medicine_name.strip(),
                        "strength": strength.strip() or None,
                        "dosage": dosage.strip() or None,
                        "frequency": frequency.strip() or None,
                        "route": route.strip() or None,
                        "duration": duration.strip() or None,
                        "instructions": instructions.strip() or None,
                    })

                    if i < int(medication_count) - 1:
                        st.divider()

                submitted = st.form_submit_button(
                    "Save Prescription",
                    type="primary",
                    use_container_width=True,
                )

                if submitted:

                    missing_medicines = [
                        i + 1
                        for i, medicine in enumerate(medications)
                        if not medicine["medicine_name"]
                    ]

                    if missing_medicines:

                        st.error(
                            "Medicine name is required for medicine(s): "
                            + ", ".join(map(str, missing_medicines))
                        )

                    else:

                        try:

                            result = create_prescription(
                                patient_id=patients[selected_patient],
                                prescription_date=prescription_date.isoformat(),
                                prescriber=prescriber.strip() or None,
                                source=source.strip() or None,
                                original_text=original_text.strip() or None,
                                notes=notes.strip() or None,
                                medications=medications,
                            )

                            st.success(
                                "Prescription saved successfully."
                            )

                            st.write(
                                "**Prescription Reference:**"
                            )

                            st.code(result["prescription_id"])

                            st.write(
                                f'**Medicines recorded:** '
                                f'{len(result["medication_ids"])}'
                            )

                            st.info(
                                "Verification status: Unverified. "
                                "A human reviewer must check the "
                                "prescription before marking it verified."
                            )

                        except Exception as error:

                            st.error(
                                f"Unable to save prescription: {error}"
                            )

    # ========================================================
    # PRESCRIPTION HISTORY
    # ========================================================

    with tab_history:

        st.subheader("Patient Prescription History")

        patients = patient_options()

        if not patients:

            st.info("No patients registered yet.")

        else:

            selected_patient = st.selectbox(
                "Select Patient",
                list(patients.keys()),
                key="history_patient",
            )

            if st.button(
                "Load Prescription History",
                type="primary",
            ):

                try:

                    prescriptions = get_patient_prescriptions(
                        patients[selected_patient]
                    )

                    st.session_state["prescription_history"] = prescriptions

                    st.session_state["prescription_history_patient"] = (
                        patients[selected_patient]
                    )

                except Exception as error:

                    st.error(
                        f"Unable to load history: {error}"
                    )

            if (
                "prescription_history" in st.session_state
                and st.session_state.get("prescription_history_patient")
                == patients[selected_patient]
            ):

                prescriptions = st.session_state[
                    "prescription_history"
                ]

                if prescriptions:

                    st.caption(
                        f"{len(prescriptions)} prescription(s) found."
                    )

                    for prescription in prescriptions:

                        prescription_id = prescription["id"]

                        status = prescription.get(
                            "verification_status",
                            "Unverified",
                        )

                        with st.expander(
                            f'{prescription["prescription_date"]} '
                            f'| {status} '
                            f'| {prescription_id[:8]}'
                        ):

                            st.write(
                                f'**Prescriber:** '
                                f'{prescription.get("prescriber") or "Not recorded"}'
                            )

                            st.write(
                                f'**Source:** '
                                f'{prescription.get("source") or "Not recorded"}'
                            )

                            st.write(
                                f'**Original Text:** '
                                f'{prescription.get("original_text") or "Not recorded"}'
                            )

                            st.write(
                                f'**Notes:** '
                                f'{prescription.get("notes") or "None"}'
                            )

                            try:

                                details = get_prescription(
                                    prescription_id
                                )

                                medications = (
                                    details.get("medications", [])
                                    if details
                                    else []
                                )

                                if medications:

                                    st.markdown("**Recorded Medicines**")

                                    medication_data = []

                                    for medicine in medications:

                                        medication_data.append({
                                            "Medicine": medicine["medicine_name"],
                                            "Strength": medicine.get("strength"),
                                            "Dosage": medicine.get("dosage"),
                                            "Frequency": medicine.get("frequency"),
                                            "Route": medicine.get("route"),
                                            "Duration": medicine.get("duration"),
                                            "Status": medicine.get("status"),
                                        })

                                    st.dataframe(
                                        pd.DataFrame(medication_data),
                                        use_container_width=True,
                                        hide_index=True,
                                    )

                                else:

                                    st.info(
                                        "No medicines recorded."
                                    )

                            except Exception as error:

                                st.error(
                                    f"Unable to load medicine details: {error}"
                                )

                else:

                    st.info(
                        "No prescriptions found for this patient."
                    )

    # ========================================================
    # VERIFICATION REVIEW
    # ========================================================

    with tab_review:

        st.subheader("Prescription Verification")

        patients = patient_options()

        if not patients:

            st.info("No patients registered yet.")

        else:

            selected_patient = st.selectbox(
                "Select Patient for Review",
                list(patients.keys()),
                key="review_patient",
            )

            try:

                prescriptions = get_patient_prescriptions(
                    patients[selected_patient]
                )

                if not prescriptions:

                    st.info(
                        "This patient has no prescriptions to review."
                    )

                else:

                    prescription_options = {}

                    for prescription in prescriptions:

                        label = (
                            f'{prescription["prescription_date"]} | '
                            f'{prescription["verification_status"]} | '
                            f'{prescription["id"][:8]}'
                        )

                        prescription_options[label] = prescription["id"]

                    selected_prescription = st.selectbox(
                        "Select Prescription",
                        list(prescription_options.keys()),
                    )

                    prescription_id = prescription_options[
                        selected_prescription
                    ]

                    prescription = get_prescription(
                        prescription_id
                    )

                    if prescription:

                        st.markdown("**Prescription Details**")

                        st.write(
                            f'**Prescriber:** '
                            f'{prescription.get("prescriber") or "Not recorded"}'
                        )

                        st.write(
                            f'**Original Text:** '
                            f'{prescription.get("original_text") or "Not recorded"}'
                        )

                        st.write(
                            f'**Current Status:** '
                            f'{prescription["verification_status"]}'
                        )

                        st.divider()

                        with st.form("verification_form"):

                            new_status = st.selectbox(
                                "Verification Decision",
                                sorted(VALID_VERIFICATION_STATUSES),
                                index=sorted(
                                    VALID_VERIFICATION_STATUSES
                                ).index(
                                    prescription["verification_status"]
                                ),
                            )

                            reviewer = st.text_input(
                                "Reviewer Name *"
                            )

                            review_notes = st.text_area(
                                "Review Notes",
                                placeholder="Record what was checked and any outstanding issues.",
                            )

                            review_submitted = st.form_submit_button(
                                "Save Review Decision",
                                type="primary",
                                use_container_width=True,
                            )

                            if review_submitted:

                                if not reviewer.strip():

                                    st.error(
                                        "Reviewer name is required."
                                    )

                                elif (
                                    new_status == "Verified"
                                    and not review_notes.strip()
                                ):

                                    st.error(
                                        "Please document what was checked "
                                        "before marking this prescription verified."
                                    )

                                else:

                                    try:

                                        update_verification_status(
                                            prescription_id=prescription_id,
                                            status=new_status,
                                            user_name=reviewer.strip(),
                                            notes=review_notes.strip() or None,
                                        )

                                        st.success(
                                            "Verification decision recorded."
                                        )

                                        st.rerun()

                                    except Exception as error:

                                        st.error(
                                            f"Unable to save review: {error}"
                                        )

            except Exception as error:

                st.error(
                    f"Unable to load prescriptions: {error}"
                )
