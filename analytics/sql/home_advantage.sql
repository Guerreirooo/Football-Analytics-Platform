SELECT s.start_year AS season,
       count(*) AS matches,
       round(100.0 * count(*) FILTER (WHERE m.winner = 'HOME_TEAM') / count(*), 1) AS home_win_pct,
       round(100.0 * count(*) FILTER (WHERE m.winner = 'DRAW') / count(*), 1) AS draw_pct,
       round(100.0 * count(*) FILTER (WHERE m.winner = 'AWAY_TEAM') / count(*), 1) AS away_win_pct,
       round(avg(m.home_goals), 2) AS avg_home_goals,
       round(avg(m.away_goals), 2) AS avg_away_goals
FROM matches m
JOIN seasons s USING (season_id)
JOIN competitions c USING (competition_id)
WHERE m.status = 'FINISHED'
  AND c.code = :code
GROUP BY s.start_year
ORDER BY s.start_year;