from pydantic import BaseModel, Field, field_validator

from app.shared.schemas import Requete, Texte


class ChatRequest(Requete):
    message: Texte = Field(
        description="General support question, up to 640 UTF-8 bytes. Omit personal information."
    )

    @field_validator("message")
    @classmethod
    def check_length(cls, value: str) -> str:
        # Reserve room for the chat template within the 768-token prompt budget.
        if len(value.encode("utf-8")) > 640:
            raise ValueError("Message exceeds 640 UTF-8 bytes")
        return value


class ChatResponse(BaseModel):
    answer: str
