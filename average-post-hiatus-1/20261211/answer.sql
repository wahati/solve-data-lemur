SELECT user_id, DATE(MAX(ps.post_date)) - DATE(MIN(ps.post_date)) AS days_between
FROM posts ps
WHERE ps.post_date >= '2021-01-01 00:00:00' AND ps.post_date < '2022-01-01 00:00:00'
GROUP BY user_id
HAVING COUNT(user_id) > 1