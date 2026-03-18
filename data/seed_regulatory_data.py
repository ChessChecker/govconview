import sqlite3

# ------------------------------------------------------------------
# seed_regulatory_data.py
# Purpose: Populate FAR and CAS reference tables with real
#          regulatory content from FAR Part 31 and CAS standards
# This data is the compliance backbone of the entire system
# Every unallowable transaction will trace back to a row here
# ------------------------------------------------------------------

DB_PATH = r'C:\Users\gtbru\GovCon\data\govcon.db'
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# ------------------------------------------------------------------
# FAR CITATIONS — FAR Part 31 Selected Costs
# These are the rules that determine what the government
# will and won't reimburse on cost-type contracts
# ------------------------------------------------------------------

far_citations = [
    (
        'FAR31-201-2',
        'FAR 31.201-2',
        'Determining allowability',
        'CONDITIONAL',
        'A cost is allowable only if it is reasonable, allocable, '
        'complies with CAS or GAAP, complies with contract terms, '
        'and is not specifically unallowable under FAR 31.205.',
        'All costs — this is the threshold test every cost must pass',
        'Costs that pass the reasonable and allocable tests but fail '
        'the selected costs list at FAR 31.205',
        'Walk me through how you determine whether a cost is allowable '
        'under a cost-plus government contract.'
    ),
    (
        'FAR31-201-6',
        'FAR 31.201-6',
        'Accounting for unallowable costs',
        'UNALLOWABLE',
        'Unallowable costs must be identified and excluded from any '
        'billing, claim, or proposal. They must be segregated in the '
        'accounting system — not just noted in a memo.',
        'Any cost determined unallowable under FAR 31.205',
        'Commingling allowable and unallowable costs in the same GL '
        'account; failing to segregate before billing',
        'How do you ensure unallowable costs do not make it into '
        'your indirect rate pools?'
    ),
    (
        'FAR31-205-1',
        'FAR 31.205-1',
        'Public relations and advertising costs',
        'CONDITIONAL',
        'Advertising costs are unallowable except for help-wanted ads '
        'and ads required by contract. Public relations costs are '
        'allowable only when they communicate factual information about '
        'the contractor\'s capabilities or disseminate technical findings.',
        'Brand awareness campaigns, image advertising, trade show booths, '
        'sponsorships, promotional materials',
        'Marketing costs labeled as business development or public '
        'relations to manufacture allowability',
        'How do you distinguish between allowable marketing costs and '
        'unallowable advertising under FAR?'
    ),
    (
        'FAR31-205-6',
        'FAR 31.205-6',
        'Compensation for personal services',
        'CONDITIONAL',
        'Compensation is allowable to the extent it is reasonable for '
        'the work performed and consistent with established policy. '
        'Section (p) caps allowable senior executive compensation '
        'at the statutory amount set annually by the NDAA.',
        'Salaries, bonuses, deferred compensation, benefits, '
        'executive compensation above the statutory cap',
        'Applying one aggregate cap instead of per-person; '
        'not updating the cap annually when NDAA is passed',
        'How have you handled executive compensation in your indirect '
        'cost pools and what controls do you have around the statutory cap?'
    ),
    (
        'FAR31-205-6p',
        'FAR 31.205-6(p)',
        'Executive compensation cap',
        'CONDITIONAL',
        'Allowable compensation for senior executives of large '
        'contractors is capped at the benchmark compensation amount '
        'established by the Office of Federal Procurement Policy '
        'and updated annually in the NDAA. Cap applies per person '
        'per year, not to the aggregate pool.',
        'CEO, CFO, COO, and the top five most highly compensated '
        'employees at the contractor level',
        'Using prior year cap amount; applying cap to aggregate '
        'rather than per person; missing deferred comp in total',
        'What happens if you have been billing using provisional rates '
        'that include above-cap executive comp?'
    ),
    (
        'FAR31-205-11',
        'FAR 31.205-11',
        'Depreciation',
        'CONDITIONAL',
        'Depreciation on assets used in contract performance is '
        'allowable using the method used for financial accounting '
        'purposes if it is consistent and follows GAAP. '
        'CAS 409 governs depreciation for CAS-covered contractors.',
        'Equipment depreciation, building depreciation, '
        'leasehold improvements',
        'Accelerated depreciation for financial statement purposes '
        'being applied to government contracts without adjustment; '
        'depreciation on assets not used in contract performance',
        'How do you handle depreciation in your indirect cost pools '
        'and what is the CAS requirement?'
    ),
    (
        'FAR31-205-14',
        'FAR 31.205-14',
        'Entertainment costs',
        'UNALLOWABLE',
        'Costs of amusement, diversion, social activities, and '
        'related costs are expressly unallowable regardless of '
        'business purpose or whether they occur during a legitimate '
        'business event.',
        'Resort retreats, golf outings, spa days, sports tickets, '
        'holiday parties, client appreciation dinners, '
        'team building events at entertainment venues',
        'Labeling entertainment as strategic planning, training, '
        'or business development to manufacture allowability; '
        'allowing entertainment costs to sit in indirect pools',
        'Your VP wants to charge a resort retreat to a cost-plus '
        'contract as a strategic planning session. What do you do?'
    ),
    (
        'FAR31-205-18',
        'FAR 31.205-18',
        'Independent research and development and bid and proposal costs',
        'CONDITIONAL',
        'IR&D and B&P costs are allowable up to negotiated ceilings. '
        'IR&D is self-initiated research not required by contract. '
        'B&P is the cost of preparing bids and proposals. '
        'They must be in separate pools with separate ceilings. '
        'DFARS 231.205-18 requires DoD relevance for IR&D.',
        'Research projects, white papers, technology investments, '
        'proposal preparation labor, proposal subcontractors',
        'Splitting IR&D costs across pools to avoid ceiling; '
        'misclassifying B&P as IR&D; no project-level tracking',
        'Walk me through how you manage IR&D and B&P in your '
        'indirect cost structure around ceiling compliance.'
    ),
    (
        'FAR31-205-22',
        'FAR 31.205-22',
        'Lobbying and political activity costs',
        'UNALLOWABLE',
        'Costs associated with attempting to influence federal or '
        'state legislation, regulatory rulemaking, or political '
        'elections are expressly unallowable. This includes '
        'lobbying firms, PAC contributions, and grassroots campaigns.',
        'Lobbying firm retainers, political contributions, '
        'government affairs staff time spent on lobbying, '
        'PAC donations, issue advocacy campaigns',
        'Coding lobbying legal fees as general legal services; '
        'treating government relations staff as overhead without '
        'segregating their lobbying time',
        'How do you handle legal fees that are partially for '
        'lobbying and partially for allowable contract matters?'
    ),
    (
        'FAR31-205-33',
        'FAR 31.205-33',
        'Professional and consultant service costs',
        'CONDITIONAL',
        'Allowable if the services are necessary, rendered by '
        'qualified personnel, supported by documentation of the '
        'work performed, and the cost is reasonable. Requires '
        'written agreement and evidence of services actually rendered.',
        'Legal fees, accounting fees, management consultants, '
        'technical experts, outside counsel',
        'Consulting fees without documented deliverables; '
        'related-party consulting at above-market rates; '
        'personal legal defense coded as corporate legal',
        'How do you document consultant costs to survive DCAA scrutiny?'
    ),
    (
        'FAR31-205-38',
        'FAR 31.205-38',
        'Selling costs',
        'CONDITIONAL',
        'Costs of selling products or services are allowable when '
        'they are allocable to government work and represent '
        'legitimate selling activity such as communicating technical '
        'capabilities to contracting officers for specific procurements.',
        'Capabilities brochures sent to contracting officers, '
        'proposal-related selling costs, technical marketing',
        'Treating general brand marketing as selling costs; '
        'including commercial selling costs in government rate pools',
        'How do you distinguish between allowable selling costs '
        'and unallowable advertising?'
    ),
    (
        'FAR31-205-44',
        'FAR 31.205-44',
        'Training and education costs',
        'CONDITIONAL',
        'Training costs are allowable when they benefit the '
        'performance of government contracts. Must have documented '
        'learning objectives tied to contract performance. '
        'Training at resort venues with entertainment elements '
        'requires careful cost separation.',
        'Technical training, professional certification, '
        'tuition reimbursement, conference attendance',
        'Labeling entertainment retreats as training; '
        'training costs without documented nexus to contract work',
        'When does a training event become entertainment '
        'under FAR and how do you handle mixed-purpose events?'
    ),
    (
        'FAR31-205-47',
        'FAR 31.205-47',
        'Costs related to legal and other proceedings',
        'CONDITIONAL',
        'Legal costs are allowable when they relate to contract '
        'performance. Costs of defending against government claims, '
        'False Claims Act proceedings, and personal legal matters '
        'of employees are unallowable. Must be segregated by matter.',
        'Contract dispute legal fees, employment litigation, '
        'regulatory compliance legal costs',
        'Commingling allowable contract dispute fees with '
        'unallowable personal defense or lobbying legal fees',
        'You discover legal fees in your G&A pool that are a mix '
        'of allowable and unallowable. Billing is due in 72 hours. '
        'What do you do?'
    ),
]

cursor.executemany('''
    INSERT OR REPLACE INTO far_citations VALUES
    (?,?,?,?,?,?,?,?)
''', far_citations)

print(f"  Inserted {len(far_citations)} FAR citations")

# ------------------------------------------------------------------
# CAS CITATIONS — Cost Accounting Standards
# Apply to contractors with CAS-covered contracts
# (generally >$2M in covered contracts)
# ------------------------------------------------------------------

cas_citations = [
    (
        'CAS401',
        'CAS 401',
        'Consistency in estimating, accumulating, and reporting costs',
        'Practices used in estimating costs for proposals must be '
        'consistent with practices used in accumulating and reporting '
        'actual costs on contracts.',
        'If overhead is estimated at 120% of direct labor for proposals, '
        'the same base must be used when accumulating actual overhead. '
        'Inconsistency between estimating and actual practices is a '
        'CAS 401 violation.',
        'Using different allocation bases in proposals versus actuals; '
        'changing cost accumulation methods mid-contract without '
        'disclosure',
        'Proposals submitted with rate structures different from '
        'actual accounting system structure'
    ),
    (
        'CAS402',
        'CAS 402',
        'Consistency in allocating costs incurred for the same purpose',
        'Each type of cost must be allocated only once and only on '
        'one basis to any contract or cost objective. A cost cannot '
        'be both a direct cost on one contract and part of an '
        'indirect pool allocated to all contracts.',
        'If engineering labor is charged direct on Contract A, '
        'engineering labor of the same type must be charged direct '
        'on all contracts — it cannot be indirect for some and '
        'direct for others.',
        'Selectively charging certain costs direct to high-ceiling '
        'contracts while treating identical costs as indirect on '
        'other contracts',
        'Inconsistent direct vs indirect cost treatment across '
        'contracts of the same type'
    ),
    (
        'CAS403',
        'CAS 403',
        'Allocation of home office expenses to segments',
        'Home office expenses must be allocated to segments on a '
        'basis that reflects the beneficial or causal relationship '
        'between the home office activity and the segment receiving '
        'the allocation.',
        'Three-factor formula using payroll, operating revenue, and '
        'net book value of assets is the CAS 403 default. Residual '
        'home office expenses use a three-factor or similar formula.',
        'Allocating all home office costs on a single factor; '
        'not separately identifying home office residual expenses',
        'Home office allocation methodology and whether segments '
        'receive appropriate charges'
    ),
    (
        'CAS405',
        'CAS 405',
        'Accounting for unallowable costs',
        'Unallowable costs must be identified and excluded from '
        'any billing, claim, or proposal. The accounting system '
        'must be capable of identifying unallowable costs at the '
        'time they are incurred.',
        'Unallowable costs must be in separate GL accounts — not '
        'just identified in a spreadsheet at audit time. The system '
        'must flag them before they enter indirect pools.',
        'Identifying unallowable costs only at month-end or audit; '
        'commingling allowable and unallowable in same GL account',
        'Whether accounting system identifies unallowable costs '
        'at point of entry or only at billing/audit time'
    ),
    (
        'CAS406',
        'CAS 406',
        'Cost accounting period',
        'Contractors must use the same cost accounting period for '
        'accumulating and allocating costs as used for financial '
        'reporting. Changes require disclosure and may require '
        'equitable adjustment.',
        'If fiscal year is October-September, indirect rates must '
        'be calculated on that same period — not calendar year — '
        'for consistency with financial statements.',
        'Changing cost accounting period without disclosure; '
        'using different periods for different pools',
        'Cost accounting period consistency between financial '
        'statements and government contract billing'
    ),
    (
        'CAS410',
        'CAS 410',
        'Allocation of business unit G&A expenses to final cost objectives',
        'G&A expenses must be allocated using a base that represents '
        'the total activity of the business unit. Total cost input '
        'is the preferred base. Value-added base is permitted when '
        'material and subcontract costs distort the allocation.',
        'TCI base: all costs including DL, fringe, overhead, '
        'materials, subcontracts, ODCs. Value-added base: excludes '
        'DM and subcontracts when they are large relative to labor. '
        'Single element base (DL only) is rarely appropriate.',
        'Using direct labor only as G&A base when significant '
        'material or subcontract costs exist; switching bases '
        'without disclosure to gain rate advantage',
        'Which G&A allocation base do you use and how did you '
        'determine it was the most appropriate under CAS 410?'
    ),
    (
        'CAS412',
        'CAS 412',
        'Composition and measurement of pension cost',
        'Pension costs must be measured, assigned to cost accounting '
        'periods, and allocated to cost objectives in accordance with '
        'actuarial cost methods consistently applied.',
        'Pension costs are allocated to the period in which they '
        'are assignable under the actuarial method. Unfunded '
        'pension liabilities must be tracked and disclosed.',
        'Using funding as the measure of pension cost rather than '
        'actuarial assignment; inconsistent actuarial methods',
        'Pension cost assignment periods and whether actuarial '
        'assumptions are reasonable and consistently applied'
    ),
    (
        'CAS418',
        'CAS 418',
        'Allocation of direct and indirect costs',
        'Costs in an indirect pool must have a similar beneficial '
        'or causal relationship to the allocation base. Service '
        'centers must allocate based on actual consumption. '
        'Sequential closing method must be used when service '
        'centers exist.',
        'Overhead pool allocated on direct labor dollars because '
        'overhead costs are caused by labor activity. Facilities '
        'allocated on square footage because space consumption '
        'drives facilities costs. Sequential closing: close IT '
        'before Facilities before G&A.',
        'Using a single overhead pool when materially different '
        'cost groups exist; not using sequential closing for '
        'service centers; allocation base that does not reflect '
        'actual consumption',
        'Walk me through how you structure indirect cost pools '
        'and service centers and how you apply sequential closing.'
    ),
    (
        'CAS420',
        'CAS 420',
        'Accounting for independent research and development '
        'and bid and proposal costs',
        'IR&D and B&P costs must be accumulated in separate cost '
        'pools and allocated to all cost objectives based on the '
        'same base used for G&A. Ceilings are negotiated separately '
        'for each pool.',
        'IR&D pool allocated to all contracts via G&A-type base. '
        'B&P pool allocated separately. Neither pool can absorb '
        'the other\'s ceiling overrun.',
        'Combining IR&D and B&P in one pool; shifting IR&D overrun '
        'to B&P pool; no project-level tracking of IR&D activities',
        'How do you manage IR&D and B&P ceilings and what happens '
        'when you are trending toward an overrun mid-year?'
    ),
]

cursor.executemany('''
    INSERT OR REPLACE INTO cas_citations VALUES
    (?,?,?,?,?,?,?)
''', cas_citations)

print(f"  Inserted {len(cas_citations)} CAS citations")

conn.commit()

# ------------------------------------------------------------------
# Verify with a joined query showing the regulatory framework
# ------------------------------------------------------------------

print("\n" + "=" * 65)
print("  REGULATORY FRAMEWORK LOADED")
print("=" * 65)

print("\n  FAR PART 31 — SELECTED COSTS BY ALLOWABILITY")
print("  " + "-" * 55)

cursor.execute('''
    SELECT
        far_section,
        title,
        allowability
    FROM far_citations
    ORDER BY allowability, far_section
''')

for row in cursor.fetchall():
    flag = "X" if row[2] == 'UNALLOWABLE' else (
           "?" if row[2] == 'CONDITIONAL' else "OK")
    print(f"  [{flag}]  {row[0]:<20} {row[1]}")

print("\n  CAS STANDARDS")
print("  " + "-" * 55)

cursor.execute('''
    SELECT cas_standard, title
    FROM cas_citations
    ORDER BY cas_standard
''')

for row in cursor.fetchall():
    print(f"  {row[0]:<12} {row[1]}")

print("\n" + "=" * 65)
print(f"  Total FAR citations: {len(far_citations)}")
print(f"  Total CAS citations: {len(cas_citations)}")
print("=" * 65)

conn.close()

