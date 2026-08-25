WITH summer AS (
    SELECT 
    city, 
    ROUND(AVG(mean_temp), 2)    AS avg_summer_temp,
    EXTRACT(YEAR FROM day)::int AS yr,
    COUNT(*)                    AS days_observed
    FROM daily_weather
    WHERE EXTRACT(MONTH FROM day) BETWEEN 6 and 8
    GROUP BY city, yr
    HAVING count(*) >= 90
    ORDER BY city, yr
)

-- regr_slop = regression slop of (X, Y) pairs
SELECT
    city,
    ROUND((regr_slope(avg_summer_temp, yr) * 10)::numeric, 2)   AS warming_c_per_decade,
    ROUND(MIN(avg_summer_temp), 2)                              AS coolest_summer,
    ROUND(MAX(avg_summer_temp), 2)                              AS hottest_summer,
    COUNT(*)                                                    AS years_used   
FROM summer
GROUP BY city
ORDER BY warming_c_per_decade DESC
LIMIT 5;
