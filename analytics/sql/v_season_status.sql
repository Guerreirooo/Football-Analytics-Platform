CREATE OR REPLACE VIEW v_season_status AS
SELECT season_id,
       count(*) FILTER (WHERE status = 'FINISHED') AS finished,
       count(*) AS total,
       bool_and(status = 'FINISHED') AS is_closed
FROM matches
GROUP BY season_id;