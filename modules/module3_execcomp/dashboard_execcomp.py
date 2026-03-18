import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# ------------------------------------------------------------------
# dashboard_execcomp.py
# GovConView Module 3 — Executive Compensation Tracker
# Per-executive compensation vs NDAA statutory cap
# FAR Reference: FAR 31.205-6(p)
# Applies to top 5 most highly compensated senior executives
# Cap set annually in National Defense Authorization Act
# ------------------------------------------------------------------

DB_PATH = r'C:\Users\gtbru\GovCon\data\govcon.db'

@st.cache_data
def load_exec_comp():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql('''
        SELECT
            exec_name,
            title,
            fiscal_year,
            base_salary,
            bonus,
            deferred_comp,
            benefits_value,
            total_compensation,
            statutory_cap,
            allowable_comp,
            unallowable_excess,
            pool_assignment,
            far_citation,
            ROUND(total_compensation /
                  statutory_cap * 100, 1) AS pct_of_cap
        FROM executive_compensation
        ORDER BY total_compensation DESC
    ''', conn)
    conn.close()
    return df

@st.cache_data
def load_comp_breakdown():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql('''
        SELECT
            exec_name,
            base_salary,
            bonus,
            deferred_comp,
            benefits_value,
            total_compensation,
            statutory_cap,
            unallowable_excess
        FROM executive_compensation
        ORDER BY total_compensation DESC
    ''', conn)
    conn.close()
    return df

# ------------------------------------------------------------------
# PAGE CONFIG
# ------------------------------------------------------------------

st.set_page_config(
    page_title="GovConView - Executive Comp",
    page_icon="🏛",
    layout="wide"
)

st.title("GovConView - Module 3: Executive Compensation Tracker")
st.caption(
    "Contractor XYZ  ·  Fiscal Year 2025  ·  "
    "FAR 31.205-6(p)  ·  NDAA Statutory Cap: $575,000"
)

# ------------------------------------------------------------------
# LOAD DATA
# ------------------------------------------------------------------

exec_df   = load_exec_comp()
comp_df   = load_comp_breakdown()

statutory_cap      = 575000
total_comp         = exec_df['total_compensation'].sum()
total_allowable    = exec_df['allowable_comp'].sum()
total_unallowable  = exec_df['unallowable_excess'].sum()
execs_over_cap     = (exec_df['total_compensation'] >
                      statutory_cap).sum()

# ------------------------------------------------------------------
# ROW 1 - KEY METRICS
# ------------------------------------------------------------------

st.subheader("Executive Compensation Summary — FY2025")

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Executives Tracked",     f"{len(exec_df)}")
c2.metric("Total Compensation",     f"${total_comp:,.0f}")
c3.metric("Allowable (Recoverable)",f"${total_allowable:,.0f}")
c4.metric("Unallowable Excess",
          f"${total_unallowable:,.0f}",
          delta=f"{total_unallowable/total_comp*100:.1f}% of total",
          delta_color="inverse")
c5.metric("Executives Above Cap",
          f"{execs_over_cap} of {len(exec_df)}",
          help="FAR 31.205-6(p) cap: $575,000 per person")

st.divider()

# ------------------------------------------------------------------
# ROW 2 - COMP VS CAP + COMP BREAKDOWN
# ------------------------------------------------------------------

col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Total Compensation vs Statutory Cap")
    st.caption("Red bar = unallowable excess above $575,000 cap")

    fig_cap = go.Figure()

    fig_cap.add_trace(go.Bar(
        name='Allowable (up to cap)',
        x=exec_df['exec_name'],
        y=exec_df['allowable_comp'],
        marker_color='#1A7A6E',
        text=exec_df['allowable_comp'].apply(
            lambda x: f'${x:,.0f}'),
        textposition='inside'
    ))

    fig_cap.add_trace(go.Bar(
        name='Unallowable excess',
        x=exec_df['exec_name'],
        y=exec_df['unallowable_excess'],
        marker_color='#E24B4A',
        text=exec_df['unallowable_excess'].apply(
            lambda x: f'${x:,.0f}' if x > 0 else ''),
        textposition='outside'
    ))

    fig_cap.add_hline(
        y=statutory_cap,
        line_dash='dash',
        line_color='#BA7517',
        annotation_text=f'NDAA Cap: ${statutory_cap:,.0f}',
        annotation_position='right'
    )

    fig_cap.update_layout(
        barmode='stack',
        height=400,
        margin=dict(l=10, r=80, t=10, b=10),
        legend=dict(orientation='h', y=1.1),
        yaxis_title='Compensation ($)',
        xaxis_tickangle=-15
    )
    st.plotly_chart(fig_cap, width='stretch')

with col_right:
    st.subheader("Compensation Components by Executive")
    st.caption(
        "FAR 31.205-6: all elements count toward cap — "
        "salary, bonus, deferred comp, and benefits")

    fig_breakdown = go.Figure()

    components = [
        ('base_salary',    'Base Salary',    '#1B3A5C'),
        ('bonus',          'Bonus',          '#378ADD'),
        ('deferred_comp',  'Deferred Comp',  '#534AB7'),
        ('benefits_value', 'Benefits',       '#1A7A6E'),
    ]

    for col, label, color in components:
        fig_breakdown.add_trace(go.Bar(
            name=label,
            x=comp_df['exec_name'],
            y=comp_df[col],
            marker_color=color
        ))

    fig_breakdown.add_hline(
        y=statutory_cap,
        line_dash='dash',
        line_color='#BA7517',
        annotation_text='Cap',
        annotation_position='right'
    )

    fig_breakdown.update_layout(
        barmode='stack',
        height=400,
        margin=dict(l=10, r=80, t=10, b=10),
        legend=dict(orientation='h', y=1.1),
        yaxis_title='Compensation ($)',
        xaxis_tickangle=-15
    )
    st.plotly_chart(fig_breakdown, width='stretch')

st.divider()

# ------------------------------------------------------------------
# ROW 3 - PCT OF CAP GAUGE + REASONABLENESS FLAGS
# ------------------------------------------------------------------

col_left2, col_right2 = st.columns(2)

with col_left2:
    st.subheader("Compensation as Percent of Cap")

    fig_pct = px.bar(
        exec_df.sort_values('pct_of_cap', ascending=True),
        x='pct_of_cap',
        y='exec_name',
        orientation='h',
        color='pct_of_cap',
        color_continuous_scale=[
            [0,    '#1A7A6E'],
            [0.99, '#EF9F27'],
            [1.0,  '#E24B4A']
        ],
        labels={
            'pct_of_cap': '% of Statutory Cap',
            'exec_name':  'Executive'
        },
        text=exec_df.sort_values(
            'pct_of_cap', ascending=True
        )['pct_of_cap'].apply(lambda x: f'{x:.1f}%')
    )
    fig_pct.add_vline(
        x=100,
        line_dash='dash',
        line_color='#BA7517',
        annotation_text='Cap threshold',
        annotation_position='top'
    )
    fig_pct.update_traces(textposition='outside')
    fig_pct.update_layout(
        height=320,
        margin=dict(l=10, r=10, t=10, b=10),
        coloraxis_showscale=False
    )
    st.plotly_chart(fig_pct, width='stretch')

with col_right2:
    st.subheader("Compliance Flags")

    for _, row in exec_df.iterrows():
        if row['unallowable_excess'] > 0:
            excess_pct = (row['unallowable_excess'] /
                         row['total_compensation'] * 100)
            st.error(
                f"**{row['exec_name']} — {row['title']}**\n\n"
                f"Total comp: ${row['total_compensation']:,.0f}  |  "
                f"Cap: ${row['statutory_cap']:,.0f}  |  "
                f"Excess: ${row['unallowable_excess']:,.0f} "
                f"({excess_pct:.1f}% unallowable)\n\n"
                f"*{row['far_citation']} — sequester excess "
                f"before pool rate calculation*"
            )
        else:
            st.success(
                f"**{row['exec_name']} — {row['title']}**\n\n"
                f"Total comp: ${row['total_compensation']:,.0f}  |  "
                f"Cap: ${row['statutory_cap']:,.0f}  |  "
                f"Within cap — fully allowable"
            )

st.divider()

# ------------------------------------------------------------------
# ROW 4 - DETAIL TABLE
# ------------------------------------------------------------------

st.subheader("Executive Compensation Detail")
st.caption(
    "FAR 31.205-6(p): allowable amount is the lesser of "
    "actual compensation or the NDAA statutory cap, "
    "applied per person per year"
)

detail_display = exec_df[[
    'exec_name', 'title', 'base_salary', 'bonus',
    'deferred_comp', 'benefits_value', 'total_compensation',
    'statutory_cap', 'allowable_comp', 'unallowable_excess'
]].rename(columns={
    'exec_name':          'Executive',
    'title':              'Title',
    'base_salary':        'Base Salary',
    'bonus':              'Bonus',
    'deferred_comp':      'Deferred Comp',
    'benefits_value':     'Benefits',
    'total_compensation': 'Total Comp',
    'statutory_cap':      'NDAA Cap',
    'allowable_comp':     'Allowable',
    'unallowable_excess': 'Unallowable Excess'
})

st.dataframe(detail_display, hide_index=True, width='stretch')

# Summary below table
r1, r2, r3 = st.columns(3)
r1.metric("Total Allowable Pool Contribution",
          f"${total_allowable:,.0f}")
r2.metric("Total Company-Borne Excess",
          f"${total_unallowable:,.0f}")
r3.metric("Recovery Rate",
          f"{total_allowable/total_comp*100:.1f}%",
          help="Percent of total exec comp recoverable "
               "on government contracts")