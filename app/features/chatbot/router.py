from fastapi import APIRouter

from .dependencies import ChatbotDep
from .schemas import ChatRequest, ChatResponse

router = APIRouter(tags=["Chatbot"])


@router.post(
    "/chatbot",
    response_model=ChatResponse,
    responses={
        502: {"description": "Invalid support response"},
        503: {"description": "Support unavailable"},
        504: {"description": "Support timeout"},
    },
)
async def ask_support(request: ChatRequest, service: ChatbotDep) -> ChatResponse:
    """General support for senders and recipients. Only your message goes to Relay Desk.

    Answers may be inaccurate. The assistant cannot access parcel records.
    Use GET /colis/{colis_id}/suivi for actual delivery status.
    """
    return await service.ask(request.message)
