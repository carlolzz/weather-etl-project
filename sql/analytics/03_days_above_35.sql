-- Days above 35°C per city per year.
SELECT 
    city,
    EXTRACT(YEAR FROM day):: int            AS yr,
    COUNT(*) FILTER (WHERE max_temp > 35)   AS days_above_35,
    COUNT(*) FILTER (WHERE max_temp > 30)   AS days_over_30
FROM daily_weather
GROUP BY city, yr
ORDER BY city, yr;
