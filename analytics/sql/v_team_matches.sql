-- Uma linha por equipa e jogo terminado (cada jogo aparece duas vezes).
CREATE OR REPLACE VIEW v_team_matches AS
WITH played AS (
    SELECT *
    FROM matches
    WHERE status = 'FINISHED'
),
unpivoted AS (
    SELECT match_id, season_id, matchday, utc_date,
           home_team_id AS team_id,
           away_team_id AS opponent_id,
           'HOME' AS venue,
           home_goals AS goals_for,
           away_goals AS goals_against
    FROM played
    UNION ALL
    SELECT match_id, season_id, matchday, utc_date,
           away_team_id,
           home_team_id,
           'AWAY',
           away_goals,
           home_goals
    FROM played
)
SELECT u.*,
       CASE WHEN goals_for > goals_against THEN 'W'
            WHEN goals_for = goals_against THEN 'D'
            ELSE 'L' END AS result,
       CASE WHEN goals_for > goals_against THEN 3
            WHEN goals_for = goals_against THEN 1
            ELSE 0 END AS points
FROM unpivoted u;