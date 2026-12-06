CREATE OR REPLACE VIEW v_team_season_stats AS
WITH scoped AS (
    SELECT season_id, team_id, 'TOTAL' AS scope,
           result, goals_for, goals_against, points
    FROM v_team_matches
    UNION ALL
    SELECT season_id, team_id, venue AS scope,
           result, goals_for, goals_against, points
    FROM v_team_matches
)
SELECT season_id,
       team_id,
       scope,
       count(*)::int AS played,
       (count(*) FILTER (WHERE result = 'W'))::int AS won,
       (count(*) FILTER (WHERE result = 'D'))::int AS drawn,
       (count(*) FILTER (WHERE result = 'L'))::int AS lost,
       sum(goals_for)::int AS goals_for,
       sum(goals_against)::int AS goals_against,
       sum(goals_for - goals_against)::int AS goal_difference,
       sum(points)::int AS points
FROM scoped
GROUP BY season_id, team_id, scope;