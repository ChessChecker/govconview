SELECT
    t.amount,
    t.vendor,
    t.description,
    t.flag_reason,
    c.account_name,
    f.far_section,
    f.title
FROM transactions t
JOIN chart_of_accounts c ON t.account_id = c.account_id
JOIN far_citations f     ON c.far_citation_id = f.citation_id
WHERE c.allowable_flag = 0
ORDER BY t.amount DESC;
