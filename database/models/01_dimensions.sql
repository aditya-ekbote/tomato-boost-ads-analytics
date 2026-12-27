CREATE SCHEMA IF NOT EXISTS mart;
CREATE OR REPLACE VIEW mart.dim_city AS SELECT * FROM clean.cities;
CREATE OR REPLACE VIEW mart.dim_restaurant AS SELECT * FROM clean.restaurants;
CREATE OR REPLACE VIEW mart.dim_campaign AS SELECT * FROM clean.campaigns;
CREATE OR REPLACE VIEW mart.dim_city_day AS SELECT * FROM clean.calendar;
CREATE OR REPLACE VIEW mart.dim_date AS
SELECT DISTINCT date, date_trunc('week',date)::DATE AS monday,
       week(date) AS iso_week, 1+(date-DATE '2026-04-06')//7 AS study_week
FROM clean.calendar;
