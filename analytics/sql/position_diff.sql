WITH ranked AS (
    SELECT season_id, team_id, scope,
           row_number() OVER (
               PARTITION BY season_id, scope
               ORDER BY points DESC, goal_difference DESC, goals_for DESC, team_id
           ) AS calc_position
    FROM v_team_season_stats
)
SELECT se.start_year AS season,
       a.type AS scope,
       t.short_name AS team,
       a.position AS api_position,
       r.calc_position
FROM api_standings a
JOIN ranked r ON r.season_id = a.season_id
             AND r.team_id = a.team_id
             AND r.scope = a.type
JOIN seasons se ON se.season_id = a.season_id
JOIN v_season_status ss ON ss.season_id = se.season_id AND ss.is_closed
JOIN teams t ON t.team_id = a.team_id
WHERE a.position <> r.calc_position
ORDER BY se.start_year, a.type, a.position;