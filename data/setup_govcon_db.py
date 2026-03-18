import sqlite3
import os

# ------------------------------------------------------------------
# setup_govcon_db.py
# Purpose: Create the GovCon compliance database schema
# Concepts: Chart of accounts, cost pools, FAR Part 31 allowability,
#           CAS 410/418 allocation bases, indirect rate structure
# ------------------------------------------------------------------

DB_PATH = r'C:\Users\gtbru\GovCon\data\govcon.db'
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# ------------------------------------------------------------------
# TABLE 1: chart_of_accounts
# Every GL account with its FAR classification built in
# This is the enforcement mechanism — coding to an account
# automatically determines allowability and pool assignment
# FAR 31.201-6 requires unallowable costs be identified and
# segregated in the accounting system itself
# ------------------------------------------------------------------
cursor.execute('''
    CREATE TABLE IF NOT EXISTS chart_of_accounts (
        account_id          TEXT PRIMARY KEY,
        account_name        TEXT NOT NULL,
        cost_element        TEXT,   -- Labor, ODC, Material, SubK, Other
        cost_type           TEXT,   -- DIRECT, INDIRECT, UNALLOWABLE
        pool                TEXT,   -- FRINGE, OVERHEAD, GNA, DIRECT, NONE
        allocation_base     TEXT,   -- What base this pool uses
        allowable_flag      INTEGER, -- 1=allowable, 0=unallowable
        far_citation        TEXT,   -- Specific FAR 31.205-XX reference
        far_description     TEXT,   -- Plain English FAR rule
        cas_citation        TEXT,   -- Relevant CAS standard if any
        notes               TEXT    -- Guidance for coders
    )
''')

# ------------------------------------------------------------------
# TABLE 2: contracts
# Active contracts by type — drives billing rules
# Contract type determines which costs are recoverable
# FAR Part 16 governs contract types
# ------------------------------------------------------------------
cursor.execute('''
    CREATE TABLE IF NOT EXISTS contracts (
        contract_id         TEXT PRIMARY KEY,
        contract_number     TEXT NOT NULL,
        contract_name       TEXT,
        contract_type       TEXT,   -- CPFF, CPAF, TM, FFP, IDIQ
        agency              TEXT,
        period_of_perf_start TEXT,
        period_of_perf_end  TEXT,
        ceiling_amount      REAL,   -- Contract ceiling
        funded_amount       REAL,   -- Currently funded
        status              TEXT,   -- ACTIVE, CLOSED, SUSPENDED
        co_name             TEXT,   -- Contracting Officer
        dcaa_audit_flag     INTEGER -- 1=under audit, 0=not
    )
''')

# ------------------------------------------------------------------
# TABLE 3: transactions
# Every financial transaction with GL account coding
# The account_id foreign key ties every transaction to the
# chart of accounts — giving it automatic FAR classification
# ------------------------------------------------------------------
cursor.execute('''
    CREATE TABLE IF NOT EXISTS transactions (
        transaction_id      TEXT PRIMARY KEY,
        transaction_date    TEXT,
        vendor              TEXT,
        description         TEXT,
        account_id          TEXT,   -- Links to chart_of_accounts
        contract_id         TEXT,   -- NULL for indirect costs
        amount              REAL,
        submitted_by        TEXT,
        approved_by         TEXT,
        billing_period      TEXT,   -- YYYY-MM
        flagged             INTEGER, -- 1=needs review, 0=clean
        flag_reason         TEXT,
        FOREIGN KEY (account_id)  REFERENCES chart_of_accounts(account_id),
        FOREIGN KEY (contract_id) REFERENCES contracts(contract_id)
    )
''')

# ------------------------------------------------------------------
# TABLE 4: indirect_rate_periods
# Tracks provisional and final indirect rates by period
# DCAA requires rate submissions — FAR 42.703-2
# Provisional rates are used for billing during the year
# Final rates are negotiated after year-end actuals are known
# ------------------------------------------------------------------
cursor.execute('''
    CREATE TABLE IF NOT EXISTS indirect_rate_periods (
        rate_id             TEXT PRIMARY KEY,
        fiscal_year         INTEGER,
        period              TEXT,   -- PROVISIONAL, FINAL, FORWARD_PRICING
        fringe_rate         REAL,   -- % of direct labor dollars
        overhead_rate       REAL,   -- % of direct labor + fringe
        gna_rate            REAL,   -- % of total cost input
        submission_date     TEXT,
        dcaa_approved       INTEGER, -- 1=approved, 0=pending
        acо_name            TEXT,
        notes               TEXT
    )
''')

# ------------------------------------------------------------------
# TABLE 5: executive_compensation
# Per-person comp tracking against statutory cap
# FAR 31.205-6(p) — cap applies per person, per year
# Cap amount updated annually in NDAA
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
        benefits            REAL,
        total_compensation  REAL,   -- Computed: sum of above
        statutory_cap       REAL,   -- Current year NDAA cap
        allowable_comp      REAL,   -- Lesser of total or cap
        unallowable_excess  REAL,   -- total - cap if positive
        far_citation        TEXT    -- FAR 31.205-6(p)
    )
''')

# ------------------------------------------------------------------
# TABLE 6: indirect_pools
# Running pool balances by cost category
# CAS 418 — costs in a pool must have similar causal/
# beneficial relationship to the allocation base
# ------------------------------------------------------------------
cursor.execute('''
    CREATE TABLE IF NOT EXISTS indirect_pools (
        pool_id             TEXT PRIMARY KEY,
        pool_name           TEXT,   -- FRINGE, OVERHEAD, GNA, IRD, BP
        fiscal_year         INTEGER,
        billing_period      TEXT,
        allowable_costs     REAL,   -- Sum of allowable transactions
        unallowable_costs   REAL,   -- Sum of sequestered amounts
        allocation_base     REAL,   -- Base amount for rate calc
        allocation_base_type TEXT,  -- DL_DOLLARS, DL_HOURS, TCI, VA
        pool_rate           REAL,   -- allowable_costs / allocation_base
        negotiated_ceiling  REAL,   -- For IR&D and B&P pools
        ceiling_variance    REAL,   -- allowable_costs - ceiling
        cas_citation        TEXT
    )
''')

# ------------------------------------------------------------------
# TABLE 7: far_citations
# Reference table of FAR Part 31 selected costs
# This is the regulatory backbone — every unallowable
# account traces back to a row in this table
# ------------------------------------------------------------------
cursor.execute('''
    CREATE TABLE IF NOT EXISTS far_citations (
        citation_id         TEXT PRIMARY KEY,
        far_section         TEXT,   -- e.g. FAR 31.205-14
        title               TEXT,   -- e.g. Entertainment costs
        allowability        TEXT,   -- ALLOWABLE, UNALLOWABLE, CONDITIONAL
        summary             TEXT,   -- Plain English rule
        common_examples     TEXT,   -- What falls under this section
        red_flags           TEXT,   -- What DCAA looks for
        cas_link            TEXT    -- Related CAS standard if any
    )
''')

conn.commit()

# Verify
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()

print("=" * 55)
print("  GOVCON DATABASE INITIALIZED")
print("=" * 55)
for table in tables:
    cursor.execute(f"PRAGMA table_info({table[0]})")
    columns = cursor.fetchall()
    print(f"\n  {table[0].upper()} ({len(columns)} columns)")
    for col in columns:
        print(f"    {col[1]:<25} {col[2]}")
print("\n" + "=" * 55)
print(f"  Database: {DB_PATH}")
print("=" * 55)

conn.close()