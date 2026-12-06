SELECT t.short_name AS team,
       st.points,
       round(st.points::numeric / st.played, 2) AS points_per_game,
       st.goals_for,
       st.goals_against,
       st.goal_difference,
       rank() OVER (ORDER BY st.goals_for DESC) AS attack_rank,
       rank() OVER (ORDER BY st.goals_against ASC) AS defense_rank,
       rank() OVER (
           ORDER BY st.points DESC, st.goal_difference DESC, st.goals_for DESC
       ) AS table_rank
FROM v_team_season_stats st
JOIN teams t ON t.team_id = st.team_id
JOIN seasons s ON s.season_id = st.season_id
JOIN competitions c ON c.competition_id = s.competition_id
WHERE st.scope = 'TOTAL'
  AND c.code = :code
  AND s.start_year = :year
ORDER BY table_rank, team;