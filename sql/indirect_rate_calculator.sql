-- ================================================================
-- Query: Indirect Rate Calculator
-- Purpose: Calculate fringe, overhead, and G&A rates sequentially
-- FAR Reference: FAR 31.203, FAR 42.703-2
-- CAS Reference: CAS 410, CAS 418
-- DCAA Use: Provisional rate calculation and final rate proposal
-- ================================================================

WITH

-- Step 1: Direct labor base
direct_labor AS (
    SELECT SUM(t.amount) AS total_dl
    FROM transactions t
    JOIN chart_of_accounts c ON t.account_id = c.account_id
    WHERE c.pool = 'DIRECT'
    AND   c.cost_element = 'LABOR'
    AND   c.allowable_flag = 1
),

-- Step 2: Fringe pool total
fringe_pool AS (
    SELECT SUM(t.amount) AS total_fringe
    FROM transactions t
    JOIN chart_of_accounts c ON t.account_id = c.account_id
    WHERE c.pool = 'FRINGE'
    AND   c.allowable_flag = 1
),

-- Step 3: Fringe rate and applied fringe
fringe_rate AS (
    SELECT
        d.total_dl,
        f.total_fringe,
        ROUND(f.total_fringe / d.total_dl, 4)       AS fringe_rate,
        ROUND(f.total_fringe / d.total_dl * 100, 2) AS fringe_rate_pct
    FROM direct_labor d, fringe_pool f
),

-- Step 4: Overhead pool — direct costs plus service center
-- allocations flow in here after sequential closing
-- For now using direct overhead transactions only
overhead_pool AS (
    SELECT SUM(t.amount) AS total_overhead
    FROM transactions t
    JOIN chart_of_accounts c ON t.account_id = c.account_id
    WHERE c.pool = 'OVERHEAD'
    AND   c.allowable_flag = 1
),

-- Step 5: Overhead base = DL + Fringe applied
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

-- Step 6: Overhead rate
overhead_rate AS (
    SELECT
        ob.*,
        ROUND(ob.total_overhead / ob.oh_base, 4)       AS oh_rate,
        ROUND(ob.total_overhead / ob.oh_base * 100, 2) AS oh_rate_pct
    FROM overhead_base ob
),

-- Step 7: G&A pool total
gna_pool AS (
    SELECT SUM(t.amount) AS total_gna
    FROM transactions t
    JOIN chart_of_accounts c ON t.account_id = c.account_id
    WHERE c.pool = 'GNA'
    AND   c.allowable_flag = 1
),

-- Step 8: Direct materials and subcontracts
-- Needed for both TCI and value-added base calculations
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

-- Step 9: G&A allocation bases
-- TCI = all allowable costs
-- Value-added = TCI minus direct materials and subcontracts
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
        -- TCI base
        ROUND(
            or2.total_dl +
            or2.total_fringe +
            or2.total_overhead +
            do2.direct_materials +
            do2.direct_subk +
            do2.direct_odc, 2
        ) AS tci_base,
        -- Value-added base excludes DM and SubK
        ROUND(
            or2.total_dl +
            or2.total_fringe +
            or2.total_overhead +
            do2.direct_odc, 2
        ) AS va_base
    FROM overhead_rate or2, gna_pool g, direct_other do2
)

-- Final output: complete rate schedule
SELECT
    gb.total_dl                                        AS direct_labor,
    gb.fringe_rate_pct                                 AS fringe_rate_pct,
    gb.oh_rate_pct                                     AS overhead_rate_pct,
    gb.tci_base                                        AS gna_base_tci,
    ROUND(gb.total_gna / gb.tci_base * 100, 2)        AS gna_rate_tci_pct,
    gb.va_base                                         AS gna_base_va,
    ROUND(gb.total_gna / gb.va_base * 100, 2)         AS gna_rate_va_pct,
    gb.direct_materials,
    gb.direct_subk,
    gb.total_gna                                       AS gna_pool_total
FROM gna_bases gb;