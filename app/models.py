from __future__ import annotations

from enum import Enum
from typing import TypedDict

from pydantic import BaseModel


class Category(str, Enum):
    ORDER = "주문"
    RETURN = "반품/대체주문"
    PRODUCT = "상품문의"
    PROMOTION = "프로모션/행사"
    COMPLAINT = "불만처리"
    SHIPPING = "배송"
    OTHER = "기타"


REQUIRED_FIELDS: dict[Category, list[str]] = {
    Category.ORDER: ["제품 이름", "도수 정보", "수량"],
    Category.RETURN: ["주문 번호", "반품 제품명", "반품 수량", "대체 제품명", "대체 수량"],
    Category.PRODUCT: ["제품 이름"],
    Category.PROMOTION: [],
    Category.COMPLAINT: ["고객명", "연락처", "불만 내용"],
    Category.SHIPPING: [],
    Category.OTHER: [],
}


class GraphState(TypedDict, total=False):
    messages: list[dict]
    category: str
    collected_fields: dict[str, str]
    missing_fields: list[str]
    validated: bool
    consent_given: bool
    response: str


class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    session_id: str
    category: str | None = None
    response: str
    missing_fields: list[str] = []
    validated: bool = False
