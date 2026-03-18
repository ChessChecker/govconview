import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import date

# ------------------------------------------------------------------
# dashboard_dcaa.py
# GovConView Module 5 — DCAA Audit Readiness Tracker
# Tracks audit types, findings, readiness assessments,
# and compliance action items
# FAR Reference: FAR 42.101, FAR 52.215-2
# DCAA Contract Audit Manual (CAM)
# ------------------------------------------------------------------

DB_PATH = r'C:\Users\gtbru\GovCon\data\govcon.db'

# ------------------------------------------------------------------
# DCAA AUDIT TYPES AND READINESS DATA
# Structured reference data — mirrors what DCAA actually audits
# ------------------------------------------------------------------

audit_areas = [
    {
        'audit_type':       'Incurred Cost Submission (ICS)',
        'far_reference':    'FAR 52.215-2, FAR 42.703-2',
        'frequency':        'Annual',
        'due_date':         '2026-06-30',
        'status':           'In Preparation',
        'risk_level':       'High',
        'description':      'Annual submission of actual indirect '
                           'costs for the fiscal year. Must be '
                           'submitted within 6 months of fiscal '
                           'year end. DCAA audits to verify pool '
                           'balances, allocation bases, and '
                           'unallowable cost exclusions.',
        'readiness_pct':    65,
        'open_items':       3,
        'action_required':  'Complete pool reconciliation, verify '
                           'unallowable cost segregation, prepare '
                           'Schedule of Direct Costs by contract.'
    },
    {
        'audit_type':       'Forward Pricing Rate Agreement (FPRA)',
        'far_reference':    'FAR 15.407-3, FAR 42.1701',
        'frequency':        'Annual negotiation',
        'due_date':         '2026-03-31',
        'status':           'Rate Negotiation Pending',
        'risk_level':       'High',
        'description':      'Negotiation of prospective indirect '
                           'rates used in contract proposals. '
                           'DCAA audits proposed rates against '
                           'historical actuals and trend analysis. '
                           'CAS 401 consistency between estimating '
                           'and actual practices is scrutinized.',
        'readiness_pct':    80,
        'open_items':       1,
        'action_required':  'Prepare rate trend analysis supporting '
                           'value-added G&A base. Document CAS 401 '
                           'consistency between proposed and actual '
                           'rate structure.'
    },
    {
        'audit_type':       'Floor Check — Labor',
        'far_reference':    'FAR 52.215-2, DCAA CAM 5-1100',
        'frequency':        'Unannounced',
        'due_date':         'Unannounced',
        'status':           'No Active Floor Check',
        'risk_level':       'Medium',
        'description':      'Unannounced DCAA visits to verify '
                           'that employees charging to government '
                           'contracts are physically present and '
                           'performing the work. Auditors '
                           'interview employees and verify '
                           'timekeeping records on the spot.',
        'readiness_pct':    90,
        'open_items':       0,
        'action_required':  'Maintain current timekeeping training. '
                           'Ensure all employees can explain their '
                           'charge codes. No corrective action needed.'
    },
    {
        'audit_type':       'Timekeeping System Audit',
        'far_reference':    'FAR 52.215-2, CAS 401',
        'frequency':        'Periodic',
        'due_date':         '2026-09-30',
        'status':           'Scheduled',
        'risk_level':       'Medium',
        'description':      'DCAA review of timekeeping system '
                           'controls — whether employees record '
                           'time daily, whether supervisors review '
                           'and approve, whether corrections are '
                           'documented. CAS 401 consistency between '
                           'timekeeping and billing is verified.',
        'readiness_pct':    85,
        'open_items':       1,
        'action_required':  'Document timekeeping policy and '
                           'supervisor approval procedures. '
                           'Verify system audit trail for '
                           'timesheet corrections.'
    },
    {
        'audit_type':       'RADV — Executive Compensation',
        'far_reference':    'FAR 31.205-6(p), FAR 42.709',
        'frequency':        'Annual',
        'due_date':         '2026-04-15',
        'status':           'Action Required',
        'risk_level':       'High',
        'description':      'DCAA review of senior executive '
                           'compensation against NDAA statutory '
                           'cap. Auditors verify per-person '
                           'application, comp elements included, '
                           'and sequestration of excess. '
                           'Reasonableness testing against '
                           'compensation surveys.',
        'readiness_pct':    70,
        'open_items':       2,
        'action_required':  'Document compensation survey '
                           'benchmarking for Michael Torres. '
                           'Prepare per-executive tracking '
                           'schedule showing cap application. '
                           'Verify $2,020,000 excess is fully '
                           'sequestered in unallowable account.'
    },
    {
        'audit_type':       'Unallowable Cost Review',
        'far_reference':    'FAR 31.201-6, CAS 405, FAR 42.709',
        'frequency':        'Annual',
        'due_date':         '2026-06-30',
        'status':           'Action Required',
        'risk_level':       'High',
        'description':      'DCAA review of accounting system '
                           'controls for identifying and '
                           'segregating unallowable costs. '
                           'Auditors trace unallowable cost '
                           'categories to GL accounts and verify '
                           'they are excluded from all billings. '
                           'FAR 42.709 penalty provisions apply '
                           'to expressly unallowable costs.',
        'readiness_pct':    75,
        'open_items':       2,
        'action_required':  'Prepare unallowable cost register '
                           'mapping each FAR 31.205 category to '
                           'GL account. Document Broadmoor Resort '
                           'reversal and recode. Verify lobbying '
                           'and personal legal fees are in '
                           'separate unallowable accounts.'
    },
    {
        'audit_type':       'IR&D and B&P Audit',
        'far_reference':    'FAR 31.205-18, CAS 420, '
                           'DFARS 231.205-18',
        'frequency':        'Annual',
        'due_date':         '2026-06-30',
        'status':           'Action Required',
        'risk_level':       'High',
        'description':      'DCAA review of IR&D and B&P cost '
                           'pools against negotiated ceilings. '
                           'For IR&D, DFARS 231.205-18 requires '
                           'documentation of DoD relevance for '
                           'each project. Auditors verify separate '
                           'pools, separate ceilings, and that '
                           'overruns are sequestered.',
        'readiness_pct':    60,
        'open_items':       3,
        'action_required':  'Document DoD relevance for all IR&D '
                           'projects per DFARS 231.205-18. '
                           'Prepare project-level cost detail. '
                           'Verify $700K ceiling overrun is '
                           'in UA-007, not in billable pool. '
                           'Prepare ceiling overrun explanation '
                           'for ACO notification.'
    },
    {
        'audit_type':       'Billing System Review',
        'far_reference':    'FAR 52.215-2, FAR 32.906',
        'frequency':        'Periodic',
        'due_date':         '2026-12-31',
        'status':           'Planned',
        'risk_level':       'Medium',
        'description':      'DCAA review of billing system '
                           'controls — whether provisional rates '
                           'used in billings are current, whether '
                           'unallowable costs are excluded, and '
                           'whether billing calculations are '
                           'mathematically correct.',
        'readiness_pct':    88,
        'open_items':       1,
        'action_required':  'Update provisional rates in billing '
                           'system to reflect current FY2025 '
                           'actuals. Document rate calculation '
                           'methodology.'
    },
]

audit_df = pd.DataFrame(audit_areas)

# ------------------------------------------------------------------
# PAGE CONFIG
# ------------------------------------------------------------------

st.set_page_config(
    page_title="GovConView - DCAA Readiness",
    page_icon="🏛",
    layout="wide"
)

st.title("GovConView - Module 5: DCAA Audit Readiness Tracker")
st.caption(
    "Contractor XYZ  ·  Fiscal Year 2025  ·  "
    "FAR 42.101  ·  FAR 52.215-2  ·  DCAA CAM"
)

# ------------------------------------------------------------------
# KEY METRICS
# ------------------------------------------------------------------

st.subheader("Audit Readiness Summary")

high_risk     = (audit_df['risk_level'] == 'High').sum()
action_req    = (audit_df['status'] == 'Action Required').sum()
total_open    = audit_df['open_items'].sum()
avg_readiness = round(audit_df['readiness_pct'].mean(), 1)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Audit Areas Tracked",   f"{len(audit_df)}")
c2.metric("High Risk Areas",
          f"{high_risk}",
          delta_color="inverse")
c3.metric("Action Required",
          f"{action_req}",
          delta_color="inverse")
c4.metric("Total Open Items",
          f"{total_open}",
          delta_color="inverse")
c5.metric("Avg Readiness Score",
          f"{avg_readiness}%",
          delta="Target: 90%",
          delta_color="inverse" if avg_readiness < 90
                      else "normal")

st.divider()

# ------------------------------------------------------------------
# ROW 2 - READINESS BY AREA + RISK DISTRIBUTION
# ------------------------------------------------------------------

col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Readiness Score by Audit Area")

    readiness_sorted = audit_df.sort_values(
        'readiness_pct', ascending=True)

    colors = readiness_sorted['readiness_pct'].apply(
        lambda x: '#E24B4A' if x < 70
                  else '#EF9F27' if x < 85
                  else '#1A7A6E'
    ).tolist()

    fig_readiness = go.Figure(go.Bar(
        x=readiness_sorted['readiness_pct'],
        y=readiness_sorted['audit_type'],
        orientation='h',
        marker_color=colors,
        text=readiness_sorted['readiness_pct'].apply(
            lambda x: f'{x}%'),
        textposition='outside'
    ))
    fig_readiness.add_vline(
        x=90,
        line_dash='dash',
        line_color='#1A7A6E',
        annotation_text='Target 90%',
        annotation_position='top'
    )
    fig_readiness.add_vline(
        x=75,
        line_dash='dot',
        line_color='#EF9F27',
        annotation_text='Minimum 75%',
        annotation_position='bottom'
    )
    fig_readiness.update_layout(
        height=400,
        margin=dict(l=10, r=10, t=10, b=10),
        xaxis=dict(range=[0, 115], title='Readiness Score (%)'),
        showlegend=False
    )
    st.plotly_chart(fig_readiness, width='stretch')

with col_right:
    st.subheader("Risk Distribution and Status")

    risk_summary = (
        audit_df.groupby(['risk_level', 'status'])
        .size()
        .reset_index(name='count')
    )

    fig_risk = px.bar(
        risk_summary,
        x='risk_level',
        y='count',
        color='status',
        color_discrete_map={
            'Action Required':          '#E24B4A',
            'In Preparation':           '#EF9F27',
            'Rate Negotiation Pending': '#BA7517',
            'Scheduled':                '#378ADD',
            'Planned':                  '#B5D4F4',
            'No Active Floor Check':    '#1A7A6E'
        },
        labels={
            'risk_level': 'Risk Level',
            'count':      'Audit Areas',
            'status':     'Status'
        },
        barmode='stack',
        text='count'
    )
    fig_risk.update_traces(textposition='inside')
    fig_risk.update_layout(
        height=400,
        margin=dict(l=10, r=10, t=10, b=10),
        legend=dict(orientation='h', y=1.15,
                   font=dict(size=10))
    )
    st.plotly_chart(fig_risk, width='stretch')

st.divider()

# ------------------------------------------------------------------
# ROW 3 - AUDIT AREA CARDS
# ------------------------------------------------------------------

st.subheader("Audit Area Detail")

sidebar_filter = st.selectbox(
    "Filter by risk level",
    options=['All', 'High', 'Medium', 'Low']
)

filtered_audits = (
    audit_df if sidebar_filter == 'All'
    else audit_df[audit_df['risk_level'] == sidebar_filter]
)

for _, row in filtered_audits.iterrows():
    color = (
        'error'   if row['risk_level'] == 'High'
        else 'warning' if row['risk_level'] == 'Medium'
        else 'success'
    )

    with st.expander(
        f"{row['risk_level']} Risk  |  "
        f"{row['audit_type']}  |  "
        f"Readiness: {row['readiness_pct']}%  |  "
        f"Status: {row['status']}"
    ):
        col_a, col_b = st.columns([2, 1])

        with col_a:
            st.markdown("**Description**")
            st.write(row['description'])

            if row['open_items'] > 0:
                st.markdown("**Required Action**")
                st.warning(row['action_required'])
            else:
                st.success("No open items — audit ready.")

        with col_b:
            st.markdown("**Audit Details**")
            st.markdown(f"**FAR/CAS:** `{row['far_reference']}`")
            st.markdown(f"**Frequency:** {row['frequency']}")
            st.markdown(f"**Due Date:** {row['due_date']}")
            st.markdown(
                f"**Open Items:** {row['open_items']}")

            readiness = row['readiness_pct']
            st.progress(readiness / 100)
            st.caption(f"Readiness: {readiness}%")

st.divider()

# ------------------------------------------------------------------
# ROW 4 - ACTION ITEMS TABLE
# ------------------------------------------------------------------

st.subheader("Open Action Items — Prioritized by Risk")

action_items = audit_df[audit_df['open_items'] > 0][[
    'audit_type', 'risk_level', 'due_date',
    'open_items', 'action_required', 'far_reference'
]].sort_values(
    'risk_level',
    key=lambda x: x.map(
        {'High': 0, 'Medium': 1, 'Low': 2})
).rename(columns={
    'audit_type':     'Audit Area',
    'risk_level':     'Risk',
    'due_date':       'Due Date',
    'open_items':     'Open Items',
    'action_required':'Action Required',
    'far_reference':  'FAR Reference'
})

st.dataframe(action_items, hide_index=True, width='stretch')

st.divider()

# ------------------------------------------------------------------
# ROW 5 - DCAA AUDIT RIGHTS REFERENCE
# ------------------------------------------------------------------

st.subheader("DCAA Audit Rights Reference")
st.caption(
    "FAR 52.215-2 — Audit and Records clause "
    "included in all cost-reimbursable contracts"
)

r1, r2, r3, r4 = st.columns(4)

with r1:
    st.markdown("**Incurred Cost**")
    st.write(
        "Full audit rights on all costs charged to "
        "cost-type contracts. Access to books, records, "
        "documents, and supporting data."
    )

with r2:
    st.markdown("**Forward Pricing**")
    st.write(
        "DCAA reviews proposed rates and cost estimates "
        "before contract award. CAS 401 consistency "
        "between estimating and actual practices required."
    )

with r3:
    st.markdown("**Labor Floor Checks**")
    st.write(
        "Unannounced visits to verify employees charging "
        "to contracts are present and performing the work. "
        "No advance notice required under FAR 52.215-2."
    )

with r4:
    st.markdown("**Penalty Provisions**")
    st.write(
        "FAR 42.709: 15% penalty on expressly unallowable "
        "costs included in a proposal or billing. Applies "
        "in addition to repayment of the unallowable amount."
    )