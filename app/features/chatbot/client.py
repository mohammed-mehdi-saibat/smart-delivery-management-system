import asyncio

import httpx

from app.core.exceptions import (
    InvalidUpstreamResponse,
    ServiceUnavailable,
    UpstreamTimeout,
)


class RelayDeskClient:
    def __init__(self, base_url: str, model: str, timeout: float, max_tokens: int):
        self.base_url = base_url
        self.model = model
        self.timeout = timeout
        self.max_tokens = max_tokens

    async def complete(self, message: str) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": message}],
            "temperature": 0,
            "max_tokens": self.max_tokens,
            "stop_token_ids": [151645, 151643],
        }
        timeout = httpx.Timeout(self.timeout, connect=min(5, self.timeout))
        try:
            async with asyncio.timeout(self.timeout), httpx.AsyncClient(
                base_url=self.base_url, timeout=timeout, trust_env=False
            ) as client:
                response = await client.post("chat/completions", json=payload)
        except (httpx.TimeoutException, TimeoutError) as exc:
            raise UpstreamTimeout from exc
        except httpx.NetworkError as exc:
            raise ServiceUnavailable from exc
        except httpx.RequestError as exc:
            raise InvalidUpstreamResponse from exc

        if response.status_code in (408, 504):
            raise UpstreamTimeout
        if response.status_code in (429, 503):
            raise ServiceUnavailable
        if not response.is_success:
            raise InvalidUpstreamResponse
        try:
            answer = response.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise InvalidUpstreamResponse from exc
        if not isinstance(answer, str) or not answer.strip():
            raise InvalidUpstreamResponse
        return answer.strip()
