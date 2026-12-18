
import streamlit as st
from pages import medication_tracking, prescriptions
from medifact.db.database import initialize_database
from pages import dashboard, patients


# ============================================================
# MEDIFACT APPLICATION CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="MediFact | Healthcare Management",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

initialize_database()


# ============================================================
# THEME
# ============================================================

if "theme" not in st.session_state:
    st.session_state.theme = "Dark"

dark_mode = st.session_state.theme == "Dark"

if dark_mode:
    background = "#101827"
    sidebar = "#0B1220"
    surface = "#182437"
    text_color = "#F1F5F9"
    muted = "#9CAFC4"
    border = "#29384D"
    accent = "#38BDF8"
else:
    background = "#F4F7FB"
    sidebar = "#FFFFFF"
    surface = "#FFFFFF"
    text_color = "#172033"
    muted = "#64748B"
    border = "#E2E8F0"
    accent = "#0284C7"

st.markdown(
    f"""
    <style>
    .stApp {{
        background-color: {background};
        color: {text_color};
    }}

    [data-testid="stSidebar"] {{
        background-color: {sidebar};
        border-right: 1px solid {border};
    }}

    [data-testid="stSidebar"] * {{
        color: {text_color};
    }}

    h1, h2, h3 {{
        color: {text_color};
    }}

    p, label, .stMarkdown {{
        color: {text_color};
    }}

    div[data-testid="stMetric"] {{
        background-color: {surface};
        border: 1px solid {border};
        padding: 18px;
        border-radius: 12px;
    }}

    div[data-testid="stMetricLabel"] {{
        color: {muted};
    }}

    div[data-testid="stMetricValue"] {{
        color: {text_color};
    }}

    .medifact-subtitle {{
        color: {muted};
        font-size: 14px;
    }}

    .medifact-card {{
        background-color: {surface};
        border: 1px solid {border};
        border-radius: 12px;
        padding: 18px;
        margin-bottom: 12px;
    }}

    .stButton button {{
        border-radius: 8px;
    }}

    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.markdown("# 🏥 MediFact")
    st.caption("Healthcare Information Management")

    st.divider()

    st.markdown("### Navigation")

    page = st.radio(
        "Select module",
        [
            "Dashboard",
            "Patient Management",
        ],
        label_visibility="collapsed",
    )

    st.divider()

    st.markdown("### Appearance")

    selected_theme = st.selectbox(
        "Theme",
        ["Dark", "Light"],
        index=0 if dark_mode else 1,
    )

    if selected_theme != st.session_state.theme:
        st.session_state.theme = selected_theme
        st.rerun()

    st.divider()

    st.caption("MediFact Prototype")
    st.caption("Staff-facing demonstration system")




# ============================================================
# NATIVE STREAMLIT NAVIGATION
# ============================================================

navigation = st.navigation(
    [
        st.Page(
            dashboard.render,
            title="Dashboard",
            icon=":material/dashboard:",
            url_path="dashboard",
            default=True,
        ),
        st.Page(
            patients.render,
            title="Patient Management",
            icon=":material/group:",
            url_path="patients",
        ),
        st.Page(
            prescriptions.render,
            title="Prescription Management",
            icon=":material/receipt_long:",
            url_path="prescriptions",
        ),
        st.Page(
            medication_tracking.render,
            title="Medication Tracking",
            icon=":material/medication:",
            url_path="medication-tracking",
        ),
    ]
)

navigation.run()



# ============================================================
# DISCLAIMER
# ============================================================

st.divider()

st.caption(
    "MediFact is an AI-assisted healthcare information "
    "management prototype. It does not replace professional "
    "clinical judgment. Use synthetic data only."
)
