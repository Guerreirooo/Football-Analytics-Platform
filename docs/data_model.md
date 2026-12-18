# Modelo de dados

```mermaid
erDiagram
    competitions ||--o{ seasons : tem
    seasons ||--o{ matches : contem
    teams ||--o{ matches : "joga em casa"
    teams ||--o{ matches : "joga fora"
    seasons ||--o{ api_standings : tem
    teams ||--o{ api_standings : "aparece em"
```

| Tabela | Chave primária | Notas |
|---|---|---|
| competitions | competition_id (id da API) | `code` único (PL), nome, tipo |
| seasons | season_id (id da API) | FK para a competição, `start_year`, datas. Único em (competition_id, start_year) |
| teams | team_id (id da API) | nome, sigla, emblema, estádio, ano de fundação |
| matches | match_id (id da API) | FK para a época e para as duas equipas. Golos aceitam NULL (jogos por disputar), `utc_date` em timestamptz, `last_updated` |
| api_standings | (season_id, type, team_id) | Classificação oficial da API (TOTAL, HOME, AWAY), usada para validar a calculada |

As métricas não são tabelas: são vistas SQL (`v_team_matches`, `v_team_season_stats`, `v_season_status`) em `analytics/sql/`, calculadas a partir de `matches`.

## Restrições e índices
- `matches`: equipas da casa e de fora diferentes, golos maiores ou iguais a 0, `winner` em (HOME_TEAM, AWAY_TEAM, DRAW) ou NULL.
- Índices em `matches(home_team_id)`, `matches(away_team_id)` e `matches(season_id, status)`.

## Decisões
1. **Chaves primárias = ids da API:** carga idempotente com `INSERT ... ON CONFLICT DO UPDATE`. Custo: acoplamento a esta fonte (uma segunda fonte exigirá uma coluna `source` ou uma tabela de mapeamento).
2. **CHECK na base de dados:** a base de dados defende-se sozinha, além da validação em Python.
3. **Sem CHECK no `status`:** só se observaram FINISHED e TIMED, e outros estados vão aparecer.
4. **Índices nas chaves estrangeiras de `matches`:** as métricas filtram por época e por jogos terminados.
5. **Jogadores e treinadores fora do modelo base:** os dados estão no JSON original.