from fastapi import FastAPI

from .core.exception_handlers import register_exception_handlers
from .core.logging import configure_logging
from .db import models  # Register relationships across feature modules.
from .features.chatbot.router import router as chatbot_router
from .features.clients_expediteurs.router import router as clients_router
from .features.colis.router import router as colis_router
from .features.destinataires.router import router as destinataires_router
from .features.historique_livraison.router import router as historique_router
from .features.livreurs.router import router as livreurs_router
from .features.zones.router import router as zones_router

configure_logging()

app = FastAPI(
    title="Smart Delivery Management System",
    description="API pédagogique de SmartLogi, sans authentification. Les identifiants ne prouvent pas l’identité.",
    version="0.1.0",
)


register_exception_handlers(app)
app.include_router(chatbot_router)
app.include_router(zones_router)
app.include_router(clients_router)
app.include_router(destinataires_router)
app.include_router(livreurs_router)
app.include_router(colis_router)
app.include_router(historique_router)


@app.get("/", summary="Accueil")
def read_root() -> dict[str, str]:
    return {"message": "Welcome To SDMS"}


@app.get("/health", summary="Vérifier que l’API répond")
def check_health() -> dict[str, str]:
    return {"status": "Healthy"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8001)
