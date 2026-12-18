
import pandas as pd
import streamlit as st

from datetime import date, datetime

from medifact.services.patients import get_all_patients

from medifact.services.medications import (
    get_patient_medications,
    get_medication,
    update_medication_status,
    record_medication_event,
    get_medication_events,
    get_patient_medication_events,
    VALID_MEDICATION_STATUSES,
    VALID_EVENT_STATUSES,
)


# ============================================================
# HELPERS
# ============================================================

def get_patient_options():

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


def medication_label(medication):

    return (
        f'{medication["medicine_name"]} '
        f'| {medication.get("strength") or "Strength not recorded"} '
        f'| {medication["id"][:8]}'
    )


# ============================================================
# MAIN PAGE
# ============================================================

def render():

    st.title("Medication Tracking")

    st.caption(
        "Monitor medication records and document medication-related events."
    )

    tab_list, tab_record, tab_history = st.tabs(
        [
            "Medication List",
            "Record Medication Event",
            "Event History",
        ]
    )

    # ========================================================
    # TAB 1: MEDICATION LIST
    # ========================================================

    with tab_list:

        st.subheader("Patient Medication Records")

        patients = get_patient_options()

        if not patients:

            st.info("Register a patient first.")

        else:

            selected_patient = st.selectbox(
                "Select Patient",
                list(patients.keys()),
                key="medication_list_patient",
            )

            if st.button(
                "Load Medications",
                type="primary",
                key="load_medications",
            ):

                try:

                    medications = get_patient_medications(
                        patients[selected_patient]
                    )

                    st.session_state["loaded_medications"] = medications

                    st.session_state["loaded_medications_patient"] = (
                        patients[selected_patient]
                    )

                except Exception as error:

                    st.error(f"Unable to load medications: {error}")

            if (
                st.session_state.get("loaded_medications_patient")
                == patients[selected_patient]
            ):

                medications = st.session_state.get(
                    "loaded_medications",
                    [],
                )

                if medications:

                    st.caption(
                        f"{len(medications)} medication record(s) found."
                    )

                    display_data = []

                    for medicine in medications:

                        display_data.append({
                            "Medicine": medicine["medicine_name"],
                            "Strength": medicine.get("strength"),
                            "Dosage": medicine.get("dosage"),
                            "Frequency": medicine.get("frequency"),
                            "Duration": medicine.get("duration"),
                            "Status": medicine.get("status"),
                            "Prescription Date": medicine.get(
                                "prescription_date"
                            ),
                            "Verification": medicine.get(
                                "verification_status"
                            ),
                        })

                    st.dataframe(
                        pd.DataFrame(display_data),
                        use_container_width=True,
                        hide_index=True,
                    )

                    st.divider()

                    st.markdown("#### Update Medication Status")

                    medication_options = {
                        medication_label(m): m["id"]
                        for m in medications
                    }

                    selected_medication = st.selectbox(
                        "Select Medication",
                        list(medication_options.keys()),
                        key="status_medication",
                    )

                    medication_id = medication_options[
                        selected_medication
                    ]

                    current_medication = get_medication(
                        medication_id
                    )

                    if current_medication:

                        current_status = current_medication["status"]

                        status_options = sorted(
                            VALID_MEDICATION_STATUSES
                        )

                        new_status = st.selectbox(
                            "New Status",
                            status_options,
                            index=status_options.index(current_status),
                            key="new_medication_status",
                        )

                        reviewer = st.text_input(
                            "Recorded By",
                            key="status_recorded_by",
                            placeholder="Staff member name",
                        )

                        status_notes = st.text_area(
                            "Status Change Notes",
                            key="status_notes",
                        )

                        if st.button(
                            "Update Medication Status",
                            type="primary",
                        ):

                            if not reviewer.strip():

                                st.error(
                                    "Please enter the staff member's name."
                                )

                            else:

                                try:

                                    update_medication_status(
                                        medication_id=medication_id,
                                        status=new_status,
                                        user_name=reviewer.strip(),
                                        notes=status_notes.strip() or None,
                                    )

                                    st.success(
                                        "Medication status updated."
                                    )

                                    st.session_state.pop(
                                        "loaded_medications",
                                        None,
                                    )

                                    st.rerun()

                                except Exception as error:

                                    st.error(
                                        f"Unable to update status: {error}"
                                    )

                else:

                    st.info(
                        "No medication records found for this patient."
                    )

    # ========================================================
    # TAB 2: RECORD MEDICATION EVENT
    # ========================================================

    with tab_record:

        st.subheader("Record Medication Event")

        patients = get_patient_options()

        if not patients:

            st.info("Register a patient first.")

        else:

            selected_patient = st.selectbox(
                "Select Patient",
                list(patients.keys()),
                key="event_patient",
            )

            try:

                medications = get_patient_medications(
                    patients[selected_patient]
                )

                if not medications:

                    st.info(
                        "This patient has no medication records."
                    )

                else:

                    medication_options = {
                        medication_label(m): m["id"]
                        for m in medications
                    }

                    with st.form("medication_event_form"):

                        selected_medication = st.selectbox(
                            "Select Medication",
                            list(medication_options.keys()),
                        )

                        event_date = st.date_input(
                            "Event Date",
                            value=date.today(),
                            max_value=date.today(),
                            format="YYYY-MM-DD",
                        )

                        event_time = st.time_input(
                            "Event Time",
                            value=datetime.now().time().replace(
                                second=0,
                                microsecond=0,
                            ),
                        )

                        event_status = st.selectbox(
                            "Documented Event",
                            sorted(VALID_EVENT_STATUSES),
                        )

                        recorded_by = st.text_input(
                            "Recorded By *",
                            placeholder="Staff member name",
                        )

                        event_notes = st.text_area(
                            "Event Notes",
                            placeholder="Additional observations or documentation.",
                        )

                        submitted = st.form_submit_button(
                            "Save Medication Event",
                            type="primary",
                            use_container_width=True,
                        )

                        if submitted:

                            if not recorded_by.strip():

                                st.error(
                                    "Staff member name is required."
                                )

                            else:

                                try:

                                    event_id = record_medication_event(
                                        medication_id=medication_options[
                                            selected_medication
                                        ],
                                        event_date=event_date.isoformat(),
                                        event_time=event_time.strftime(
                                            "%H:%M"
                                        ),
                                        status=event_status,
                                        notes=event_notes.strip() or None,
                                        user_name=recorded_by.strip(),
                                    )

                                    st.success(
                                        "Medication event recorded successfully."
                                    )

                                    st.write("Event Reference:")

                                    st.code(event_id)

                                    st.info(
                                        "This entry records the documented "
                                        "event. It does not independently "
                                        "confirm medication administration."
                                    )

                                except Exception as error:

                                    st.error(
                                        f"Unable to record event: {error}"
                                    )

            except Exception as error:

                st.error(
                    f"Unable to load medications: {error}"
                )

    # ========================================================
    # TAB 3: EVENT HISTORY
    # ========================================================

    with tab_history:

        st.subheader("Medication Event History")

        patients = get_patient_options()

        if not patients:

            st.info("No patients registered yet.")

        else:

            selected_patient = st.selectbox(
                "Select Patient",
                list(patients.keys()),
                key="event_history_patient",
            )

            if st.button(
                "Load Event History",
                type="primary",
            ):

                try:

                    events = get_patient_medication_events(
                        patients[selected_patient]
                    )

                    st.session_state["medication_events"] = events

                    st.session_state["medication_events_patient"] = (
                        patients[selected_patient]
                    )

                except Exception as error:

                    st.error(
                        f"Unable to load event history: {error}"
                    )

            if (
                st.session_state.get("medication_events_patient")
                == patients[selected_patient]
            ):

                events = st.session_state.get(
                    "medication_events",
                    [],
                )

                if events:

                    st.caption(
                        f"{len(events)} medication event(s) recorded."
                    )

                    event_data = []

                    for event in events:

                        event_data.append({
                            "Medicine": event.get("medicine_name"),
                            "Date": event.get("event_date"),
                            "Time": event.get("event_time"),
                            "Status": event.get("status"),
                            "Notes": event.get("notes"),
                        })

                    st.dataframe(
                        pd.DataFrame(event_data),
                        use_container_width=True,
                        hide_index=True,
                    )

                    st.divider()

                    st.markdown("#### Individual Medication History")

                    medication_options = {
                        medication_label(m): m["id"]
                        for m in get_patient_medications(
                            patients[selected_patient]
                        )
                    }

                    selected_medication = st.selectbox(
                        "Select Medication",
                        list(medication_options.keys()),
                        key="individual_event_history",
                    )

                    selected_events = get_medication_events(
                        medication_options[selected_medication]
                    )

                    if selected_events:

                        for event in selected_events:

                            with st.expander(
                                f'{event["event_date"]} '
                                f'| {event["status"]}'
                            ):

                                st.write(
                                    f'**Time:** '
                                    f'{event.get("event_time") or "Not recorded"}'
                                )

                                st.write(
                                    f'**Notes:** '
                                    f'{event.get("notes") or "None"}'
                                )

                                st.write(
                                    f'**Recorded At:** '
                                    f'{event.get("created_at") or "Unknown"}'
                                )

                    else:

                        st.info(
                            "No events recorded for this medication."
                        )

                else:

                    st.info(
                        "No medication events found for this patient."
                    )
