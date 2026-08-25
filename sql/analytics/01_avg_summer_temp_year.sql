-- Average summer temperature by city, per year
SELECT 
    city, 
    ROUND(AVG(mean_temp), 2)        AS avg_summer_temp,
    EXTRACT(YEAR FROM day)::int     AS yr,
    COUNT(*)                        AS days_observed
FROM daily_weather
WHERE EXTRACT(MONTH FROM day) BETWEEN 6 and 8
GROUP BY city, yr
HAVING count(*) >= 90
ORDER BY city, yr;