
import re
from datetime import date

import pandas as pd
import streamlit as st

from medifact.services.patients import (
    create_patient,
    get_all_patients,
    get_patient,
    get_patient_by_code,
    search_patients,
    update_patient,
)


# ============================================================
# VALIDATION HELPERS
# ============================================================

MIN_DATE = date(1900, 1, 1)


def is_valid_email(email):
    """Basic email format validation."""
    if not email:
        return True

    pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    return bool(re.match(pattern, email))


def parse_existing_date(value):
    """Convert an existing ISO date string to a date object."""
    if not value:
        return None

    try:
        return date.fromisoformat(str(value))
    except (ValueError, TypeError):
        return None


def optional_value(value):
    """Convert empty strings into None."""
    return value.strip() or None


# ============================================================
# MAIN PAGE
# ============================================================

def render():

    st.title("Patient Management")

    st.caption(
        "Register, search, view and update patient records."
    )

    tab_register, tab_search, tab_update = st.tabs(
        [
            "Register Patient",
            "Search Patients",
            "Update Patient",
        ]
    )

    # ========================================================
    # REGISTER PATIENT
    # ========================================================

    with tab_register:

        st.subheader("New Patient Registration")

        with st.form("register_patient_form"):

            col1, col2 = st.columns(2)

            with col1:

                first_name = st.text_input("First Name *")

                last_name = st.text_input("Last Name")

                date_of_birth = st.date_input(
                    "Date of Birth",
                    value=None,
                    min_value=MIN_DATE,
                    max_value=date.today(),
                    format="YYYY-MM-DD",
                )

                sex = st.selectbox(
                    "Sex",
                    [
                        "Not documented",
                        "Male",
                        "Female",
                        "Other",
                    ],
                )

                phone = st.text_input("Phone Number")

            with col2:

                email = st.text_input("Email")

                blood_group = st.selectbox(
                    "Blood Group",
                    [
                        "Not documented",
                        "A+",
                        "A-",
                        "B+",
                        "B-",
                        "AB+",
                        "AB-",
                        "O+",
                        "O-",
                    ],
                )

                address = st.text_area(
                    "Address",
                    height=90,
                )

            allergies = st.text_area(
                "Allergies",
                placeholder="Enter documented allergies or Not documented.",
            )

            chronic_conditions = st.text_area(
                "Chronic Conditions",
                placeholder="Enter documented conditions or Not documented.",
            )

            notes = st.text_area("Additional Notes")

            submitted = st.form_submit_button(
                "Register Patient",
                type="primary",
                use_container_width=True,
            )

            if submitted:

                if not first_name.strip():

                    st.error("First name is required.")

                elif not is_valid_email(email.strip()):

                    st.error("Please enter a valid email address.")

                else:

                    try:

                        patient_id = create_patient(
                            first_name=first_name.strip(),
                            last_name=optional_value(last_name),

                            date_of_birth=(
                                date_of_birth.isoformat()
                                if date_of_birth
                                else None
                            ),

                            sex=(
                                None
                                if sex == "Not documented"
                                else sex
                            ),

                            phone=optional_value(phone),
                            email=optional_value(email),
                            address=optional_value(address),

                            blood_group=(
                                None
                                if blood_group == "Not documented"
                                else blood_group
                            ),

                            allergies=optional_value(allergies),

                            chronic_conditions=optional_value(
                                chronic_conditions
                            ),

                            notes=optional_value(notes),
                        )

                        patient = get_patient(patient_id)

                        st.success(
                            "Patient registered successfully."
                        )

                        st.markdown("**MediFact Patient Reference**")

                        st.code(patient["patient_code"])

                        st.info(
                            "Save this patient reference for future "
                            "record retrieval."
                        )

                    except Exception as error:

                        st.error(
                            f"Registration failed: {error}"
                        )

    # ========================================================
    # SEARCH PATIENTS
    # ========================================================

    with tab_search:

        st.subheader("Patient Directory")

        query = st.text_input(
            "Search by patient name, ID, phone or email",
            key="patient_search",
        )

        try:

            if query.strip():
                results = search_patients(query)
            else:
                results = get_all_patients()

            st.caption(
                f"{len(results)} patient records displayed"
            )

            if results:

                display_data = []

                for patient in results:

                    display_data.append({
                        "Patient ID": patient["patient_code"],
                        "First Name": patient["first_name"],
                        "Last Name": patient["last_name"],
                        "Phone": patient["phone"] or "Not recorded",
                        "Blood Group": (
                            patient["blood_group"] or "Not recorded"
                        ),
                    })

                st.dataframe(
                    pd.DataFrame(display_data),
                    use_container_width=True,
                    hide_index=True,
                )

                selected_code = st.selectbox(
                    "View patient details",
                    options=[
                        patient["patient_code"]
                        for patient in results
                    ],
                    key="view_patient_code",
                )

                if st.button(
                    "View Selected Patient",
                    key="view_selected_patient",
                ):

                    patient = get_patient_by_code(selected_code)

                    if patient:

                        st.divider()

                        st.subheader("Patient Record")

                        details = {
                            "Patient ID": patient["patient_code"],
                            "First Name": patient["first_name"],
                            "Last Name": patient["last_name"],
                            "Date of Birth": patient["date_of_birth"],
                            "Sex": patient["sex"],
                            "Phone": patient["phone"],
                            "Email": patient["email"],
                            "Blood Group": patient["blood_group"],
                            "Allergies": patient["allergies"],
                            "Chronic Conditions": (
                                patient["chronic_conditions"]
                            ),
                            "Address": patient["address"],
                            "Notes": patient["notes"],
                        }

                        for label, value in details.items():

                            st.write(
                                f"**{label}:** "
                                f"{value or 'Not documented'}"
                            )

            else:

                st.info("No matching patient records found.")

        except Exception as error:

            st.error(
                f"Unable to retrieve patient records: {error}"
            )

    # ========================================================
    # UPDATE PATIENT
    # ========================================================

    with tab_update:

        st.subheader("Update Patient Information")

        try:

            all_patients = get_all_patients()

            if not all_patients:

                st.info(
                    "Register a patient before updating records."
                )

            else:

                patient_codes = [
                    patient["patient_code"]
                    for patient in all_patients
                ]

                selected_code = st.selectbox(
                    "Select Patient",
                    patient_codes,
                    key="update_patient_code",
                )

                patient = get_patient_by_code(selected_code)

                if patient:

                    existing_dob = patient["date_of_birth"]

                    parsed_dob = parse_existing_date(existing_dob)

                    if existing_dob and parsed_dob is None:

                        st.warning(
                            "The existing date of birth is not in a "
                            "valid ISO date format. Please select a "
                            "replacement date if it needs correction."
                        )

                    sex_options = [
                        "Not documented",
                        "Male",
                        "Female",
                        "Other",
                    ]

                    current_sex = patient["sex"] or "Not documented"

                    if current_sex not in sex_options:
                        sex_options.append(current_sex)

                    blood_options = [
                        "Not documented",
                        "A+",
                        "A-",
                        "B+",
                        "B-",
                        "AB+",
                        "AB-",
                        "O+",
                        "O-",
                    ]

                    current_blood = (
                        patient["blood_group"] or "Not documented"
                    )

                    if current_blood not in blood_options:
                        blood_options.append(current_blood)

                    with st.form("update_patient_form"):

                        col1, col2 = st.columns(2)

                        with col1:

                            first_name = st.text_input(
                                "First Name *",
                                value=patient["first_name"] or "",
                            )

                            last_name = st.text_input(
                                "Last Name",
                                value=patient["last_name"] or "",
                            )

                            phone = st.text_input(
                                "Phone",
                                value=patient["phone"] or "",
                            )

                            email = st.text_input(
                                "Email",
                                value=patient["email"] or "",
                            )

                        with col2:

                            date_of_birth = st.date_input(
                                "Date of Birth",
                                value=parsed_dob,
                                min_value=MIN_DATE,
                                max_value=date.today(),
                                format="YYYY-MM-DD",
                            )

                            sex = st.selectbox(
                                "Sex",
                                sex_options,
                                index=sex_options.index(current_sex),
                            )

                            blood_group = st.selectbox(
                                "Blood Group",
                                blood_options,
                                index=blood_options.index(current_blood),
                            )

                            address = st.text_area(
                                "Address",
                                value=patient["address"] or "",
                            )

                        clear_dob = False

                        if existing_dob:

                            clear_dob = st.checkbox(
                                "Clear existing date of birth"
                            )

                        allergies = st.text_area(
                            "Allergies",
                            value=patient["allergies"] or "",
                        )

                        chronic_conditions = st.text_area(
                            "Chronic Conditions",
                            value=patient["chronic_conditions"] or "",
                        )

                        notes = st.text_area(
                            "Notes",
                            value=patient["notes"] or "",
                        )

                        save = st.form_submit_button(
                            "Save Changes",
                            type="primary",
                            use_container_width=True,
                        )

                        if save:

                            if not first_name.strip():

                                st.error(
                                    "First name is required."
                                )

                            elif not is_valid_email(email.strip()):

                                st.error(
                                    "Please enter a valid email address."
                                )

                            else:

                                try:

                                    if clear_dob:

                                        final_dob = None

                                    elif date_of_birth:

                                        final_dob = (
                                            date_of_birth.isoformat()
                                        )

                                    else:

                                        # Preserve an existing value if
                                        # it was not explicitly cleared.
                                        final_dob = existing_dob

                                    update_patient(
                                        patient["id"],
                                        {
                                            "first_name": first_name.strip(),

                                            "last_name": optional_value(
                                                last_name
                                            ),

                                            "phone": optional_value(phone),

                                            "email": optional_value(email),

                                            "date_of_birth": final_dob,

                                            "sex": (
                                                None
                                                if sex == "Not documented"
                                                else sex
                                            ),

                                            "blood_group": (
                                                None
                                                if blood_group == "Not documented"
                                                else blood_group
                                            ),

                                            "address": optional_value(
                                                address
                                            ),

                                            "allergies": optional_value(
                                                allergies
                                            ),

                                            "chronic_conditions": (
                                                optional_value(
                                                    chronic_conditions
                                                )
                                            ),

                                            "notes": optional_value(notes),
                                        },
                                    )

                                    st.success(
                                        "Patient record updated successfully."
                                    )

                                    st.rerun()

                                except Exception as error:

                                    st.error(
                                        f"Update failed: {error}"
                                    )

        except Exception as error:

            st.error(
                f"Unable to load patient records: {error}"
            )
