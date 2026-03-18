import streamlit as st
import os

# ------------------------------------------------------------------
# app.py
# GovConView — Government Contracting Compliance Analytics
# FAR | DFARS | CAS Compliance and Rate Development Platform
# ------------------------------------------------------------------

DB_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    'data', 'govcon.db'
)

st.set_page_config(
    page_title="GovConView",
    page_icon="🏛",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.sidebar.markdown("## GovConView")
st.sidebar.markdown("Government Contracting Analytics")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Select Module",
    options=[
        "Home",
        "Module 1 - Indirect Rates",
        "Module 2 - Contract Portfolio",
        "Module 3 - Executive Compensation",
        "Module 4 - IR&D and B&P",
        "Module 5 - DCAA Readiness"
    ]
)

st.sidebar.markdown("---")
st.sidebar.caption(
    "Contractor XYZ  ·  FY2025\n\n"
    "FAR | DFARS | CAS Compliance Platform"
)


def run_module(filepath):
    code = open(filepath, encoding='utf-8').read()
    code = code.replace(
        r"DB_PATH = r'C:\Users\gtbru\GovCon\data\govcon.db'",
        f"DB_PATH = r'{DB_PATH}'"
    )
    exec(code, {'__file__': filepath})


if page == "Home":
    st.title("GovConView")
    st.subheader(
        "Government Contracting Compliance and "
        "Rate Analytics Platform"
    )
    st.markdown(
        "A portfolio project demonstrating expertise across "
        "FAR Part 31 cost allowability, CAS indirect rate "
        "structures, DCAA audit readiness, and False Claims "
        "Act compliance."
    )
    st.divider()

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### Module 1 - Indirect Rates")
        st.write(
            "Pool balance analysis, fringe/overhead/G&A rate "
            "calculation, TCI vs value-added G&A base comparison, "
            "rate build-up waterfall, and FCA exposure analysis."
        )
        st.markdown("### Module 3 - Executive Compensation")
        st.write(
            "Per-executive compensation tracking against NDAA "
            "statutory cap, unallowable excess sequestration, "
            "and monthly variance monitoring per FAR 31.205-6(p)."
        )
    with col2:
        st.markdown("### Module 2 - Contract Portfolio")
        st.write(
            "Contract portfolio by type (CPFF, T&M, FFP), "
            "ceiling and funding status, direct cost by contract, "
            "and billing risk flags by contract type."
        )
        st.markdown("### Module 4 - IR&D and B&P Monitor")
        st.write(
            "IR&D and B&P actual costs vs negotiated ceilings, "
            "ceiling variance tracking, project-level detail, "
            "and forward projection per FAR 31.205-18."
        )

    st.divider()
    tc1, tc2, tc3, tc4 = st.columns(4)
    tc1.info(
        "Data Layer\nSQLite, 10 tables\n"
        "42 GL accounts\n13 FAR citations")
    tc2.info(
        "Processing\nPython, pandas\n"
        "9-step CTE rate calc")
    tc3.info(
        "Visualization\nStreamlit, Plotly\n"
        "Interactive rates")
    tc4.info(
        "Compliance\nFAR Part 31\n"
        "CAS 401-420\nDCAA Standards")

elif page == "Module 1 - Indirect Rates":
    run_module(os.path.join(
        os.path.dirname(__file__),
        'modules', 'module1_rates', 'dashboard_rates.py'
    ))

elif page == "Module 2 - Contract Portfolio":
    run_module(os.path.join(
        os.path.dirname(__file__),
        'modules', 'module2_contracts', 'dashboard_contracts.py'
    ))

elif page == "Module 3 - Executive Compensation":
    run_module(os.path.join(
        os.path.dirname(__file__),
        'modules', 'module3_execcomp', 'dashboard_execcomp.py'
    ))

elif page == "Module 4 - IR&D and B&P":
    run_module(os.path.join(
        os.path.dirname(__file__),
        'modules', 'module4_ird_bp', 'dashboard_ird_bp.py'
    ))

elif page == "Module 5 - DCAA Readiness":
    run_module(os.path.join(
        os.path.dirname(__file__),
        'modules', 'module5_dcaa', 'dashboard_dcaa.py'
    ))