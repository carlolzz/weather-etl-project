
INSERT INTO daily_weather
    (city, day, mean_temp, max_temp, min_temp, precip_mm, hours_observed)
VALUES %s
ON CONFLICT (city, day) DO UPDATE SET
    mean_temp       =    EXCLUDED.mean_temp,
    max_temp        =    EXCLUDED.max_temp,
    min_temp        =    EXCLUDED.min_temp,
    precip_mm       =    EXCLUDED.precip_mm,
    hours_observed  =    EXCLUDED.hours_observed,
    updated_at      =    now();
