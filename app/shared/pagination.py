from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, Field
from sqlalchemy import Select, func, select
from sqlalchemy.orm import InstrumentedAttribute, Session

from .schemas import Requete

T = TypeVar("T")


class Pagination(Requete):
    page: int = Field(default=1, ge=1, le=2147483647)
    page_size: int = Field(default=20, ge=1, le=100)
    order: Literal["asc", "desc"] = "asc"


class Page(BaseModel, Generic[T]):
    items: list[T]
    page: int
    page_size: int
    total: int = Field(
        description="Nombre total de résultats après filtrage, avant pagination."
    )


def fetch_page(
    session: Session,
    statement: Select[tuple[T]],
    params: Pagination,
    sort: InstrumentedAttribute,
    key: InstrumentedAttribute,
) -> tuple[list[T], int]:
    total = session.scalar(select(func.count()).select_from(statement.subquery()))
    ordering = [sort.desc() if params.order == "desc" else sort.asc()]
    if sort is not key:
        ordering.append(key.asc())
    query = (
        statement.order_by(*ordering)
        .offset((params.page - 1) * params.page_size)
        .limit(params.page_size)
    )
    return list(session.scalars(query)), total or 0
