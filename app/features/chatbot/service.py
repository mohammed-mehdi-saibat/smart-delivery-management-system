from .client import RelayDeskClient
from .schemas import ChatResponse


class ChatbotService:
    def __init__(self, client: RelayDeskClient):
        self.client = client

    async def ask(self, message: str) -> ChatResponse:
        return ChatResponse(answer=await self.client.complete(message))
