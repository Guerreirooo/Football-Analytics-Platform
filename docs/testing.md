# Testes

```powershell
pip install -r requirements-dev.txt
python -m pytest -m "not integration"     # unitários: segundos, sem rede nem base de dados
python -m pytest                          # tudo (precisa de: docker compose up -d)
python -m pytest --cov=ingestion --cov=processing --cov=database --cov=analytics --cov=api --cov-report=term-missing
```

| Camada | Onde | O que prova |
|---|---|---|
| Unitários | `tests/unit/` | Cliente HTTP (retentativas, limites), extração, transformação, regras de validação, códigos de saída dos passos, formato de erros da API |
| Integração | `tests/integration/` | Carga idempotente e atómica, restrições da BD, vistas SQL e reconciliação com a API, endpoints da API |

- Os testes de integração criam e apagam a base de dados **`football_test`** (nome fixo). A base de dados real nunca é tocada.
- Sem PostgreSQL, saltam localmente; no CI (`CI=true`) falham.
- Os dados de teste são uma mini-liga de 4 equipas (`tests/factories.py`) com a classificação calculada à mão.
- Não cobertos por testes automáticos: o `main` do passo `database.load`, o DAG do Airflow e o cliente contra a API real (validados à mão e em execução no Airflow).

## CI (GitHub Actions)
`.github/workflows/ci.yml`, em cada push e pull request:
1. **Testes unitários**.
2. **Imagem Docker e Compose:** a imagem constrói, o código importa dentro dela e o `docker-compose.yml` é válido (todos os perfis).
3. **Testes de integração** com um serviço PostgreSQL e relatório de cobertura.

Só testes: não há segredos no workflow. A password do PostgreSQL do CI é de um contentor efémero.