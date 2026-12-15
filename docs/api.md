# API REST

Arranque local: `uvicorn api.main:app --reload`. Documentação interativa em `/docs` (Swagger) e `/redoc`; contrato em `/openapi.json`.

| Endpoint | Descrição |
|---|---|
| `GET /competitions` | Competições e épocas, com jogos terminados e se a época está fechada |
| `GET /teams` | Equipas da época. Filtro `q` (nome), paginação |
| `GET /matches` | Jogos da época. Filtros `team_id`, `status`, `matchday`, paginação |
| `GET /standings` | Classificação calculada. `scope` = `TOTAL`, `HOME` ou `AWAY` |
| `GET /teams/{id}/statistics` | Estatísticas da equipa: total, casa, fora e posição |
| `GET /health` | Estado da API e da base de dados |
| `GET /standings/evolution` | Pontos acumulados e posição de cada equipa, jornada a jornada |

Parâmetros comuns: `competition` (omissão `PL`) e `season` (ano de início, `2024` = 2024/25; omissão = a mais recente).

## Paginação
`limit` (1 a 100, omissão 20) e `offset`. A resposta traz `total`, `limit`, `offset` e `items`. Uma página além do fim devolve `items: []`, não um erro.

## Erros
Todos os erros têm o formato `{"error": {"code": "...", "message": "...", "details": [...]}}`.

| HTTP | code | Quando |
|---|---|---|
| 404 | `not_found` | Competição, época ou equipa inexistentes |
| 404 / 405 | `http_404` / `http_405` | Rota inexistente ou método não permitido |
| 422 | `validation_error` | Parâmetro inválido (`details` indica o campo) |
| 503 | `database_unavailable` | Base de dados inacessível |
| 500 | `internal_error` | Erro inesperado (detalhe só no log do servidor) |

## Notas
- As classificações medem o desempenho desportivo e não incluem deduções de pontos (ver `docs/metrics.md`).
- Só jogos `FINISHED` contam para estatísticas e classificações.

## Exemplos (PowerShell)
```powershell
curl.exe -s "http://127.0.0.1:8000/standings?season=2024"
curl.exe -s "http://127.0.0.1:8000/matches?season=2024&team_id=57&limit=5"
curl.exe -s "http://127.0.0.1:8000/teams/57/statistics?season=2024"
```