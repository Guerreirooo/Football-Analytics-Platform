# Conclusões sobre a API football-data.org (plano gratuito)

Verificado com pedidos reais entre novembro e dezembro de 2026.

## Limites
- 10 pedidos por minuto.
- 12 competições gratuitas (`TIER_ONE`), incluindo a Premier League (`PL`). A Copa Libertadores aparece na lista, mas é de um plano superior.
- Épocas acessíveis na Premier League: 2023, 2024, 2025 e 2026 (em curso). A 2022 devolve 403.

## Disponível
- Competições, equipas, jogos e classificações (TOTAL, HOME e AWAY).
- Jogos: resultado final e ao intervalo, vencedor, estado, jornada e árbitro.
- O endpoint de equipas devolve plantel, treinador e dados do clube, mesmo no plano gratuito (a página de preços sugeria o contrário).

## Não disponível
- Line-ups, marcadores e cartões por jogo, e estatísticas de jogo (remates, posse): são de planos pagos.
- xG: não existe nesta API.

## Particularidades dos dados
- O `id` da época na API (por exemplo 2287) não é o ano: guarda-se também `start_year`.
- O campo `odds` devolve só uma mensagem de aviso: descarta-se na transformação.
- Valores em falta podem vir como a string `"null"` (por exemplo, a posição de um jogador).
- O `lastUpdated` das equipas pode ser antigo (2022): só serve para cargas incrementais nos jogos.

## Jogos por disputar (época em curso)
- A API devolve a época completa (380 jogos), incluindo os futuros.
- Jogos futuros: estado `TIMED`, golos e vencedor a `null`, árbitros em lista vazia.
- Só os jogos `FINISHED` entram na classificação e nas métricas.

## Classificações
- **Sem deduções de pontos em épocas passadas:** em 2023/24 a API devolve Everton com 48 pontos e Nottingham Forest com 36, sem as deduções que sofreram. Por isso as classificações deste projeto medem o desempenho desportivo.
- **Época em curso:** o endpoint de classificações pode estar à frente do de jogos (observado: classificação com 14 jogos por equipa e jogos terminados até à jornada 13). Por isso a reconciliação só corre em épocas fechadas.

## Decisões
- Pipeline parametrizada por época, com o JSON original guardado em `data/raw/`.
- Classificação calculada a partir dos jogos e validada contra a da API nas épocas fechadas.
- Jogadores fora do âmbito inicial.