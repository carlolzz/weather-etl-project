
CREATE TABLE IF NOT EXISTS daily_weather (
    city            TEXT            NOT NULL,
    day             DATE            NOT NULL,
    mean_temp       NUMERIC(5,2)    NOT NULL,
    max_temp        NUMERIC(5,2)    NOT NULL,
    min_temp        NUMERIC(5,2)    NOT NULL,
    precip_mm       NUMERIC(6,2)    NOT NULL,
    hours_observed  INTEGER         NOT NULL,
    updated_at      TIMESTAMPTZ     NOT NULL DEFAULT now(),
    PRIMARY KEY (city, day)
);
CREATE INDEX IF NOT EXISTS idx_daily_weather_day ON daily_weather (day DESC);