from typing import Annotated

from fastapi import Depends

from app.core.config import Settings

from .client import RelayDeskClient
from .service import ChatbotService


def get_client() -> RelayDeskClient:
    settings = Settings()
    return RelayDeskClient(
        str(settings.relay_desk_base_url),
        settings.relay_desk_model,
        settings.relay_desk_timeout,
        settings.relay_desk_max_tokens,
    )


def get_service(
    client: Annotated[RelayDeskClient, Depends(get_client)],
) -> ChatbotService:
    return ChatbotService(client)


ChatbotDep = Annotated[ChatbotService, Depends(get_service)]
