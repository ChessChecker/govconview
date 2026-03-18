SELECT
    CASE WHEN c.cost_type = 'UNALLOWABLE' 
         THEN 'UNALLOWABLE'
         ELSE c.pool END                                           AS pool,
    COUNT(t.transaction_id)                                        AS transactions,
    SUM(CASE WHEN c.allowable_flag = 1 THEN t.amount ELSE 0 END)  AS allowable_costs,
    SUM(CASE WHEN c.allowable_flag = 0 THEN t.amount ELSE 0 END)  AS unallowable_costs,
    SUM(t.amount)                                                  AS total_costs
FROM transactions t
JOIN chart_of_accounts c ON t.account_id = c.account_id
WHERE c.cost_type != 'DIRECT'
GROUP BY CASE WHEN c.cost_type = 'UNALLOWABLE' 
              THEN 'UNALLOWABLE' 
              ELSE c.pool END
ORDER BY allowable_costs DESC;
