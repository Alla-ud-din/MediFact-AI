
import streamlit as st

from medifact.db.database import fetch_all


def get_count(table):
    allowed_tables = {
        "patients",
        "prescriptions",
        "medications",
        "dose_events",
        "history_events",
        "laboratory_reports",
        "laboratory_results",
        "safety_flags",
    }

    if table not in allowed_tables:
        raise ValueError("Invalid table name.")

    rows = fetch_all(f"SELECT COUNT(*) AS total FROM {table}")
    return rows[0]["total"]


def render():

    st.title("MediFact Dashboard")

    st.markdown(
        '<p class="medifact-subtitle">'
        'Healthcare information and patient records overview'
        '</p>',
        unsafe_allow_html=True,
    )

    st.write("")

    # --------------------------------------------------------
    # SUMMARY METRICS
    # --------------------------------------------------------

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Patients",
        get_count("patients"),
    )

    col2.metric(
        "Prescriptions",
        get_count("prescriptions"),
    )

    col3.metric(
        "Medications",
        get_count("medications"),
    )

    col4.metric(
        "Laboratory Reports",
        get_count("laboratory_reports"),
    )

    st.write("")

    col5, col6, col7, col8 = st.columns(4)

    col5.metric(
        "Medication Events",
        get_count("dose_events"),
    )

    col6.metric(
        "Medical History Events",
        get_count("history_events"),
    )

    open_flags = fetch_all(
        """
        SELECT COUNT(*) AS total
        FROM safety_flags
        WHERE status = 'Open'
        """
    )[0]["total"]

    col7.metric(
        "Open Safety Flags",
        open_flags,
    )

    col8.metric(
        "Laboratory Results",
        get_count("laboratory_results"),
    )

    st.divider()

    # --------------------------------------------------------
    # RECENT PATIENTS
    # --------------------------------------------------------

    st.subheader("Recently Registered Patients")

    recent_patients = fetch_all(
        """
        SELECT
            patient_code,
            first_name,
            last_name,
            phone,
            created_at
        FROM patients
        ORDER BY created_at DESC
        LIMIT 10
        """
    )

    if recent_patients:
        st.dataframe(
            recent_patients,
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info(
            "No patients registered yet. "
            "Use Patient Management to register your first patient."
        )

    st.divider()

    # --------------------------------------------------------
    # OPEN FLAGS
    # --------------------------------------------------------

    st.subheader("Outstanding Safety Reviews")

    flags = fetch_all(
        """
        SELECT
            sf.flag_type,
            sf.severity,
            sf.description,
            sf.status,
            p.patient_code,
            p.first_name,
            p.last_name
        FROM safety_flags sf
        JOIN patients p
            ON p.id = sf.patient_id
        WHERE sf.status = 'Open'
        ORDER BY sf.created_at DESC
        LIMIT 10
        """
    )

    if flags:
        st.dataframe(
            flags,
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.success("No open safety flags currently recorded.")

    st.caption(
        "Dashboard figures represent records stored in the local MediFact database."
    )
