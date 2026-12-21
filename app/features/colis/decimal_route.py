import json
from collections.abc import Awaitable, Callable
from decimal import Decimal
from typing import Any

from fastapi import Request, Response
from fastapi.routing import APIRoute


class DecimalRequest(Request):
    async def json(self) -> Any:
        # Preserve the original precision until Pydantic checks the weight.
        return json.loads(await self.body(), parse_float=Decimal)


class DecimalRoute(APIRoute):
    def get_route_handler(self) -> Callable[[Request], Awaitable[Response]]:
        handler = super().get_route_handler()

        async def handle(request: Request) -> Response:
            return await handler(DecimalRequest(request.scope, request.receive))

        return handle
