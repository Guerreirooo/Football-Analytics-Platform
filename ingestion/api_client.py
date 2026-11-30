"""Cliente HTTP para a API football-data.org (v4)."""

import logging
import os
import time

import requests
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

BASE_URL = "https://api.football-data.org/v4"


class FootballDataError(Exception):
    """Erro devolvido pela API ou falha de comunicação com ela."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class FootballDataClient:

    def __init__(
        self,
        api_key: str | None = None,
        timeout: float = 10.0,
        min_interval: float = 6.0,  # 10 pedidos/min => 1 pedido a cada 6 s
        max_retries: int = 3,
    ):
        load_dotenv()
        self.api_key = api_key or os.getenv("FOOTBALL_DATA_API_KEY")
        if not self.api_key:
            raise ValueError(
                "API key em falta: define FOOTBALL_DATA_API_KEY no ficheiro .env"
            )

        self.timeout = timeout
        self.min_interval = min_interval
        self.max_retries = max(1, max_retries)
        self._last_request_time: float | None = None

        self._session = requests.Session()
        self._session.headers.update({"X-Auth-Token": self.api_key})

    # ---------- métodos públicos ----------

    def get_competition(self, code: str) -> dict:
        return self._get(f"competitions/{code}")

    def get_teams(self, code: str, season: int) -> dict:
        return self._get(f"competitions/{code}/teams", {"season": season})

    def get_matches(self, code: str, season: int) -> dict:
        return self._get(f"competitions/{code}/matches", {"season": season})

    def get_standings(self, code: str, season: int) -> dict:
        return self._get(f"competitions/{code}/standings", {"season": season})

    # ---------- métodos internos ----------

    def _wait_for_rate_limit(self) -> None:
        if self._last_request_time is None:
            return
        elapsed = time.monotonic() - self._last_request_time
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)

    def _get(self, endpoint: str, params: dict | None = None) -> dict:
        url = f"{BASE_URL}/{endpoint.lstrip('/')}"

        for attempt in range(1, self.max_retries + 1):
            self._wait_for_rate_limit()

            try:
                response = self._session.get(url, params=params, timeout=self.timeout)
            except requests.exceptions.RequestException as exc:
                self._last_request_time = time.monotonic()
                if attempt == self.max_retries:
                    raise FootballDataError(f"Falha de ligação a {url}: {exc}") from exc
                delay = 2**attempt
                logger.warning(
                    "Erro de ligação (%s). Tentativa %d/%d, a aguardar %ds",
                    type(exc).__name__, attempt, self.max_retries, delay,
                )
                time.sleep(delay)
                continue

            self._last_request_time = time.monotonic()
            status = response.status_code
            logger.info("GET %s -> %d", response.url, status)

            if status == 200:
                return response.json()

            if status == 429 or status >= 500:
                if attempt == self.max_retries:
                    raise FootballDataError(
                        f"Pedido falhou após {attempt} tentativas ({status})", status
                    )
                delay = 60 if status == 429 else 2**attempt
                logger.warning(
                    "Erro %d. Tentativa %d/%d, a aguardar %ds",
                    status, attempt, self.max_retries, delay,
                )
                time.sleep(delay)
                continue

            # 4xx (403, 404, ...): repetir não adianta
            raise FootballDataError(
                f"Pedido falhou ({status}): {response.text[:200]}", status
            )


if __name__ == "__main__":
    # Teste manual rápido: python -m ingestion.api_client
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    client = FootballDataClient()

    competition = client.get_competition("PL")
    print(competition["name"], "-", competition["currentSeason"]["startDate"])

    try:
        client.get_matches("PL", 2022)  # sabemos que devolve 403
    except FootballDataError as error:
        print(f"Erro esperado (status {error.status_code}): {error}")