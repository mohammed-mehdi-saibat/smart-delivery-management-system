from fastapi import APIRouter

from app.shared.responses import ErrorResponse

from .dependencies import ChatbotDep
from .schemas import ChatRequest, ChatResponse

router = APIRouter(tags=["Chatbot"])


@router.post(
    "/chatbot",
    summary="Poser une question au support",
    response_model=ChatResponse,
    responses={
        502: {"model": ErrorResponse, "description": "Réponse invalide"},
        503: {"model": ErrorResponse, "description": "Support indisponible"},
        504: {"model": ErrorResponse, "description": "Délai dépassé"},
    },
)
async def ask_support(request: ChatRequest, service: ChatbotDep) -> ChatResponse:
    """Assistance générale aux expéditeurs et destinataires. Seul le message est transmis.

    Le modèle peut inventer des fonctions du site ou produire des champs à compléter.
    Il ne consulte aucun dossier. Utilisez GET /colis/{colis_id}/suivi pour le statut réel.
    """
    return await service.ask(request.message)
