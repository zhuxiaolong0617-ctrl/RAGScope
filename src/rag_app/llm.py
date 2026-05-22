import httpx


class OpenAICompatibleChatModel:
    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        temperature: float = 0.2,
        http_client: httpx.Client | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.http_client = http_client or httpx.Client(timeout=60)

    def generate(self, prompt: str) -> str:
        response = self.http_client.post(
            f"{self.base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": self.temperature,
            },
        )
        if response.status_code >= 400:
            raise RuntimeError(
                f"Chat model request failed with status {response.status_code}: "
                f"{response.text}"
            )

        data = response.json()
        return data["choices"][0]["message"]["content"]
