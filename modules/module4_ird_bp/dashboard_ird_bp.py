import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# ------------------------------------------------------------------
# dashboard_ird_bp.py
# GovConView Module 4 — IR&D and B&P Monitor
# Tracks actual costs vs negotiated ceilings
# FAR Reference: FAR 31.205-18
# CAS Reference: CAS 420
# DFARS: 231.205-18 (DoD relevance requirement for IR&D)
# ------------------------------------------------------------------

DB_PATH = r'C:\Users\gtbru\GovCon\data\govcon.db'

# Negotiated ceilings — set in ACO agreement
IRD_CEILING  = 3500000
BP_CEILING   = 2100000

@st.cache_data
def load_pool_actuals():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql('''
        SELECT
            c.pool,
            c.account_name,
            SUM(t.amount) AS actual_costs
        FROM transactions t
        JOIN chart_of_accounts c ON t.account_id = c.account_id
        WHERE c.pool IN ('IRD', 'BP')
        GROUP BY c.pool, c.account_name
        ORDER BY c.pool, actual_costs DESC
    ''', conn)
    conn.close()
    return df

@st.cache_data
def load_unallowable_overruns():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql('''
        SELECT
            t.transaction_id,
            t.vendor,
            t.amount,
            t.description,
            t.flag_reason,
            f.far_section
        FROM transactions t
        JOIN chart_of_accounts c ON t.account_id = c.account_id
        JOIN far_citations f     ON c.far_citation_id = f.citation_id
        WHERE c.far_citation_id = 'FAR31-205-18'
        AND   c.allowable_flag = 0
    ''', conn)
    conn.close()
    return df

# ------------------------------------------------------------------
# PAGE CONFIG
# ------------------------------------------------------------------

st.set_page_config(
    page_title="GovConView - IR&D and B&P",
    page_icon="🏛",
    layout="wide"
)

st.title("GovConView - Module 4: IR&D and B&P Monitor")
st.caption(
    "Contractor XYZ  ·  Fiscal Year 2025  ·  "
    "FAR 31.205-18  ·  CAS 420  ·  DFARS 231.205-18"
)

# ------------------------------------------------------------------
# LOAD DATA
# ------------------------------------------------------------------

actuals   = load_pool_actuals()
overruns  = load_unallowable_overruns()

ird_actual = actuals[actuals['pool'] == 'IRD']['actual_costs'].sum()
bp_actual  = actuals[actuals['pool'] == 'BP']['actual_costs'].sum()

ird_allowable   = min(ird_actual, IRD_CEILING)
ird_unallowable = max(0, ird_actual - IRD_CEILING)
bp_allowable    = min(bp_actual,  BP_CEILING)
bp_unallowable  = max(0, bp_actual - BP_CEILING)

ird_utilization = round(ird_actual / IRD_CEILING * 100, 1)
bp_utilization  = round(bp_actual  / BP_CEILING  * 100, 1)

# ------------------------------------------------------------------
# ROW 1 - KEY METRICS
# ------------------------------------------------------------------

st.subheader("IR&D and B&P Ceiling Status — FY2025")

c1, c2, c3, c4, c5, c6 = st.columns(6)

c1.metric("IR&D Ceiling",      f"${IRD_CEILING:,.0f}")
c2.metric("IR&D Actual",
          f"${ird_actual:,.0f}",
          delta=f"{ird_utilization:.1f}% utilized",
          delta_color="inverse" if ird_utilization > 100
                      else "normal")
c3.metric("IR&D Unallowable",
          f"${ird_unallowable:,.0f}",
          delta="Ceiling overrun" if ird_unallowable > 0 else "Within ceiling",
          delta_color="inverse" if ird_unallowable > 0 else "normal")

c4.metric("B&P Ceiling",       f"${BP_CEILING:,.0f}")
c5.metric("B&P Actual",
          f"${bp_actual:,.0f}",
          delta=f"{bp_utilization:.1f}% utilized",
          delta_color="normal")
c6.metric("B&P Unallowable",
          f"${bp_unallowable:,.0f}",
          delta="Within ceiling",
          delta_color="normal")

st.divider()

# ------------------------------------------------------------------
# ROW 2 - CEILING GAUGES + THRESHOLD INDICATORS
# ------------------------------------------------------------------

col_left, col_right = st.columns(2)

with col_left:
    st.subheader("IR&D — Actual vs Ceiling")

    fig_ird = go.Figure()

    fig_ird.add_trace(go.Bar(
        name='Allowable (within ceiling)',
        x=['IR&D Pool'],
        y=[ird_allowable],
        marker_color='#1A7A6E',
        text=f'${ird_allowable:,.0f}',
        textposition='inside'
    ))

    if ird_unallowable > 0:
        fig_ird.add_trace(go.Bar(
            name='Unallowable (above ceiling)',
            x=['IR&D Pool'],
            y=[ird_unallowable],
            marker_color='#E24B4A',
            text=f'${ird_unallowable:,.0f} OVERRUN',
            textposition='outside'
        ))

    fig_ird.add_hline(
        y=IRD_CEILING,
        line_dash='dash',
        line_color='#BA7517',
        line_width=2,
        annotation_text=f'Negotiated ceiling: ${IRD_CEILING:,.0f}',
        annotation_position='right'
    )
    fig_ird.add_hline(
        y=IRD_CEILING * 0.90,
        line_dash='dot',
        line_color='#EF9F27',
        annotation_text='90% threshold — decision point',
        annotation_position='right'
    )
    fig_ird.add_hline(
        y=IRD_CEILING * 0.75,
        line_dash='dot',
        line_color='#1A7A6E',
        annotation_text='75% threshold — flag to leadership',
        annotation_position='right'
    )

    fig_ird.update_layout(
        barmode='stack',
        height=400,
        margin=dict(l=10, r=200, t=10, b=10),
        yaxis_title='Amount ($)',
        showlegend=True,
        legend=dict(orientation='h', y=1.1)
    )
    st.plotly_chart(fig_ird, width='stretch')

    if ird_unallowable > 0:
        st.error(
            f"IR&D ceiling overrun: ${ird_unallowable:,.0f} "
            f"above the negotiated ceiling of ${IRD_CEILING:,.0f}. "
            f"Excess must be sequestered to unallowable account "
            f"per FAR 31.205-18. Cannot be shifted to B&P pool."
        )
    else:
        st.success("IR&D within negotiated ceiling.")

with col_right:
    st.subheader("B&P — Actual vs Ceiling")

    fig_bp = go.Figure()

    fig_bp.add_trace(go.Bar(
        name='Allowable (within ceiling)',
        x=['B&P Pool'],
        y=[bp_allowable],
        marker_color='#1A7A6E',
        text=f'${bp_allowable:,.0f}',
        textposition='inside'
    ))

    fig_bp.add_hline(
        y=BP_CEILING,
        line_dash='dash',
        line_color='#BA7517',
        line_width=2,
        annotation_text=f'Negotiated ceiling: ${BP_CEILING:,.0f}',
        annotation_position='right'
    )
    fig_bp.add_hline(
        y=BP_CEILING * 0.90,
        line_dash='dot',
        line_color='#EF9F27',
        annotation_text='90% threshold',
        annotation_position='right'
    )
    fig_bp.add_hline(
        y=BP_CEILING * 0.75,
        line_dash='dot',
        line_color='#1A7A6E',
        annotation_text='75% threshold',
        annotation_position='right'
    )

    fig_bp.update_layout(
        barmode='stack',
        height=400,
        margin=dict(l=10, r=200, t=10, b=10),
        yaxis_title='Amount ($)',
        showlegend=True,
        legend=dict(orientation='h', y=1.1)
    )
    st.plotly_chart(fig_bp, width='stretch')
    st.success(
        f"B&P within ceiling — ${BP_CEILING - bp_actual:,.0f} "
        f"remaining headroom."
    )

st.divider()

# ------------------------------------------------------------------
# ROW 3 - ACCOUNT LEVEL DETAIL + OVERRUN ANALYSIS
# ------------------------------------------------------------------

col_left2, col_right2 = st.columns(2)

with col_left2:
    st.subheader("Pool Detail by Account")

    fig_accounts = px.bar(
        actuals,
        x='actual_costs',
        y='account_name',
        color='pool',
        orientation='h',
        color_discrete_map={
            'IRD': '#1B3A5C',
            'BP':  '#1A7A6E'
        },
        labels={
            'actual_costs': 'Actual Costs ($)',
            'account_name': 'Account',
            'pool':         'Pool'
        },
        text=actuals['actual_costs'].apply(
            lambda x: f'${x:,.0f}')
    )
    fig_accounts.update_traces(textposition='outside')
    fig_accounts.update_layout(
        height=320,
        margin=dict(l=10, r=10, t=10, b=10),
        legend=dict(orientation='h', y=1.1)
    )
    st.plotly_chart(fig_accounts, width='stretch')

with col_right2:
    st.subheader("Ceiling Summary")

    summary_df = pd.DataFrame([
        {
            'Pool':           'IR&D',
            'Ceiling':        IRD_CEILING,
            'Actual':         ird_actual,
            'Allowable':      ird_allowable,
            'Unallowable':    ird_unallowable,
            'Utilization':    f'{ird_utilization:.1f}%',
            'Status':         'OVERRUN' if ird_unallowable > 0
                              else 'WITHIN CEILING',
            'FAR':            'FAR 31.205-18 / CAS 420'
        },
        {
            'Pool':           'B&P',
            'Ceiling':        BP_CEILING,
            'Actual':         bp_actual,
            'Allowable':      bp_allowable,
            'Unallowable':    bp_unallowable,
            'Utilization':    f'{bp_utilization:.1f}%',
            'Status':         'OVERRUN' if bp_unallowable > 0
                              else 'WITHIN CEILING',
            'FAR':            'FAR 31.205-18 / CAS 420'
        }
    ])

    st.dataframe(summary_df, hide_index=True, width='stretch')

    st.markdown("---")
    st.markdown("**Key Rules — FAR 31.205-18**")
    st.write(
        "IR&D and B&P must be in separate pools with "
        "separate negotiated ceilings. Costs above ceiling "
        "are unallowable and cannot be shifted between pools. "
        "DFARS 231.205-18 requires DoD relevance documentation "
        "for all IR&D projects."
    )

st.divider()

# ------------------------------------------------------------------
# ROW 4 - OVERRUN TRANSACTIONS
# ------------------------------------------------------------------

if not overruns.empty:
    st.subheader("Ceiling Overrun Transactions")
    st.caption(
        "These transactions were recoded to unallowable accounts "
        "per FAR 31.205-18 — they will not appear in billing"
    )
    st.dataframe(
        overruns[[
            'vendor', 'amount', 'description',
            'flag_reason', 'far_section'
        ]].rename(columns={
            'vendor':      'Vendor',
            'amount':      'Amount',
            'description': 'Description',
            'flag_reason': 'Flag Reason',
            'far_section': 'FAR Citation'
        }),
        hide_index=True,
        width='stretch'
    )

st.divider()

# ------------------------------------------------------------------
# ROW 5 - MONITORING FRAMEWORK
# ------------------------------------------------------------------

st.subheader("Ceiling Monitoring Framework")
st.caption(
    "Best practice threshold triggers for IR&D and B&P "
    "pool management during the fiscal year"
)

m1, m2, m3 = st.columns(3)

with m1:
    st.info(
        "**75% of Ceiling**\n\n"
        "Flag to program leadership. Review remaining "
        "project pipeline. Assess whether spend trajectory "
        "will breach ceiling at year-end."
    )

with m2:
    st.warning(
        "**90% of Ceiling**\n\n"
        "Formal decision point. Options: continue and absorb "
        "overrun as company investment, request ceiling increase "
        "from ACO, or curtail non-essential projects."
    )

with m3:
    st.error(
        "**100% of Ceiling**\n\n"
        "Hard stop on new pool charges. All additional costs "
        "go directly to unallowable account. No exceptions. "
        "Document all decisions in writing."
    )