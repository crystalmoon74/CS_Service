"""Decisions API equivalent: classifies user messages into 6 categories via OpenAI."""

from app.llm import chat_completion
from app.models import Category

_CATEGORIES = [c.value for c in Category]

_SYSTEM_PROMPT = (
    "You are a B2B customer service classifier for an optics/lens company. "
    "Classify the customer's message into exactly one category.\n\n"
    "Categories (in priority order — pick the FIRST match):\n"
    "- 반품/대체주문: mentions returning, replacing, exchanging products, order cancellation, "
    "OR asking about return-related policies (return period, return process, return eligibility). "
    "Keywords: 반품, 대체, 교환, 교체, 반송, 불량 반품, 반품 기간, 반품 가능. "
    "If the message mentions BOTH a return AND a new order, classify as 반품/대체주문.\n"
    "- 불만처리: complaints, dissatisfaction, claims about quality or service, damaged goods, wrong items, "
    "missed promises, slow CS response. Keywords: 클레임, 항의, 불만, 파손, 스크래치, 불량, 피해, 보상, 사과. "
    "A NEUTRAL inquiry about delivery status/tracking without complaint tone (e.g. '배송 상태 확인') is 배송, not 불만처리.\n"
    "- 프로모션/행사: asking about promotions, discounts, special offers, events\n"
    "- 배송: asking about shipping, delivery time, lead time, logistics, delivery status tracking "
    "(keywords: 배송, 납기, 택배, 발송, 도착, 배달, 물류, 출고, 배송지, 지연 확인)\n"
    "- 상품문의: asking about SPECIFIC lens product specs, availability, compatibility, colors, materials, sizes, DIA, BC. "
    "Must reference a lens product or lens type. General business questions about company capabilities (OEM, export, manufacturing) are 기타.\n"
    "- 주문: placing a NEW order OR requesting a quote/estimate (견적). "
    "If the message includes product name + quantity or explicitly says 견적/견적서/주문, classify as 주문, NOT 상품문의.\n"
    "- 기타: general business questions NOT about specific lens products — company info, documents, accounts, "
    "registration, OEM/export capability, certificates, payment terms, contact info, greetings.\n\n"
    "Return ONLY the category name in Korean, nothing else."
)


_MATCH_ORDER = sorted(_CATEGORIES, key=len, reverse=True)


def classify_message(message: str) -> tuple[str, float]:
    raw = chat_completion(
        [{"role": "system", "content": _SYSTEM_PROMPT}, {"role": "user", "content": message}],
        temperature=0,
        max_tokens=20,
    )
    for cat in _MATCH_ORDER:
        if cat in raw:
            return cat, 1.0
    return Category.OTHER.value, 0.5
