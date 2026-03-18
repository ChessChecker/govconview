import sqlite3
import random
from datetime import date, timedelta

# ------------------------------------------------------------------
# seed_transactions.py
# Purpose: Populate transactions table with realistic government
#          contractor financial activity for FY2025
# Design: Mix of clean transactions, borderline cases, and
#         deliberate miscodings that mirror real DCAA findings
# Each transaction tests a specific FAR/CAS rule
# ------------------------------------------------------------------

random.seed(42)

DB_PATH = r'C:\Users\gtbru\GovCon\data\govcon.db'
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# ------------------------------------------------------------------
# SEED CONTRACTS FIRST
# ------------------------------------------------------------------

contracts = [
    ('C001', 'W911NF-25-C-0001', 'Advanced Sensors Development',
     'CPFF', 'US Army', '2025-01-01', '2026-12-31',
     5000000, 4200000, 800000, 'ACTIVE', 'COL Smith', 0, 0),

    ('C002', 'FA8650-25-C-0042', 'Avionics Software Upgrade',
     'CPFF', 'US Air Force', '2025-03-01', '2026-02-28',
     3200000, 3200000, 600000, 'ACTIVE', 'Maj Johnson', 1, 0),

    ('C003', 'N00024-25-C-0099', 'Systems Integration Support',
     'TM', 'US Navy', '2025-01-15', '2025-12-31',
     1800000, 1800000, 400000, 'ACTIVE', 'CDR Williams', 0, 0),

    ('C004', 'W81XWH-25-C-0017', 'Medical Device Research',
     'CPFF', 'DARPA', '2025-06-01', '2027-05-31',
     8500000, 2000000, 1200000, 'ACTIVE', 'Dr. Martinez', 0, 1),

    ('C005', 'GS-35F-0025X', 'IT Modernization Services',
     'FFP', 'GSA', '2025-01-01', '2025-12-31',
     950000, 950000, 0, 'ACTIVE', 'Ms. Chen', 0, 0),
]

cursor.executemany('''
    INSERT OR REPLACE INTO contracts VALUES
    (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
''', contracts)

print(f"  Inserted {len(contracts)} contracts")

# ------------------------------------------------------------------
# SEED SERVICE CENTERS
# ------------------------------------------------------------------

service_centers = [
    ('SC-IT', 'IT Service Center',
     'Provides computing infrastructure, helpdesk, and '
     'software licensing to all departments',
     'USERS', 1, 2025,
     285000, 0, 285000, 'CAS418'),

    ('SC-FAC', 'Facilities Service Center',
     'Provides office space, utilities, and maintenance '
     'to all departments and contracts',
     'SQ_FT', 2, 2025,
     420000, 0, 420000, 'CAS418'),
]

cursor.executemany('''
    INSERT OR REPLACE INTO service_centers VALUES
    (?,?,?,?,?,?,?,?,?,?)
''', service_centers)

print(f"  Inserted {len(service_centers)} service centers")

# ------------------------------------------------------------------
# SEED EXECUTIVE COMPENSATION
# Current NDAA cap: $575,000
# FAR 31.205-6(p) — per person per year
# ------------------------------------------------------------------

executives = [
    ('EXEC-001', 'James Harrison', 'CEO',
     2025, 520000, 80000, 50000, 45000, 695000,
     575000, 575000, 120000,
     'GNA', 'FAR31-205-6p'),

    ('EXEC-002', 'Sandra Mitchell', 'CFO',
     2025, 480000, 60000, 40000, 38000, 618000,
     575000, 575000, 43000,
     'GNA', 'FAR31-205-6p'),

    ('EXEC-003', 'Robert Chen', 'COO',
     2025, 420000, 45000, 30000, 35000, 530000,
     575000, 530000, 0,
     'GNA', 'FAR31-205-6p'),

    ('EXEC-004', 'Patricia Davis', 'VP Engineering',
     2025, 380000, 40000, 25000, 32000, 477000,
     575000, 477000, 0,
     'GNA', 'FAR31-205-6p'),

    ('EXEC-005', 'Michael Torres', 'VP Business Dev',
     2025, 2200000, 200000, 150000, 45000, 2595000,
     575000, 575000, 2020000,
     'GNA', 'FAR31-205-6p'),
]

cursor.executemany('''
    INSERT OR REPLACE INTO executive_compensation VALUES
    (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
''', executives)

print(f"  Inserted {len(executives)} executives")

# ------------------------------------------------------------------
# HELPER FUNCTIONS
# ------------------------------------------------------------------

def random_date(start='2025-01-01', end='2025-12-31'):
    start_dt = date(2025, 1, 1)
    end_dt   = date(2025, 12, 31)
    delta    = (end_dt - start_dt).days
    return str(start_dt + timedelta(days=random.randint(0, delta)))

def billing_period(date_str):
    return date_str[:7]

tx_counter = 1

def make_tx(account_id, contract_id, amount, vendor,
            description, flagged=0, flag_reason=None,
            fca_risk=0):
    global tx_counter
    d = random_date()
    t = (
        f'TX{tx_counter:05d}',
        d, 2025,
        billing_period(d),
        vendor, description,
        account_id, contract_id,
        round(amount, 2),
        'AP System', 'Finance Director',
        flagged, flag_reason, fca_risk
    )
    tx_counter += 1
    return t

transactions = []

# ----------------------------------------------------------
# DIRECT LABOR — Clean transactions
# Engineers and PMs charging to active contracts
# ----------------------------------------------------------
dl_by_contract = {
    'C001': 380000,
    'C002': 290000,
    'C003': 195000,
    'C004': 580000,
    'C005': 0,
}

for contract_id, total_dl in dl_by_contract.items():
    if total_dl == 0:
        continue
    remaining = total_dl
    while remaining > 0:
        amount = min(round(random.uniform(3500, 12000), 2),
                     remaining)
        transactions.append(make_tx(
            'DL-001', contract_id, amount,
            'Payroll',
            f'Engineering direct labor — {contract_id}'
        ))
        remaining -= amount

# ----------------------------------------------------------
# DIRECT SUBCONTRACTS — C004 has large subK
# This affects G&A base under CAS 410 value-added
# ----------------------------------------------------------
transactions.append(make_tx(
    'ODC-002', 'C004', 1850000,
    'TechSub LLC',
    'Subcontract — medical device prototype development. '
    'Large subK triggers value-added G&A base consideration '
    'per CAS 410.'
))

transactions.append(make_tx(
    'ODC-002', 'C001', 180000,
    'Sensor Components Inc',
    'Subcontract — specialized sensor components'
))

# ----------------------------------------------------------
# FRINGE BENEFITS — Allowable indirect costs
# ----------------------------------------------------------
fringe_items = [
    ('FRG-001', 185000, 'Payroll', 'FICA employer share FY2025'),
    ('FRG-002', 210000, 'Blue Cross Blue Shield',
     'Health insurance premiums FY2025'),
    ('FRG-003', 95000,  'Fidelity Investments',
     '401k employer match FY2025'),
    ('FRG-004', 145000, 'Payroll', 'PTO accrual FY2025'),
    ('FRG-005', 28000,  'State Insurance Fund',
     'Workers compensation premium FY2025'),
]

for acct, amount, vendor, desc in fringe_items:
    transactions.append(make_tx(
        acct, None, amount, vendor, desc))

# ----------------------------------------------------------
# OVERHEAD — Allowable indirect costs
# ----------------------------------------------------------
overhead_items = [
    ('OH-001', 320000, 'Payroll',
     'Indirect labor — supervision and indirect technical'),
    ('OH-002', 45000,  'Grainger',
     'Indirect supplies and materials'),
    ('OH-003', 85000,  'Depreciation System',
     'Equipment depreciation — FAR 31.205-11'),
    ('OH-005', 38000,  'Training Vendors',
     'Technical training — documented nexus to contracts '
     'per FAR 31.205-44'),
]

for acct, amount, vendor, desc in overhead_items:
    transactions.append(make_tx(
        acct, None, amount, vendor, desc))

# ----------------------------------------------------------
# G&A — Allowable indirect costs
# ----------------------------------------------------------
gna_items = [
    ('GNA-001', 575000, 'Payroll',
     'Executive compensation — allowable portion only. '
     'Excess above cap coded to UA-004.'),
    ('GNA-002', 285000, 'Payroll',
     'Accounting and finance staff — G&A'),
    ('GNA-003', 95000,  'Morrison & Foerster LLP',
     'Legal fees — contract compliance matters. '
     'FAR 31.205-33: documented with engagement letter '
     'and monthly billing statements.'),
    ('GNA-004', 145000, 'Payroll', 'HR department labor — G&A'),
    ('GNA-006', 68000,  'Chubb Insurance',
     'Corporate insurance — GL, D&O, E&O'),
    ('GNA-007', 42000,  'Print and Design Co',
     'Capabilities brochures — sent to contracting officers '
     'for specific procurements. FAR 31.205-38 allowable.'),
    ('GNA-008', 28000,  'AIAA Conference',
     'Technical paper presentation — chief engineer '
     'presenting sensor research. FAR 31.205-1(d) allowable.'),
]

for acct, amount, vendor, desc in gna_items:
    transactions.append(make_tx(
        acct, None, amount, vendor, desc))

# ----------------------------------------------------------
# IR&D POOL — Research projects
# Negotiated ceiling: $3,500,000
# Actual: $4,200,000 — $700K excess goes to UA-007
# ----------------------------------------------------------
ird_items = [
    ('IRD-001', 2800000, 'Payroll',
     'IR&D labor — autonomous systems research project. '
     'DoD relevance documented per DFARS 231.205-18.'),
    ('IRD-002', 700000,  'Lab Equipment Co',
     'IR&D materials — prototype components'),
    ('IRD-002', 700000,  'Research Supplies',
     'IR&D ODCs — $700K excess above ceiling goes to '
     'UA-007 per FAR 31.205-18'),
]

for acct, amount, vendor, desc in ird_items:
    transactions.append(make_tx(
        acct, None, amount, vendor, desc))

# ----------------------------------------------------------
# B&P POOL — Proposal preparation
# Negotiated ceiling: $2,100,000
# Actual: $1,800,000 — under ceiling, fully allowable
# ----------------------------------------------------------
bp_items = [
    ('BP-001', 1400000, 'Payroll',
     'B&P labor — proposal preparation for active RFPs'),
    ('BP-002', 400000,  'Proposal Consultants LLC',
     'Proposal graphics and technical writing support'),
]

for acct, amount, vendor, desc in bp_items:
    transactions.append(make_tx(
        acct, None, amount, vendor, desc))

# ----------------------------------------------------------
# SERVICE CENTER TRANSACTIONS
# ----------------------------------------------------------
sc_it_items = [
    ('SC-IT-001', 165000, 'Payroll', 'IT staff labor FY2025'),
    ('SC-IT-002', 120000, 'Dell Technologies',
     'Hardware refresh and software licenses FY2025'),
]

sc_fac_items = [
    ('SC-FAC-001', 280000, 'Landlord LLC',
     'Office space lease — 45,000 sq ft FY2025'),
    ('SC-FAC-002', 95000,  'Dominion Energy',
     'Utilities — electricity and HVAC FY2025'),
    ('SC-FAC-003', 45000,  'Facilities Maintenance Co',
     'Building maintenance and repairs FY2025'),
]

for acct, amount, vendor, desc in sc_it_items:
    transactions.append(make_tx(
        acct, None, amount, vendor, desc))

for acct, amount, vendor, desc in sc_fac_items:
    transactions.append(make_tx(
        acct, None, amount, vendor, desc))

# ----------------------------------------------------------
# UNALLOWABLE TRANSACTIONS — The case studies from your document
# These mirror real DCAA audit findings
# Each is flagged with the specific FAR violation
# ----------------------------------------------------------

# Case Study 1: Resort retreat — FAR 31.205-14
transactions.append(make_tx(
    'UA-001', None, 50000,
    'The Broadmoor Resort',
    'Executive strategic planning retreat — golf, spa, '
    'team dinner. VP Business Dev attempted to charge to '
    'Contract C001. Reversed and recoded per FAR 31.205-14. '
    'Entertainment is expressly unallowable regardless of '
    'business purpose label.',
    flagged=1,
    flag_reason='FAR 31.205-14 — Entertainment expressly '
                'unallowable. Originally miscoded to C001 '
                'as strategic planning. Reversed by Finance.',
    fca_risk=1
))

# Case Study 2: Legal fees — mixed allowable/unallowable
# Lobbying legal fees — FAR 31.205-22
transactions.append(make_tx(
    'UA-006', None, 85000,
    'K Street Advocacy LLP',
    'Legal fees — lobbying related congressional outreach '
    'on defense appropriations. FAR 31.205-22 expressly '
    'unallowable. Originally commingled in G&A legal account.',
    flagged=1,
    flag_reason='FAR 31.205-22 — Lobbying costs expressly '
                'unallowable. Recoded from GNA-003.',
    fca_risk=1
))

# Personal legal defense — FAR 31.205-47
transactions.append(make_tx(
    'UA-005', None, 62000,
    'Personal Defense Counsel PC',
    'Legal fees — defending CEO in personal securities '
    'matter. Does not benefit contract performance. '
    'FAR 31.205-47 unallowable.',
    flagged=1,
    flag_reason='FAR 31.205-47 — Personal legal defense '
                'unallowable. Recoded from GNA-003.',
    fca_risk=1
))

# Brand awareness advertising — FAR 31.205-1
transactions.append(make_tx(
    'UA-002', None, 80000,
    'Defense News Media Group',
    'Brand awareness ad campaign — defense industry '
    'trade magazine. Image advertising. '
    'FAR 31.205-1: unallowable — promotes name recognition '
    'not technical capabilities.',
    flagged=1,
    flag_reason='FAR 31.205-1 — Advertising unallowable. '
                'Brand awareness campaign is image advertising.',
    fca_risk=0
))

# Executive comp above cap — FAR 31.205-6(p)
# Michael Torres VP BizDev: total comp $2,595,000
# Cap: $575,000 — excess: $2,020,000
transactions.append(make_tx(
    'UA-004', None, 2020000,
    'Payroll',
    'Executive compensation above statutory cap — '
    'Michael Torres, VP Business Development. '
    'Total comp $2,595,000 vs NDAA cap $575,000. '
    'Excess $2,020,000 is unallowable per FAR 31.205-6(p). '
    'Sequestered to unallowable account.',
    flagged=1,
    flag_reason='FAR 31.205-6(p) — Executive comp above '
                'NDAA statutory cap of $575,000.',
    fca_risk=1
))

# IR&D ceiling overrun — FAR 31.205-18
transactions.append(make_tx(
    'UA-007', None, 700000,
    'Internal Recode',
    'IR&D costs above negotiated ceiling of $3,500,000. '
    'Actual IR&D: $4,200,000. Excess $700,000 is unallowable '
    'per FAR 31.205-18. Cannot be shifted to B&P pool. '
    'Company absorbs this investment.',
    flagged=1,
    flag_reason='FAR 31.205-18 — IR&D ceiling overrun. '
                'Negotiated ceiling $3.5M, actual $4.2M.',
    fca_risk=0
))

# Client appreciation dinner — FAR 31.205-14
transactions.append(make_tx(
    'UA-001', None, 25000,
    'Capital Grille',
    'Client appreciation dinner — government contracting '
    'officers and program managers. FAR 31.205-14 '
    'entertainment — expressly unallowable.',
    flagged=1,
    flag_reason='FAR 31.205-14 — Entertainment. '
                'Client dinners are unallowable regardless '
                'of who attended.',
    fca_risk=1
))

# Trade show booth — FAR 31.205-1
transactions.append(make_tx(
    'UA-002', None, 45000,
    'AUSA Trade Show',
    'Trade show booth — Association of the US Army annual '
    'meeting. Designed for brand visibility. '
    'FAR 31.205-1(f)(1): advertising unallowable.',
    flagged=1,
    flag_reason='FAR 31.205-1 — Trade show booth is '
                'advertising. Does not meet public relations '
                'exception.',
    fca_risk=0
))

# ----------------------------------------------------------
# TRICKY BORDERLINE TRANSACTIONS
# These require judgment — mirrors real compliance decisions
# ----------------------------------------------------------

# Technical paper at same trade show — ALLOWABLE
# Same event as booth above, different FAR treatment
transactions.append(make_tx(
    'GNA-008', None, 30000,
    'AUSA Conference',
    'Chief Engineer technical paper presentation — '
    'autonomous systems research findings. '
    'FAR 31.205-1(d): allowable public relations. '
    'Note: same conference as unallowable booth above. '
    'Costs must be separately coded.',
    flagged=0
))

# Mixed legal matter — documented split
transactions.append(make_tx(
    'GNA-003', None, 33000,
    'Morrison & Foerster LLP',
    'Legal fees — contract dispute on C002 (allowable '
    'portion $33K of $180K total invoice). Remaining '
    '$147K split: $85K lobbying coded to UA-006, '
    '$62K personal defense coded to UA-005. '
    'FAR 31.205-33: documented allocation by billing records.',
    flagged=0
))

cursor.executemany('''
    INSERT OR REPLACE INTO transactions VALUES
    (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
''', transactions)

conn.commit()

# ----------------------------------------------------------
# SUMMARY REPORT
# ----------------------------------------------------------
cursor.execute('SELECT COUNT(*) FROM transactions')
total = cursor.fetchone()[0]

cursor.execute('''
    SELECT
        c.cost_type,
        c.pool,
        COUNT(t.transaction_id)  AS count,
        SUM(t.amount)            AS total_amount
    FROM transactions t
    JOIN chart_of_accounts c ON t.account_id = c.account_id
    GROUP BY c.cost_type, c.pool
    ORDER BY c.cost_type, total_amount DESC
''')

print("\n" + "=" * 65)
print("  TRANSACTION SUMMARY BY POOL")
print("=" * 65)
print(f"\n  {'Type':<15} {'Pool':<18} "
      f"{'Count':>6} {'Amount':>14}")
print("  " + "-" * 55)

total_allowable   = 0
total_unallowable = 0

for row in cursor.fetchall():
    print(f"  {row[0]:<15} {row[1]:<18} "
          f"{row[2]:>6} ${row[3]:>13,.2f}")
    if row[0] == 'UNALLOWABLE':
        total_unallowable += row[3]
    else:
        total_allowable += row[3]

print("  " + "-" * 55)
print(f"  {'Total allowable':<33} ${total_allowable:>13,.2f}")
print(f"  {'Total unallowable (sequestered)':<33} "
      f"${total_unallowable:>13,.2f}")

cursor.execute('''
    SELECT COUNT(*), SUM(amount)
    FROM transactions
    WHERE flagged = 1
''')
flagged = cursor.fetchone()
print(f"\n  Flagged transactions:  {flagged[0]}")
print(f"  Flagged amount:        ${flagged[1]:,.2f}")

cursor.execute('''
    SELECT COUNT(*), SUM(amount)
    FROM transactions
    WHERE false_claims_risk = 1
''')
fca = cursor.fetchone()
print(f"  False Claims Act risk: {fca[0]} transactions")
print(f"  FCA exposure amount:   ${fca[1]:,.2f}")
print("=" * 65)

conn.close()