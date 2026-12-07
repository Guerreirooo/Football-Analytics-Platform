# Métricas

Todas as métricas são calculadas em SQL a partir de `matches` (só jogos `FINISHED`) e estão em `analytics/sql/`.
Nada é guardado: as vistas calculam sempre sobre os dados atuais.

| Métrica | Definição | Fonte |
|---|---|---|
| Resultado (W/D/L) | Golos marcados vs sofridos pela equipa no jogo | v_team_matches |
| Pontos | 3 por vitória, 1 por empate, 0 por derrota | v_team_matches |
| Jogos, V, E, D | Contagem de resultados por época, equipa e âmbito (TOTAL, HOME, AWAY) | v_team_season_stats |
| Golos marcados / sofridos | Soma por época, equipa e âmbito | v_team_season_stats |
| Diferença de golos | Golos marcados menos golos sofridos | v_team_season_stats |
| Classificação | Pontos, depois diferença de golos, depois golos marcados | season_table.sql |
| Pontos por jogo (ppg) | Pontos / jogos, arredondado a 2 casas | home_away.sql, rankings.sql |
| Desempenho casa/fora | ppg em casa, ppg fora e a diferença entre eles | home_away.sql |
| Vantagem de casa | % de vitórias da casa, empates e vitórias fora; média de golos | home_advantage.sql |
| Rankings | Ataque (golos marcados), defesa (golos sofridos), tabela; `RANK` dá a mesma posição aos empatados | rankings.sql |
| Evolução | Pontos acumulados e posição após cada jornada | evolution.sql |

## Decisões e limitações
- Só jogos `FINISHED` contam. Jogos futuros ou adiados ficam de fora.
- O desempate da classificação é simplificado (pontos, diferença de golos, golos marcados), sem confronto direto.
- A evolução usa o campo `matchday` do jogo: um jogo adiado conta na jornada a que pertence.
- Com apenas 4 épocas (a atual incompleta), conclusões sobre vantagem de casa são indicativas e não estatisticamente fortes.

## Validação
`python -m analytics.statistics compare` reconcilia a classificação calculada com a oficial da API (valores e posições) e a evolução com a classificação final.
Diferenças podem indicar deduções de pontos ou empates com critérios de desempate diferentes: investigar antes de alterar o código.

## Achados da reconciliação com a API
- 2023 a 2025: classificação calculada igual à da API nos 3 âmbitos (TOTAL, HOME, AWAY) e nas posições.
- A API não aplica deduções de pontos em épocas passadas (ex.: 2023/24 Everton 48 e Nottingham 36 pontos).
  As tabelas deste projeto medem desempenho desportivo e não coincidem com a tabela oficial nesses casos.
- A época em curso (2026) não é reconciliada: o endpoint de classificações pode estar à frente do
  endpoint de jogos (observado: classificação com 14 jogos por equipa, jogos terminados até à jornada 13).
  Só se comparam fontes que refletem o mesmo momento, ou seja, épocas fechadas.