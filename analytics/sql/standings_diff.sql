SELECT se.start_year AS season,
       COALESCE(a.type, c.scope) AS scope,
       t.short_name AS team,
       a.played_games AS api_played, c.played AS calc_played,
       a.points AS api_points, c.points AS calc_points,
       a.goals_for AS api_gf, c.goals_for AS calc_gf,
       a.goals_against AS api_ga, c.goals_against AS calc_ga
FROM api_standings a
FULL OUTER JOIN v_team_season_stats c
       ON c.season_id = a.season_id
      AND c.team_id = a.team_id
      AND c.scope = a.type
JOIN seasons se ON se.season_id = COALESCE(a.season_id, c.season_id)
JOIN v_season_status ss ON ss.season_id = se.season_id AND ss.is_closed
JOIN teams t ON t.team_id = COALESCE(a.team_id, c.team_id)
WHERE (a.team_id IS NULL
   OR c.team_id IS NULL
   OR (a.played_games, a.won, a.draw, a.lost, a.points,
       a.goals_for, a.goals_against, a.goal_difference)
      IS DISTINCT FROM
      (c.played, c.won, c.drawn, c.lost, c.points,
       c.goals_for, c.goals_against, c.goal_difference))
ORDER BY se.start_year, scope, team;