SELECT t.short_name AS team,
       h.played AS home_played,
       h.points AS home_points,
       a.played AS away_played,
       a.points AS away_points,
       round(h.points::numeric / h.played, 2) AS home_ppg,
       round(a.points::numeric / a.played, 2) AS away_ppg,
       round(h.points::numeric / h.played - a.points::numeric / a.played, 2) AS ppg_gap,
       h.goal_difference AS home_gd,
       a.goal_difference AS away_gd
FROM v_team_season_stats h
LEFT JOIN v_team_season_stats a
       ON a.season_id = h.season_id
      AND a.team_id = h.team_id
      AND a.scope = 'AWAY'
JOIN teams t ON t.team_id = h.team_id
JOIN seasons s ON s.season_id = h.season_id
JOIN competitions c ON c.competition_id = s.competition_id
WHERE h.scope = 'HOME'
  AND c.code = :code
  AND s.start_year = :year
ORDER BY ppg_gap DESC NULLS LAST, team;