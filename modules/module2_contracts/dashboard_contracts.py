import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# ------------------------------------------------------------------
# dashboard_contracts.py
# GovConView Module 2 — Contract Portfolio Dashboard
# Displays contract portfolio by type, funding status,
# direct cost analysis, and billing risk by contract type
# FAR Reference: FAR Part 16 (contract types)
# FAR 52.215-2 (audit and records clause)
# ------------------------------------------------------------------

DB_PATH = r'C:\Users\gtbru\GovCon\data\govcon.db'

@st.cache_data
def load_contracts():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql('''
        SELECT
            c.contract_id,
            c.contract_number,
            c.contract_name,
            c.contract_type,
            c.agency,
            c.ceiling_amount,
            c.funded_amount,
            c.direct_labor_budget,
            c.status,
            c.dcaa_audit_flag,
            c.large_subk_flag,
            ROUND(c.funded_amount / c.ceiling_amount * 100, 1)
                AS funding_pct
        FROM contracts c
        ORDER BY c.ceiling_amount DESC
    ''', conn)
    conn.close()
    return df

@st.cache_data
def load_direct_costs_by_contract():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql('''
        SELECT
            c.contract_id,
            c.contract_name,
            c.contract_type,
            co.cost_element,
            SUM(t.amount) AS total_amount
        FROM transactions t
        JOIN chart_of_accounts co ON t.account_id = co.account_id
        JOIN contracts c          ON t.contract_id = c.contract_id
        WHERE co.cost_type = 'DIRECT'
        GROUP BY c.contract_id, c.contract_name,
                 c.contract_type, co.cost_element
        ORDER BY total_amount DESC
    ''', conn)
    conn.close()
    return df

@st.cache_data
def load_billing_risk():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql('''
        SELECT
            c.contract_type,
            COUNT(c.contract_id)    AS contract_count,
            SUM(c.ceiling_amount)   AS total_ceiling,
            SUM(c.funded_amount)    AS total_funded,
            SUM(c.dcaa_audit_flag)  AS under_audit
        FROM contracts c
        GROUP BY c.contract_type
        ORDER BY total_ceiling DESC
    ''', conn)
    conn.close()
    return df

# ------------------------------------------------------------------
# PAGE CONFIG
# ------------------------------------------------------------------

st.set_page_config(
    page_title="GovConView - Contracts",
    page_icon="🏛",
    layout="wide"
)

st.title("GovConView - Module 2: Contract Portfolio")
st.caption(
    "Contractor XYZ  ·  Fiscal Year 2025  ·  "
    "FAR Part 16 | FAR 52.215-2"
)

# ------------------------------------------------------------------
# LOAD DATA
# ------------------------------------------------------------------

contracts     = load_contracts()
direct_costs  = load_direct_costs_by_contract()
billing_risk  = load_billing_risk()

# ------------------------------------------------------------------
# ROW 1 - KEY METRICS
# ------------------------------------------------------------------

st.subheader("Contract Portfolio Summary")

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Active Contracts",
          f"{len(contracts)}")
c2.metric("Total Ceiling",
          f"${contracts['ceiling_amount'].sum():,.0f}")
c3.metric("Total Funded",
          f"${contracts['funded_amount'].sum():,.0f}")
c4.metric("Under DCAA Audit",
          f"{contracts['dcaa_audit_flag'].sum()}")
c5.metric("Large SubK Contracts",
          f"{contracts['large_subk_flag'].sum()}",
          help="Affects G&A base — value-added may apply")

st.divider()

# ------------------------------------------------------------------
# ROW 2 - CONTRACT TYPE BREAKDOWN + FUNDING STATUS
# ------------------------------------------------------------------

col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Portfolio by Contract Type")

    type_colors = {
        'CPFF': '#E24B4A',
        'TM':   '#EF9F27',
        'FFP':  '#1A7A6E',
        'IDIQ': '#534AB7'
    }

    risk_labels = {
        'CPFF': 'CPFF — Highest cost accounting risk',
        'TM':   'T&M — Medium risk',
        'FFP':  'FFP — Lowest risk',
        'IDIQ': 'IDIQ — Risk depends on task order type'
    }

    fig_type = px.pie(
        contracts,
        values='ceiling_amount',
        names='contract_type',
        color='contract_type',
        color_discrete_map=type_colors,
        hole=0.4
    )
    fig_type.update_traces(
        textinfo='label+percent',
        hovertemplate='%{label}<br>$%{value:,.0f}<extra></extra>'
    )
    fig_type.update_layout(
        height=340,
        margin=dict(l=10, r=10, t=10, b=10),
        legend=dict(orientation='h', y=-0.2)
    )
    st.plotly_chart(fig_type, width='stretch')

    st.caption(
        "CPFF contracts require full cost accounting compliance. "
        "FFP contracts have minimal cost accounting obligations. "
        "T&M requires labor hour verification and materials at cost."
    )

with col_right:
    st.subheader("Funding Status by Contract")

    fig_funding = go.Figure()
    fig_funding.add_trace(go.Bar(
        name='Ceiling',
        x=contracts['contract_name'],
        y=contracts['ceiling_amount'],
        marker_color='#B5D4F4',
        text=contracts['ceiling_amount'].apply(
            lambda x: f'${x/1e6:.1f}M'),
        textposition='outside'
    ))
    fig_funding.add_trace(go.Bar(
        name='Funded',
        x=contracts['contract_name'],
        y=contracts['funded_amount'],
        marker_color='#1A7A6E',
        text=contracts['funded_amount'].apply(
            lambda x: f'${x/1e6:.1f}M'),
        textposition='outside'
    ))
    fig_funding.update_layout(
        barmode='group',
        height=340,
        margin=dict(l=10, r=10, t=10, b=10),
        legend=dict(orientation='h', y=1.1),
        yaxis_title='Amount ($)',
        xaxis_tickangle=-20
    )
    st.plotly_chart(fig_funding, width='stretch')

st.divider()

# ------------------------------------------------------------------
# ROW 3 - DIRECT COSTS BY CONTRACT + BILLING RISK TABLE
# ------------------------------------------------------------------

col_left2, col_right2 = st.columns(2)

with col_left2:
    st.subheader("Direct Costs by Contract and Element")

    if not direct_costs.empty:
        fig_direct = px.bar(
            direct_costs,
            x='contract_name',
            y='total_amount',
            color='cost_element',
            color_discrete_map={
                'LABOR':    '#1A7A6E',
                'SUBK':     '#534AB7',
                'MATERIAL': '#BA7517',
                'ODC':      '#378ADD'
            },
            labels={
                'total_amount':   'Direct Cost ($)',
                'contract_name':  'Contract',
                'cost_element':   'Cost Element'
            },
            text=direct_costs['total_amount'].apply(
                lambda x: f'${x/1e6:.1f}M'
                if x >= 1e6 else f'${x:,.0f}')
        )
        fig_direct.update_traces(textposition='outside')
        fig_direct.update_layout(
            height=340,
            margin=dict(l=10, r=10, t=10, b=10),
            legend=dict(orientation='h', y=1.1),
            xaxis_tickangle=-20
        )
        st.plotly_chart(fig_direct, width='stretch')
    else:
        st.info("No direct cost transactions found.")

with col_right2:
    st.subheader("Billing Risk by Contract Type")

    risk_df = billing_risk.copy()
    risk_df['risk_level'] = risk_df['contract_type'].map({
        'CPFF': 'High — Full cost accounting required',
        'TM':   'Medium — Labor hours and materials at cost',
        'FFP':  'Low — Fixed price, no cost reimbursement',
        'IDIQ': 'Variable — Depends on task order type'
    })
    risk_df['dcaa_audit_rights'] = risk_df['contract_type'].map({
        'CPFF': 'Full audit rights — FAR 52.215-2',
        'TM':   'Labor and materials audit rights',
        'FFP':  'Limited — price already fixed',
        'IDIQ': 'Determined by task order type'
    })

    st.dataframe(
        risk_df[[
            'contract_type', 'contract_count',
            'total_ceiling', 'risk_level',
            'dcaa_audit_rights'
        ]].rename(columns={
            'contract_type':    'Type',
            'contract_count':   'Count',
            'total_ceiling':    'Total Ceiling',
            'risk_level':       'Risk Level',
            'dcaa_audit_rights':'DCAA Audit Rights'
        }),
        hide_index=True,
        width='stretch'
    )

st.divider()

# ------------------------------------------------------------------
# ROW 4 - CONTRACT DETAIL TABLE
# ------------------------------------------------------------------

st.subheader("Contract Detail")

display_cols = contracts[[
    'contract_number', 'contract_name', 'contract_type',
    'agency', 'ceiling_amount', 'funded_amount',
    'funding_pct', 'dcaa_audit_flag', 'large_subk_flag'
]].rename(columns={
    'contract_number':  'Contract Number',
    'contract_name':    'Name',
    'contract_type':    'Type',
    'agency':           'Agency',
    'ceiling_amount':   'Ceiling',
    'funded_amount':    'Funded',
    'funding_pct':      'Funded %',
    'dcaa_audit_flag':  'DCAA Audit',
    'large_subk_flag':  'Large SubK'
})

st.dataframe(display_cols, hide_index=True, width='stretch')