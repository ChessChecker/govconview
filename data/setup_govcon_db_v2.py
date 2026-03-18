import sqlite3
import os

# ------------------------------------------------------------------
# setup_govcon_db_v2.py
# Purpose: Complete GovCon database schema with service centers,
#          sequential closing, dual G&A base, CAS citations
# Concepts: FAR 31.203, FAR 31.205, CAS 410, CAS 418,
#           Sequential closing method, service center allocation
# ------------------------------------------------------------------

DB_PATH = r'C:\Users\gtbru\GovCon\data\govcon.db'

# Drop existing database and rebuild clean
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# ------------------------------------------------------------------
# TABLE 1: far_citations
# FAR Part 31 selected costs — the regulatory backbone
# Every unallowable account traces to a row here
# Built first so foreign keys work correctly
# ------------------------------------------------------------------
cursor.execute('''
    CREATE TABLE IF NOT EXISTS far_citations (
        citation_id         TEXT PRIMARY KEY,
        far_section         TEXT NOT NULL,
        title               TEXT NOT NULL,
        allowability        TEXT,   -- ALLOWABLE, UNALLOWABLE, CONDITIONAL
        summary             TEXT,
        common_examples     TEXT,
        red_flags           TEXT,
        interview_question  TEXT
    )
''')

# ------------------------------------------------------------------
# TABLE 2: cas_citations
# CAS standards governing cost accounting practices
# CAS 401-420 — applies to large contractors
# ------------------------------------------------------------------
cursor.execute('''
    CREATE TABLE IF NOT EXISTS cas_citations (
        citation_id         TEXT PRIMARY KEY,
        cas_standard        TEXT NOT NULL,  -- e.g. CAS 410
        title               TEXT NOT NULL,
        requirement         TEXT,
        allocation_guidance TEXT,
        common_violations   TEXT,
        dcaa_focus_areas    TEXT
    )
''')

# ------------------------------------------------------------------
# TABLE 3: chart_of_accounts
# GL accounts with FAR classification at point of creation
# FAR 31.201-6: unallowable costs must be identified and
# segregated in the accounting system
# ------------------------------------------------------------------
cursor.execute('''
    CREATE TABLE IF NOT EXISTS chart_of_accounts (
        account_id          TEXT PRIMARY KEY,
        account_number      TEXT NOT NULL,
        account_name        TEXT NOT NULL,
        cost_element        TEXT,   -- LABOR, ODC, MATERIAL, SUBK, OTHER
        cost_type           TEXT,   -- DIRECT, INDIRECT, UNALLOWABLE
        pool                TEXT,   -- FRINGE, OVERHEAD, GNA, IRD, BP,
                                    -- SERVICE_CENTER, DIRECT, NONE
        service_center_id   TEXT,   -- NULL if not a service center
        allowable_flag      INTEGER, -- 1=allowable, 0=unallowable
        far_citation_id     TEXT,   -- FK to far_citations
        cas_citation_id     TEXT,   -- FK to cas_citations
        notes               TEXT,
        FOREIGN KEY (far_citation_id) REFERENCES far_citations(citation_id),
        FOREIGN KEY (cas_citation_id) REFERENCES cas_citations(citation_id)
    )
''')

# ------------------------------------------------------------------
# TABLE 4: service_centers
# Pools that allocate based on actual usage consumption
# CAS 418 — allocation must reflect causal/beneficial relationship
# Sequential closing order determines allocation sequence
# ------------------------------------------------------------------
cursor.execute('''
    CREATE TABLE IF NOT EXISTS service_centers (
        service_center_id   TEXT PRIMARY KEY,
        name                TEXT NOT NULL,
        description         TEXT,
        allocation_unit     TEXT,   -- USERS, SQ_FT, HOURS, PAGES
        closing_sequence    INTEGER, -- Lower number closes first
        fiscal_year         INTEGER,
        total_cost          REAL,   -- Before any allocations in
        allocated_in        REAL,   -- Costs received from other SCs
        total_pool          REAL,   -- total_cost + allocated_in
        cas_citation_id     TEXT,
        FOREIGN KEY (cas_citation_id) REFERENCES cas_citations(citation_id)
    )
''')

# ------------------------------------------------------------------
# TABLE 5: service_center_usage
# Records consumption of each service center by recipient
# This drives the sequential closing allocation math
# ------------------------------------------------------------------
cursor.execute('''
    CREATE TABLE IF NOT EXISTS service_center_usage (
        usage_id            TEXT PRIMARY KEY,
        fiscal_year         INTEGER,
        billing_period      TEXT,
        service_center_id   TEXT,   -- Which SC is being consumed
        recipient_type      TEXT,   -- SERVICE_CENTER, POOL, CONTRACT
        recipient_id        TEXT,   -- SC id, pool name, or contract id
        usage_amount        REAL,   -- Units consumed (users, sq ft etc)
        usage_pct           REAL,   -- Computed: this recipient / total
        allocated_cost      REAL,   -- Computed: usage_pct * SC total
        FOREIGN KEY (service_center_id)
            REFERENCES service_centers(service_center_id)
    )
''')

# ------------------------------------------------------------------
# TABLE 6: contracts
# Active contract portfolio
# Contract type determines cost recoverability rules
# ------------------------------------------------------------------
cursor.execute('''
    CREATE TABLE IF NOT EXISTS contracts (
        contract_id         TEXT PRIMARY KEY,
        contract_number     TEXT NOT NULL,
        contract_name       TEXT,
        contract_type       TEXT,   -- CPFF, CPAF, TM, FFP, IDIQ
        agency              TEXT,
        period_start        TEXT,
        period_end          TEXT,
        ceiling_amount      REAL,
        funded_amount       REAL,
        direct_labor_budget REAL,
        status              TEXT,
        co_name             TEXT,
        dcaa_audit_flag     INTEGER,
        large_subk_flag     INTEGER -- 1=large subK, affects G&A base
    )
''')

# ------------------------------------------------------------------
# TABLE 7: transactions
# Every financial transaction with automatic FAR classification
# via account_id foreign key
# ------------------------------------------------------------------
cursor.execute('''
    CREATE TABLE IF NOT EXISTS transactions (
        transaction_id      TEXT PRIMARY KEY,
        transaction_date    TEXT,
        fiscal_year         INTEGER,
        billing_period      TEXT,
        vendor              TEXT,
        description         TEXT,
        account_id          TEXT,
        contract_id         TEXT,   -- NULL for indirect costs
        amount              REAL,
        submitted_by        TEXT,
        approved_by         TEXT,
        flagged             INTEGER, -- 1=needs review
        flag_reason         TEXT,
        false_claims_risk   INTEGER, -- 1=FCA exposure if billed
        FOREIGN KEY (account_id)
            REFERENCES chart_of_accounts(account_id),
        FOREIGN KEY (contract_id)
            REFERENCES contracts(contract_id)
    )
''')

# ------------------------------------------------------------------
# TABLE 8: indirect_pools
# Running pool balances after sequential closing
# CAS 418 — pool costs must have similar causal/beneficial
# relationship to allocation base
# ------------------------------------------------------------------
cursor.execute('''
    CREATE TABLE IF NOT EXISTS indirect_pools (
        pool_id             TEXT PRIMARY KEY,
        pool_name           TEXT,
        fiscal_year         INTEGER,
        billing_period      TEXT,
        direct_costs        REAL,   -- From transactions
        sc_allocated_in     REAL,   -- From service center closing
        total_allowable     REAL,   -- direct + sc allocated
        unallowable_costs   REAL,   -- Sequestered per FAR 31.201-6
        allocation_base_tci REAL,   -- Total cost input base
        allocation_base_va  REAL,   -- Value added base
        allocation_base_dl  REAL,   -- Direct labor base
        rate_tci            REAL,   -- pool / TCI base
        rate_va             REAL,   -- pool / VA base
        rate_dl             REAL,   -- pool / DL base
        negotiated_ceiling  REAL,   -- IRD and BP only
        ceiling_variance    REAL,
        cas_citation_id     TEXT,
        FOREIGN KEY (cas_citation_id)
            REFERENCES cas_citations(citation_id)
    )
''')

# ------------------------------------------------------------------
# TABLE 9: executive_compensation
# Per-person comp vs statutory cap tracking
# FAR 31.205-6(p) — cap applies per person per year
# Cap updated annually in National Defense Authorization Act
# ------------------------------------------------------------------
cursor.execute('''
    CREATE TABLE IF NOT EXISTS executive_compensation (
        exec_id             TEXT PRIMARY KEY,
        exec_name           TEXT,
        title               TEXT,
        fiscal_year         INTEGER,
        base_salary         REAL,
        bonus               REAL,
        deferred_comp       REAL,
        benefits_value      REAL,
        total_compensation  REAL,
        statutory_cap       REAL,   -- Current NDAA cap
        allowable_comp      REAL,   -- MIN(total, cap)
        unallowable_excess  REAL,   -- MAX(0, total - cap)
        pool_assignment     TEXT,   -- Which pool this exec charges
        far_citation        TEXT    -- FAR 31.205-6(p)
    )
''')

# ------------------------------------------------------------------
# TABLE 10: indirect_rate_periods
# Provisional and final rate submissions to DCAA/ACO
# FAR 42.703-2 requires annual indirect cost proposals
# ------------------------------------------------------------------
cursor.execute('''
    CREATE TABLE IF NOT EXISTS indirect_rate_periods (
        rate_id             TEXT PRIMARY KEY,
        fiscal_year         INTEGER,
        period_type         TEXT,   -- PROVISIONAL, FINAL, FORWARD
        fringe_rate         REAL,
        overhead_rate_dl    REAL,   -- On direct labor base
        gna_rate_tci        REAL,   -- On TCI base
        gna_rate_va         REAL,   -- On value-added base
        ird_rate            REAL,   -- IR&D pool rate
        bp_rate             REAL,   -- B&P pool rate
        submission_date     TEXT,
        dcaa_approved       INTEGER,
        aco_name            TEXT,
        notes               TEXT
    )
''')

conn.commit()

# Verify schema
cursor.execute(
    "SELECT name FROM sqlite_master WHERE type='table' "
    "ORDER BY name"
)
tables = cursor.fetchall()

print("=" * 60)
print("  GOVCON DATABASE v2 INITIALIZED")
print("=" * 60)
for table in tables:
    cursor.execute(f"PRAGMA table_info({table[0]})")
    columns = cursor.fetchall()
    print(f"\n  {table[0].upper()} ({len(columns)} columns)")
    for col in columns:
        nullable = '' if col[3] else '  (nullable)'
        print(f"    {col[1]:<28} {col[2]}{nullable}")

print("\n" + "=" * 60)
print(f"  Tables created: {len(tables)}")
print(f"  Database: {DB_PATH}")
print("=" * 60)

conn.close()