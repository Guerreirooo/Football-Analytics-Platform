WITH target_season AS (
    SELECT s.season_id
    FROM seasons s
    JOIN competitions c ON c.competition_id = s.competition_id
    WHERE c.code = :code
      AND s.start_year = :year
),
per_matchday AS (
    SELECT tm.team_id,
           tm.matchday,
           sum(tm.points)::int AS points,
           sum(tm.goals_for)::int AS goals_for,
           sum(tm.goals_against)::int AS goals_against
    FROM v_team_matches tm
    JOIN target_season ts ON ts.season_id = tm.season_id
    GROUP BY tm.team_id, tm.matchday
),
grid AS (
    SELECT t.team_id, d.matchday
    FROM (SELECT DISTINCT team_id FROM per_matchday) t
    CROSS JOIN (SELECT DISTINCT matchday FROM per_matchday) d
),
cumulative AS (
    SELECT g.team_id,
           g.matchday,
           sum(coalesce(p.points, 0)) OVER w AS points,
           sum(coalesce(p.goals_for, 0)) OVER w AS goals_for,
           sum(coalesce(p.goals_against, 0)) OVER w AS goals_against
    FROM grid g
    LEFT JOIN per_matchday p
           ON p.team_id = g.team_id AND p.matchday = g.matchday
    WINDOW w AS (
        PARTITION BY g.team_id
        ORDER BY g.matchday
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    )
)
SELECT cu.matchday,
       t.short_name AS team,
       cu.points::int AS points,
       (cu.goals_for - cu.goals_against)::int AS goal_difference,
       rank() OVER (
           PARTITION BY cu.matchday
           ORDER BY cu.points DESC,
                    cu.goals_for - cu.goals_against DESC,
                    cu.goals_for DESC
       ) AS pos
FROM cumulative cu
JOIN teams t ON t.team_id = cu.team_id
ORDER BY cu.matchday, pos, team;