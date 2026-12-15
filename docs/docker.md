# Docker

| Comando | O que faz |
|---|---|
| `docker compose up -d --build` | PostgreSQL + API em http://127.0.0.1:8000/docs |
| `docker compose --profile tools run --rm pipeline` | Carga completa (4 épocas): extract, transform, validate, load e reconciliação |
| `$env:PIPELINE_EXTRACT_ARGS = "--only-current"` antes do comando anterior | Só a época em curso (4 pedidos à API) |
| `docker compose --profile airflow up -d` | Acrescenta o Airflow (ver `docs/airflow.md`) |
| `docker compose down` | Para tudo, sem apagar os dados |

- A imagem `football-app` serve a API e o pipeline (`Dockerfile`).
- O código está dentro da imagem: depois de alterar código, `docker compose up -d --build api`.
- O serviço `pipeline` guarda os ficheiros (JSON original e intermédios) no volume Docker `pipeline_data`, e não em `./data`: assim não há conflitos de permissões com o Airflow nem com o teu utilizador. Para os ver: `docker compose --profile tools run --rm --entrypoint ls pipeline -la /app/data/raw/PL`. O `docker compose down -v` apaga-o também.
- A API e o `pipeline` ligam-se ao PostgreSQL pela rede do Compose (`postgres:5432`); o `.env` não entra na imagem.
- `docker compose down -v` apaga a base de dados. Recupera-se com a carga completa.