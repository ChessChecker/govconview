import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# ------------------------------------------------------------------
# dashboard_rates.py
# GovConView Module 1 — Indirect Rate Dashboard
# Displays pool balances, indirect rates, unallowable costs,
# and FCA exposure analysis
# FAR Reference: FAR 31.203, FAR 42.703-2
# CAS Reference: CAS 410, CAS 418
# ------------------------------------------------------------------

DB_PATH = r'C:\Users\gtbru\GovCon\data\govcon.db'

@st.cache_data
def load_pool_balances():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql('''
        SELECT
            CASE WHEN c.cost_type = 'UNALLOWABLE'
                 THEN 'UNALLOWABLE'
                 ELSE c.pool END                                          AS pool,
            COUNT(t.transaction_id)                                       AS transactions,
            SUM(CASE WHEN c.allowable_flag = 1 THEN t.amount ELSE 0 END) AS allowable_costs,
            SUM(CASE WHEN c.allowable_flag = 0 THEN t.amount ELSE 0 END) AS unallowable_costs,
            SUM(t.amount)                                                 AS total_costs
        FROM transactions t
        JOIN chart_of_accounts c ON t.account_id = c.account_id
        WHERE c.cost_type != 'DIRECT'
        GROUP BY CASE WHEN c.cost_type = 'UNALLOWABLE'
                      THEN 'UNALLOWABLE'
                      ELSE c.pool END
        ORDER BY allowable_costs DESC
    ''', conn)
    conn.close()
    return df

@st.cache_data
def load_indirect_rates():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql('''
        WITH
        direct_labor AS (
            SELECT SUM(t.amount) AS total_dl
            FROM transactions t
            JOIN chart_of_accounts c ON t.account_id = c.account_id
            WHERE c.pool = 'DIRECT'
            AND   c.cost_element = 'LABOR'
            AND   c.allowable_flag = 1
        ),
        fringe_pool AS (
            SELECT SUM(t.amount) AS total_fringe
            FROM transactions t
            JOIN chart_of_accounts c ON t.account_id = c.account_id
            WHERE c.pool = 'FRINGE'
            AND   c.allowable_flag = 1
        ),
        fringe_rate AS (
            SELECT
                d.total_dl,
                f.total_fringe,
                ROUND(f.total_fringe / d.total_dl, 4)       AS fringe_rate,
                ROUND(f.total_fringe / d.total_dl * 100, 2) AS fringe_rate_pct
            FROM direct_labor d, fringe_pool f
        ),
        overhead_pool AS (
            SELECT SUM(t.amount) AS total_overhead
            FROM transactions t
            JOIN chart_of_accounts c ON t.account_id = c.account_id
            WHERE c.pool = 'OVERHEAD'
            AND   c.allowable_flag = 1
        ),
        overhead_base AS (
            SELECT
                fr.total_dl,
                fr.total_fringe,
                fr.fringe_rate,
                fr.fringe_rate_pct,
                o.total_overhead,
                ROUND(fr.total_dl + fr.total_fringe, 2) AS oh_base
            FROM fringe_rate fr, overhead_pool o
        ),
        overhead_rate AS (
            SELECT
                ob.*,
                ROUND(ob.total_overhead / ob.oh_base, 4)       AS oh_rate,
                ROUND(ob.total_overhead / ob.oh_base * 100, 2) AS oh_rate_pct
            FROM overhead_base ob
        ),
        gna_pool AS (
            SELECT SUM(t.amount) AS total_gna
            FROM transactions t
            JOIN chart_of_accounts c ON t.account_id = c.account_id
            WHERE c.pool = 'GNA'
            AND   c.allowable_flag = 1
        ),
        direct_other AS (
            SELECT
                SUM(CASE WHEN c.cost_element = 'MATERIAL'
                         THEN t.amount ELSE 0 END) AS direct_materials,
                SUM(CASE WHEN c.cost_element = 'SUBK'
                         THEN t.amount ELSE 0 END) AS direct_subk,
                SUM(CASE WHEN c.cost_element = 'ODC'
                         THEN t.amount ELSE 0 END) AS direct_odc
            FROM transactions t
            JOIN chart_of_accounts c ON t.account_id = c.account_id
            WHERE c.pool = 'DIRECT'
            AND   c.allowable_flag = 1
        ),
        gna_bases AS (
            SELECT
                or2.total_dl,
                or2.total_fringe,
                or2.total_overhead,
                or2.oh_rate,
                or2.oh_rate_pct,
                or2.fringe_rate,
                or2.fringe_rate_pct,
                g.total_gna,
                do2.direct_materials,
                do2.direct_subk,
                do2.direct_odc,
                ROUND(
                    or2.total_dl + or2.total_fringe +
                    or2.total_overhead + do2.direct_materials +
                    do2.direct_subk + do2.direct_odc, 2
                ) AS tci_base,
                ROUND(
                    or2.total_dl + or2.total_fringe +
                    or2.total_overhead + do2.direct_odc, 2
                ) AS va_base
            FROM overhead_rate or2, gna_pool g, direct_other do2
        )
        SELECT
            gb.total_dl             AS direct_labor,
            gb.total_fringe         AS fringe_pool,
            gb.fringe_rate_pct      AS fringe_rate,
            gb.total_overhead       AS overhead_pool,
            gb.oh_rate_pct          AS overhead_rate,
            gb.total_gna            AS gna_pool,
            gb.tci_base             AS gna_base_tci,
            ROUND(gb.total_gna / gb.tci_base * 100, 2) AS gna_rate_tci,
            gb.va_base              AS gna_base_va,
            ROUND(gb.total_gna / gb.va_base * 100, 2)  AS gna_rate_va,
            gb.direct_subk          AS direct_subk
        FROM gna_bases gb
    ''', conn)
    conn.close()
    return df

@st.cache_data
def load_unallowable_detail():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql('''
        SELECT
            t.transaction_id,
            t.vendor,
            t.amount,
            t.description,
            t.flag_reason,
            t.false_claims_risk,
            f.far_section,
            f.title          AS far_title,
            t.amount * 3     AS fca_treble_damages
        FROM transactions t
        JOIN chart_of_accounts c ON t.account_id = c.account_id
        JOIN far_citations f     ON c.far_citation_id = f.citation_id
        WHERE c.allowable_flag = 0
        ORDER BY t.amount DESC
    ''', conn)
    conn.close()
    return df

@st.cache_data
def load_fca_summary():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql('''
        SELECT
            f.far_section,
            f.title,
            COUNT(t.transaction_id)  AS transactions,
            SUM(t.amount)            AS total_amount,
            SUM(t.amount * 3)        AS treble_damages
        FROM transactions t
        JOIN chart_of_accounts c ON t.account_id = c.account_id
        JOIN far_citations f     ON c.far_citation_id = f.citation_id
        WHERE t.false_claims_risk = 1
        GROUP BY f.far_section, f.title
        ORDER BY total_amount DESC
    ''', conn)
    conn.close()
    return df

# ------------------------------------------------------------------
# PAGE CONFIG
# ------------------------------------------------------------------

st.set_page_config(
    page_title="GovConView - Indirect Rates",
    page_icon="🏛",
    layout="wide"
)

st.title("GovConView - Module 1: Indirect Rate Dashboard")
st.caption(
    "Contractor XYZ  ·  Fiscal Year 2025  ·  "
    "FAR 31.203 | CAS 410 | CAS 418"
)

# ------------------------------------------------------------------
# LOAD DATA
# ------------------------------------------------------------------

pools     = load_pool_balances()
rates     = load_indirect_rates().iloc[0]
unallow   = load_unallowable_detail()
fca_summ  = load_fca_summary()

# ------------------------------------------------------------------
# ROW 1 - KEY METRICS
# ------------------------------------------------------------------

st.subheader("Indirect Rate Summary — Provisional Rates FY2025")

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Fringe Rate",
          f"{rates['fringe_rate']:.2f}%",
          help="Fringe pool / Direct labor")
c2.metric("Overhead Rate",
          f"{rates['overhead_rate']:.2f}%",
          help="Overhead pool / DL + Fringe")
c3.metric("G&A Rate (TCI)",
          f"{rates['gna_rate_tci']:.2f}%",
          help="G&A pool / Total cost input")
c4.metric("G&A Rate (VA)",
          f"{rates['gna_rate_va']:.2f}%",
          help="G&A pool / Value-added base")
c5.metric("FCA Exposure",
          f"${unallow[unallow['false_claims_risk']==1]['amount'].sum():,.0f}",
          delta="Treble: "
                f"${unallow[unallow['false_claims_risk']==1]['fca_treble_damages'].sum():,.0f}",
          delta_color="inverse")

st.divider()

# ------------------------------------------------------------------
# ROW 2 - POOL BALANCES + RATE WATERFALL
# ------------------------------------------------------------------

col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Indirect Pool Balances")

    pool_colors = {
        'IRD':          '#1B3A5C',
        'BP':           '#1A7A6E',
        'GNA':          '#534AB7',
        'SERVICE_CENTER':'#BA7517',
        'FRINGE':       '#1A7A6E',
        'OVERHEAD':     '#378ADD',
        'UNALLOWABLE':  '#E24B4A',
    }

    fig_pools = go.Figure()
    fig_pools.add_trace(go.Bar(
        name='Allowable',
        x=pools['pool'],
        y=pools['allowable_costs'],
        marker_color='#1A7A6E',
        text=pools['allowable_costs'].apply(
            lambda x: f'${x:,.0f}'),
        textposition='outside'
    ))
    fig_pools.add_trace(go.Bar(
        name='Unallowable',
        x=pools['pool'],
        y=pools['unallowable_costs'],
        marker_color='#E24B4A',
        text=pools['unallowable_costs'].apply(
            lambda x: f'${x:,.0f}' if x > 0 else ''),
        textposition='outside'
    ))
    fig_pools.update_layout(
        barmode='stack',
        height=380,
        margin=dict(l=10, r=10, t=10, b=10),
        legend=dict(orientation='h', y=1.1),
        yaxis_title='Amount ($)'
    )
    st.plotly_chart(fig_pools, width='stretch')

with col_right:
    st.subheader("Rate Build-Up — $100K Direct Labor")

    dl        = 100000
    fringe    = round(dl * rates['fringe_rate'] / 100, 2)
    oh        = round((dl + fringe) * rates['overhead_rate'] / 100, 2)
    subtotal  = dl + fringe + oh
    gna       = round(subtotal * rates['gna_rate_va'] / 100, 2)
    total     = dl + fringe + oh + gna

    fig_waterfall = go.Figure(go.Waterfall(
        orientation='v',
        measure=[
            'absolute', 'relative',
            'relative', 'relative', 'total'
        ],
        x=[
            'Direct Labor', 'Fringe',
            'Overhead', 'G&A (VA)', 'Total Billed'
        ],
        y=[dl, fringe, oh, gna, total],
        text=[
            f'${dl:,.0f}',
            f'+${fringe:,.0f}',
            f'+${oh:,.0f}',
            f'+${gna:,.0f}',
            f'${total:,.0f}'
        ],
        textposition='outside',
        increasing=dict(marker_color='#534AB7'),
        totals=dict(marker_color='#1B3A5C'),
        connector=dict(
            line=dict(color='#888', width=0.8))
    ))
    fig_waterfall.update_layout(
        height=380,
        margin=dict(l=10, r=10, t=10, b=10),
        yaxis_title='Amount ($)',
        showlegend=False
    )
    st.plotly_chart(fig_waterfall, width='stretch')

st.divider()

# ------------------------------------------------------------------
# ROW 3 - G&A BASE COMPARISON + UNALLOWABLE BY FAR CITATION
# ------------------------------------------------------------------

col_left2, col_right2 = st.columns(2)

with col_left2:
    st.subheader("G&A Base Comparison — TCI vs Value-Added")
    st.caption("CAS 410 — value-added appropriate when SubK "
               "distorts TCI allocation")

    base_df = pd.DataFrame({
        'Base':   ['TCI Base', 'Value-Added Base'],
        'Amount': [rates['gna_base_tci'], rates['gna_base_va']],
        'Rate':   [rates['gna_rate_tci'], rates['gna_rate_va']],
        'SubK Included': ['Yes', 'No']
    })

    fig_base = go.Figure()
    fig_base.add_trace(go.Bar(
        x=base_df['Base'],
        y=base_df['Amount'],
        marker_color=['#B5D4F4', '#1A7A6E'],
        text=base_df['Amount'].apply(lambda x: f'${x:,.0f}'),
        textposition='outside',
        name='Base Amount'
    ))
    fig_base.add_trace(go.Scatter(
        x=base_df['Base'],
        y=base_df['Rate'],
        mode='markers+text',
        marker=dict(size=14, color='#E24B4A'),
        text=base_df['Rate'].apply(lambda x: f'{x:.2f}%'),
        textposition='top center',
        name='G&A Rate',
        yaxis='y2'
    ))
    fig_base.update_layout(
        height=340,
        margin=dict(l=10, r=10, t=10, b=10),
        yaxis=dict(title='Base Amount ($)'),
        yaxis2=dict(
            title='G&A Rate (%)',
            overlaying='y',
            side='right'
        ),
        legend=dict(orientation='h', y=1.1)
    )
    st.plotly_chart(fig_base, width='stretch')

with col_right2:
    st.subheader("Unallowable Costs by FAR Citation")

    unallow_by_far = (
        unallow.groupby('far_section')['amount']
        .sum()
        .reset_index()
        .sort_values('amount', ascending=True)
    )

    fig_unallow = px.bar(
        unallow_by_far,
        x='amount',
        y='far_section',
        orientation='h',
        color_discrete_sequence=['#E24B4A'],
        labels={
            'amount':     'Unallowable Amount ($)',
            'far_section':'FAR Citation'
        },
        text=unallow_by_far['amount'].apply(
            lambda x: f'${x:,.0f}')
    )
    fig_unallow.update_traces(textposition='outside')
    fig_unallow.update_layout(
        height=340,
        margin=dict(l=10, r=10, t=10, b=10)
    )
    st.plotly_chart(fig_unallow, width='stretch')

st.divider()

# ------------------------------------------------------------------
# ROW 4 - FCA EXPOSURE TABLE
# ------------------------------------------------------------------

st.subheader("False Claims Act Exposure Analysis")
st.caption(
    "31 U.S.C. 3729 — Treble damages plus up to "
    "$27,000 per false claim"
)

fca_display = unallow[unallow['false_claims_risk'] == 1][[
    'vendor', 'amount', 'far_section',
    'flag_reason', 'fca_treble_damages'
]].rename(columns={
    'vendor':            'Vendor',
    'amount':            'Unallowable Amount',
    'far_section':       'FAR Citation',
    'flag_reason':       'Violation',
    'fca_treble_damages':'Treble Damages (3x)'
})

st.dataframe(fca_display, hide_index=True, width='stretch')

total_fca = unallow[
    unallow['false_claims_risk'] == 1]['fca_treble_damages'].sum()
per_claim = 27000 * len(fca_display)

rc1, rc2, rc3 = st.columns(3)
rc1.metric("Total FCA Treble Damages",  f"${total_fca:,.0f}")
rc2.metric("Per-Claim Penalties",        f"${per_claim:,.0f}")
rc3.metric("Maximum Total Exposure",
           f"${total_fca + per_claim:,.0f}")

st.divider()

# ------------------------------------------------------------------
# ROW 5 - RATE DETAIL TABLE
# ------------------------------------------------------------------

st.subheader("Pool Detail and Rate Schedule")

pool_detail = pd.DataFrame({
    'Pool':           ['Fringe', 'Overhead', 'G&A'],
    'Pool Total':     [
        rates['fringe_pool'],
        rates['overhead_pool'],
        rates['gna_pool']
    ],
    'Allocation Base': [
        f"Direct Labor: ${rates['direct_labor']:,.0f}",
        f"DL+Fringe: ${rates['direct_labor']+rates['fringe_pool']:,.0f}",
        f"Value-Added: ${rates['gna_base_va']:,.0f}"
    ],
    'Rate':           [
        f"{rates['fringe_rate']:.2f}%",
        f"{rates['overhead_rate']:.2f}%",
        f"{rates['gna_rate_va']:.2f}%"
    ],
    'FAR/CAS Ref':    [
        'FAR 31.205-6 / CAS 418',
        'FAR 31.203 / CAS 418',
        'FAR 31.203 / CAS 410'
    ]
})

st.dataframe(pool_detail, hide_index=True, width='stretch')