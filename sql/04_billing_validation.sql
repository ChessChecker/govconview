SELECT
    t.transaction_id,
    t.vendor,
    t.amount,
    t.description,
    t.flag_reason,
    f.far_section,
    t.amount * 3                AS fca_treble_damages
FROM transactions t
JOIN chart_of_accounts c ON t.account_id = c.account_id
JOIN far_citations f     ON c.far_citation_id = f.citation_id
WHERE t.false_claims_risk = 1
ORDER BY t.amount DESC;
