import sqlite3

# ------------------------------------------------------------------
# seed_chart_of_accounts.py
# Purpose: Populate chart of accounts with FAR-mapped GL accounts
# Every account has allowability and pool assignment built in
# FAR 31.201-6 and CAS 405 require identification of unallowable
# costs in the accounting system — this is that system
# ------------------------------------------------------------------

DB_PATH = r'C:\Users\gtbru\GovCon\data\govcon.db'
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Format: account_id, account_number, account_name,
#         cost_element, cost_type, pool, service_center_id,
#         allowable_flag, far_citation_id, cas_citation_id, notes

accounts = [

    # ----------------------------------------------------------
    # DIRECT LABOR — charged directly to contracts
    # These are the costs that form the base for indirect rates
    # ----------------------------------------------------------
    ('DL-001', '5100', 'Direct Labor — Engineering',
     'LABOR', 'DIRECT', 'DIRECT', None,
     1, 'FAR31-201-2', 'CAS402',
     'Engineering labor directly charged to contracts. '
     'Must be consistently treated as direct per CAS 402.'),

    ('DL-002', '5101', 'Direct Labor — Program Management',
     'LABOR', 'DIRECT', 'DIRECT', None,
     1, 'FAR31-201-2', 'CAS402',
     'Program management labor directly charged to contracts.'),

    ('DL-003', '5102', 'Direct Labor — Administrative Support',
     'LABOR', 'DIRECT', 'DIRECT', None,
     1, 'FAR31-201-2', 'CAS402',
     'Admin labor when specifically required by contract SOW.'),

    # ----------------------------------------------------------
    # DIRECT OTHER COSTS — ODCs charged directly to contracts
    # ----------------------------------------------------------
    ('ODC-001', '5200', 'Direct Materials',
     'MATERIAL', 'DIRECT', 'DIRECT', None,
     1, 'FAR31-201-2', None,
     'Materials purchased for specific contract requirements.'),

    ('ODC-002', '5201', 'Direct Subcontracts',
     'SUBK', 'DIRECT', 'DIRECT', None,
     1, 'FAR31-201-2', None,
     'Subcontractor costs for specific contract requirements. '
     'Large subK costs affect G&A base under CAS 410 value-added.'),

    ('ODC-003', '5202', 'Direct Travel',
     'ODC', 'DIRECT', 'DIRECT', None,
     1, 'FAR31-201-2', None,
     'Travel directly required by contract. Must comply with '
     'JTR rates for government-reimbursed travel.'),

    ('ODC-004', '5203', 'Direct Consultants',
     'ODC', 'DIRECT', 'DIRECT', None,
     1, 'FAR31-205-33', None,
     'Consultant costs directly required by contract SOW. '
     'FAR 31.205-33: must be documented with written agreement '
     'and evidence of services rendered.'),

    # ----------------------------------------------------------
    # FRINGE BENEFITS POOL
    # Allocated to all labor (direct and indirect) on DL dollars
    # CAS 412/413 govern pension and deferred compensation
    # ----------------------------------------------------------
    ('FRG-001', '6100', 'Fringe — FICA',
     'LABOR', 'INDIRECT', 'FRINGE', None,
     1, 'FAR31-201-2', None,
     'Employer FICA taxes on all employee wages.'),

    ('FRG-002', '6101', 'Fringe — Health Insurance',
     'LABOR', 'INDIRECT', 'FRINGE', None,
     1, 'FAR31-205-6', None,
     'Employer-paid health insurance premiums. '
     'FAR 31.205-6: allowable as compensation for services.'),

    ('FRG-003', '6102', 'Fringe — Retirement / 401k Match',
     'LABOR', 'INDIRECT', 'FRINGE', None,
     1, 'FAR31-205-6', 'CAS412',
     'Employer 401k matching contributions. '
     'CAS 412 governs pension cost assignment to periods.'),

    ('FRG-004', '6103', 'Fringe — Paid Time Off',
     'LABOR', 'INDIRECT', 'FRINGE', None,
     1, 'FAR31-205-6', None,
     'Vacation, sick leave, holiday pay accruals.'),

    ('FRG-005', '6104', 'Fringe — Workers Compensation',
     'LABOR', 'INDIRECT', 'FRINGE', None,
     1, 'FAR31-201-2', None,
     'Workers compensation insurance premiums.'),

    # ----------------------------------------------------------
    # OVERHEAD POOL
    # Allocated on direct labor dollars (or DL + fringe)
    # CAS 418: costs must have causal/beneficial relationship
    # to the direct labor base
    # ----------------------------------------------------------
    ('OH-001', '6200', 'Overhead — Indirect Labor',
     'LABOR', 'INDIRECT', 'OVERHEAD', None,
     1, 'FAR31-201-2', 'CAS418',
     'Labor not directly chargeable to contracts — '
     'supervision, indirect technical support.'),

    ('OH-002', '6201', 'Overhead — Indirect Materials',
     'MATERIAL', 'INDIRECT', 'OVERHEAD', None,
     1, 'FAR31-201-2', 'CAS418',
     'Supplies and materials not identifiable to a '
     'specific contract.'),

    ('OH-003', '6202', 'Overhead — Equipment Depreciation',
     'ODC', 'INDIRECT', 'OVERHEAD', None,
     1, 'FAR31-205-11', 'CAS418',
     'Depreciation on equipment used in contract performance. '
     'FAR 31.205-11 and CAS 409 govern depreciation methods.'),

    ('OH-004', '6203', 'Overhead — Computer and IT Costs',
     'ODC', 'INDIRECT', 'OVERHEAD', None,
     1, 'FAR31-201-2', 'CAS418',
     'IT costs allocated from IT service center '
     'to overhead pool via sequential closing.'),

    ('OH-005', '6204', 'Overhead — Training and Education',
     'ODC', 'INDIRECT', 'OVERHEAD', None,
     1, 'FAR31-205-44', 'CAS418',
     'Employee training costs benefiting contract performance. '
     'FAR 31.205-44: must document nexus to contract work.'),

    # ----------------------------------------------------------
    # G&A POOL
    # Allocated on TCI or value-added base per CAS 410
    # Covers company-wide management and administrative costs
    # ----------------------------------------------------------
    ('GNA-001', '6300', 'G&A — Executive Salaries (Allowable)',
     'LABOR', 'INDIRECT', 'GNA', None,
     1, 'FAR31-205-6', 'CAS410',
     'Executive compensation up to statutory cap. '
     'FAR 31.205-6(p): cap applies per person per year. '
     'Excess above cap goes to GNA-UA-001.'),

    ('GNA-002', '6301', 'G&A — Accounting and Finance',
     'LABOR', 'INDIRECT', 'GNA', None,
     1, 'FAR31-201-2', 'CAS410',
     'Accounting, finance, and cost accounting staff '
     'supporting company-wide operations.'),

    ('GNA-003', '6302', 'G&A — Legal Fees — Contract Matters',
     'ODC', 'INDIRECT', 'GNA', None,
     1, 'FAR31-205-33', 'CAS410',
     'Legal fees for contract disputes and compliance matters. '
     'FAR 31.205-33: must be documented with evidence of '
     'services rendered. Separate from lobbying legal fees.'),

    ('GNA-004', '6303', 'G&A — Human Resources',
     'LABOR', 'INDIRECT', 'GNA', None,
     1, 'FAR31-201-2', 'CAS410',
     'HR staff supporting all company employees.'),

    ('GNA-005', '6304', 'G&A — Facilities Costs',
     'ODC', 'INDIRECT', 'GNA', None,
     1, 'FAR31-201-2', 'CAS410',
     'Facilities costs allocated from Facilities service center '
     'to G&A pool via sequential closing.'),

    ('GNA-006', '6305', 'G&A — Insurance',
     'ODC', 'INDIRECT', 'GNA', None,
     1, 'FAR31-201-2', 'CAS410',
     'Corporate insurance — general liability, D&O, E&O.'),

    ('GNA-007', '6306', 'G&A — Selling Costs — Capabilities Briefs',
     'ODC', 'INDIRECT', 'GNA', None,
     1, 'FAR31-205-38', 'CAS410',
     'Allowable selling costs — capabilities brochures sent '
     'to contracting officers for specific procurements. '
     'FAR 31.205-38: must communicate technical capabilities, '
     'not general brand image.'),

    ('GNA-008', '6307', 'G&A — Technical Paper Presentations',
     'ODC', 'INDIRECT', 'GNA', None,
     1, 'FAR31-205-1', 'CAS410',
     'Allowable public relations — presenting technical work '
     'at professional conferences. FAR 31.205-1(d): '
     'document technical content and conference credentials.'),

    # ----------------------------------------------------------
    # IR&D POOL — Independent Research and Development
    # FAR 31.205-18 and CAS 420
    # Separate pool with negotiated ceiling
    # ----------------------------------------------------------
    ('IRD-001', '6400', 'IR&D — Research Labor',
     'LABOR', 'INDIRECT', 'IRD', None,
     1, 'FAR31-205-18', 'CAS420',
     'Labor on self-initiated research projects. '
     'Must document DoD relevance per DFARS 231.205-18. '
     'Not tied to a specific contract solicitation.'),

    ('IRD-002', '6401', 'IR&D — Research Materials and ODCs',
     'ODC', 'INDIRECT', 'IRD', None,
     1, 'FAR31-205-18', 'CAS420',
     'Materials and ODCs consumed in IR&D projects. '
     'Track at project level for DCAA scrutiny.'),

    # ----------------------------------------------------------
    # B&P POOL — Bid and Proposal
    # FAR 31.205-18 and CAS 420
    # Separate pool with separate negotiated ceiling
    # ----------------------------------------------------------
    ('BP-001', '6500', 'B&P — Proposal Labor',
     'LABOR', 'INDIRECT', 'BP', None,
     1, 'FAR31-205-18', 'CAS420',
     'Labor preparing bids and proposals for specific '
     'government solicitations. Tied to specific RFP/RFQ. '
     'Must be separate from IR&D — different ceilings apply.'),

    ('BP-002', '6501', 'B&P — Proposal ODCs',
     'ODC', 'INDIRECT', 'BP', None,
     1, 'FAR31-205-18', 'CAS420',
     'ODCs for proposal preparation — printing, graphics, '
     'consultants engaged specifically for proposal work.'),

    # ----------------------------------------------------------
    # SERVICE CENTER ACCOUNTS
    # IT Service Center — closes first per sequential method
    # ----------------------------------------------------------
    ('SC-IT-001', '6600', 'IT SC — Staff Labor',
     'LABOR', 'INDIRECT', 'SERVICE_CENTER', 'SC-IT',
     1, 'FAR31-201-2', 'CAS418',
     'IT department labor. Allocated to other pools and '
     'contracts based on user count per CAS 418.'),

    ('SC-IT-002', '6601', 'IT SC — Hardware and Software',
     'ODC', 'INDIRECT', 'SERVICE_CENTER', 'SC-IT',
     1, 'FAR31-201-2', 'CAS418',
     'IT equipment and software licenses. Allocated '
     'based on user count.'),

    # Facilities Service Center — closes second
    ('SC-FAC-001', '6700', 'Facilities SC — Rent and Lease',
     'ODC', 'INDIRECT', 'SERVICE_CENTER', 'SC-FAC',
     1, 'FAR31-201-2', 'CAS418',
     'Office space rent and lease costs. Allocated '
     'based on square footage per CAS 418.'),

    ('SC-FAC-002', '6701', 'Facilities SC — Utilities',
     'ODC', 'INDIRECT', 'SERVICE_CENTER', 'SC-FAC',
     1, 'FAR31-201-2', 'CAS418',
     'Electricity, water, HVAC. Allocated on square footage.'),

    ('SC-FAC-003', '6702', 'Facilities SC — Maintenance',
     'ODC', 'INDIRECT', 'SERVICE_CENTER', 'SC-FAC',
     1, 'FAR31-201-2', 'CAS418',
     'Building and equipment maintenance costs.'),

    # ----------------------------------------------------------
    # UNALLOWABLE ACCOUNTS — FAR 31.201-6 and CAS 405
    # These accounts are the sequestration mechanism
    # Costs coded here NEVER flow into billable pools
    # ----------------------------------------------------------
    ('UA-001', '9100', 'UNALLOWABLE — Entertainment',
     'ODC', 'UNALLOWABLE', 'NONE', None,
     0, 'FAR31-205-14', None,
     'Resort retreats, golf, spa, sports tickets, '
     'holiday parties, client appreciation dinners. '
     'FAR 31.205-14: expressly unallowable regardless '
     'of business purpose or label.'),

    ('UA-002', '9101', 'UNALLOWABLE — Advertising and Brand Marketing',
     'ODC', 'UNALLOWABLE', 'NONE', None,
     0, 'FAR31-205-1', None,
     'Brand awareness campaigns, image advertising, '
     'trade show booths, sponsorships. '
     'FAR 31.205-1: unallowable if designed to promote '
     'name recognition rather than technical capabilities.'),

    ('UA-003', '9102', 'UNALLOWABLE — Lobbying and Political Activity',
     'ODC', 'UNALLOWABLE', 'NONE', None,
     0, 'FAR31-205-22', None,
     'Lobbying firm fees, PAC contributions, government '
     'affairs staff lobbying time, issue advocacy. '
     'FAR 31.205-22: expressly unallowable.'),

    ('UA-004', '9103', 'UNALLOWABLE — Executive Comp Above Cap',
     'LABOR', 'UNALLOWABLE', 'NONE', None,
     0, 'FAR31-205-6p', None,
     'Executive compensation exceeding the NDAA statutory cap. '
     'FAR 31.205-6(p): cap applies per person per year. '
     'Excess is a company cost, not government-reimbursable.'),

    ('UA-005', '9104', 'UNALLOWABLE — Personal Legal Defense',
     'ODC', 'UNALLOWABLE', 'NONE', None,
     0, 'FAR31-205-47', None,
     'Legal fees defending executives in personal matters. '
     'FAR 31.205-47: unallowable — does not benefit '
     'government contract performance.'),

    ('UA-006', '9105', 'UNALLOWABLE — Legal Fees — Lobbying Matters',
     'ODC', 'UNALLOWABLE', 'NONE', None,
     0, 'FAR31-205-22', None,
     'Legal fees related to lobbying activity. '
     'FAR 31.205-22: lobbying is expressly unallowable '
     'regardless of how the legal engagement is labeled.'),

    ('UA-007', '9106', 'UNALLOWABLE — IR&D Costs Above Ceiling',
     'ODC', 'UNALLOWABLE', 'NONE', None,
     0, 'FAR31-205-18', 'CAS420',
     'IR&D costs exceeding the negotiated ceiling. '
     'FAR 31.205-18: ceiling is a hard cap — excess is '
     'company investment, not government-reimbursable. '
     'Cannot be shifted to B&P pool.'),

    ('UA-008', '9107', 'UNALLOWABLE — Fines and Penalties',
     'ODC', 'UNALLOWABLE', 'NONE', None,
     0, 'FAR31-201-2', None,
     'Government fines, penalties, and interest charges. '
     'Unallowable — company bears consequences of '
     'non-compliance, not the government.'),
]

cursor.executemany('''
    INSERT OR REPLACE INTO chart_of_accounts VALUES
    (?,?,?,?,?,?,?,?,?,?,?)
''', accounts)

conn.commit()

print(f"  Inserted {len(accounts)} GL accounts")

# ------------------------------------------------------------------
# Verification queries — the kind DCAA would run
# ------------------------------------------------------------------

print("\n" + "=" * 65)
print("  CHART OF ACCOUNTS — SUMMARY BY POOL")
print("=" * 65)

cursor.execute('''
    SELECT
        c.pool,
        c.cost_type,
        COUNT(*)            AS accounts,
        SUM(c.allowable_flag) AS allowable,
        COUNT(*) - SUM(c.allowable_flag) AS unallowable
    FROM chart_of_accounts c
    GROUP BY c.pool, c.cost_type
    ORDER BY c.cost_type, c.pool
''')

print(f"\n  {'Pool':<20} {'Type':<15} "
      f"{'Accounts':>8} {'Allowable':>10} {'Unallowable':>12}")
print("  " + "-" * 65)
for row in cursor.fetchall():
    print(f"  {row[0]:<20} {row[1]:<15} "
          f"{row[2]:>8} {row[3]:>10} {row[4]:>12}")

print("\n" + "=" * 65)
print("  UNALLOWABLE ACCOUNTS WITH FAR CITATIONS")
print("=" * 65)

cursor.execute('''
    SELECT
        c.account_number,
        c.account_name,
        f.far_section
    FROM chart_of_accounts c
    JOIN far_citations f ON c.far_citation_id = f.citation_id
    WHERE c.allowable_flag = 0
    ORDER BY c.account_number
''')

print()
for row in cursor.fetchall():
    print(f"  {row[0]}  {row[1][:45]:<45}  {row[2]}")

print("\n" + "=" * 65)
print(f"  Total accounts: {len(accounts)}")
print(f"  Unallowable accounts: "
      f"{sum(1 for a in accounts if a[7] == 0)}")
print(f"  Allowable accounts: "
      f"{sum(1 for a in accounts if a[7] == 1)}")
print("=" * 65)

conn.close()