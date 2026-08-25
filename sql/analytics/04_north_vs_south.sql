WITH geo(city, lat) AS (
    VALUES
    ('Trento', 46.0664228),
    ('Potenza', 40.6384046),
    ('Catanzaro', 38.9076353),
    ('Napoli', 40.8358846),
    ('Bologna', 44.4938203),
    ('Trieste', 45.6496485),
    ('Roma', 41.8933203),
    ('Genova', 44.40726),
    ('Milano', 45.4641943),
    ('Ancona', 43.6170137),
    ('Campobasso', 41.5597935),
    ('Torino', 45.0677551),
    ('Bari', 41.1257843),
    ('Cagliari', 39.2171994),
    ('Palermo', 38.1112268),
    ('Firenze', 43.7697955),
    ('Bolzano', 46.4984781),
    ('Perugia', 43.1119613),
    ('Aosta', 45.7370885),
    ('Venezia', 45.4371908)
),
summer AS (
    SELECT 
        city, 
        ROUND(AVG(mean_temp), 2)        AS avg_summer_temp,
        EXTRACT(YEAR FROM day)::int     AS yr,
        COUNT(*)                        AS days_observed
    FROM daily_weather
    WHERE EXTRACT(MONTH FROM day) BETWEEN 6 and 8
    GROUP BY city, yr
    HAVING count(*) >= 85
    ORDER BY city, yr
)
SELECT
    yr,
    ROUND(AVG(avg_summer_temp) FILTER (WHERE lat >= 43), 2)      AS north,
    ROUND(AVG(avg_summer_temp) FILTER (WHERE lat < 43), 2)       AS south,
    ROUND(AVG(avg_summer_temp) FILTER (WHERE lat < 43)               
    - AVG(avg_summer_temp) FILTER (WHERE lat >= 43), 2)          AS gap
FROM summer JOIN geo USING (city)
GROUP BY yr
ORDER BY yr;