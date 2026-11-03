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


if __name__ == "__main__":
    client = ApiClient()
    print(client.get_statistics())
