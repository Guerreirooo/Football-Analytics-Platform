SELECT
    t.short_name AS team,
    count(*) AS played,
    count(*) FILTER (WHERE tm.result = 'W') AS won,
    count(*) FILTER (WHERE tm.result = 'D') AS drawn,
    count(*) FILTER (WHERE tm.result = 'L') AS lost,
    sum(tm.goals_for) AS goals_for,
    sum(tm.goals_against) AS goals_against,
    sum(tm.goals_for - tm.goals_against) AS goal_difference,
    sum(tm.points) AS points
FROM v_team_matches tm
JOIN teams t ON t.team_id = tm.team_id
JOIN seasons s ON s.season_id = tm.season_id
JOIN competitions c ON c.competition_id = s.competition_id
WHERE c.code = :code
  AND s.start_year = :year
GROUP BY t.team_id, t.short_name
ORDER BY points DESC, goal_difference DESC, goals_for DESC;