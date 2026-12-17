import httpx


class ApiClient:
    def __init__(self, base_url: str = "http://127.0.0.1:8000"):
        self.base_url = base_url

    def get_statistics(self, params: dict[str, str] | None = None) -> list[dict]:
        response = httpx.get(
            f"{self.base_url}/api/v1/stat",
            params=params,
            timeout=5.0,
        )
        response.raise_for_status()
        return response.json()

    def create_test_result(self, data: dict) -> dict:
        response = httpx.post(
            f"{self.base_url}/api/v1/test_result",
            json=data,
            timeout=5.0,
        )
        response.raise_for_status()
        return response.json()

    def delete_test_result(self, record_id: int) -> None:
        response = httpx.delete(
            f"{self.base_url}/api/v1/test_result/{record_id}",
            timeout=5.0,
        )
        response.raise_for_status()

    def create_session(self, session: dict) -> None:
        response = httpx.post(
            f"{self.base_url}/api/v1/sessions",
            json=session,
            timeout=5.0,
        )
        response.raise_for_status()

    def get_sessions(self, limit: int = 20) -> list[dict]:
        response = httpx.get(
            f"{self.base_url}/api/v1/sessions",
            params={"limit": limit},
            timeout=5.0,
        )
        response.raise_for_status()
        return response.json()


if __name__ == "__main__":
    client = ApiClient()
    print(client.get_statistics())
