SELECT 
    t.account_id,
    c.account_name,
    SUM(t.amount) AS total_labor
FROM transactions t
JOIN chart_of_accounts c ON t.account_id = c.account_id
WHERE c.pool = 'DIRECT'
AND   c.cost_element = 'LABOR'
GROUP BY t.account_id, c.account_name;
