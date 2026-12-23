"""LangGraph workflow: classify → route → collect fields → validate → respond."""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path

from langgraph.graph import END, StateGraph

from app.classifier import classify_message
from app.llm import chat_completion
from app.models import Category, GraphState, REQUIRED_FIELDS

DATA_DIR = Path(__file__).resolve().parent / "data"


def _load_json(name: str) -> dict:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def _llm_call(system: str, user: str) -> str:
    return chat_completion(
        [{"role": "system", "content": system}, {"role": "user", "content": user}],
        temperature=0.3,
        max_tokens=512,
    )


# ── Nodes ──────────────────────────────────────────────────────────


def parse_intent(state: GraphState) -> dict:
    last_msg = state["messages"][-1]["content"]
    category, _ = classify_message(last_msg)
    required = REQUIRED_FIELDS.get(Category(category), [])
    return {
        "category": category,
        "missing_fields": list(required),
        "collected_fields": state.get("collected_fields") or {},
    }


def order_handler(state: GraphState) -> dict:
    return _set_handler_fields(Category.ORDER)


def return_handler(state: GraphState) -> dict:
    last_msg = state["messages"][-1]["content"]
    period_keywords = ["반품 기간", "반품 가능", "반품 언제", "반품기간", "반품가능"]
    if any(kw in last_msg for kw in period_keywords):
        dates = _load_json("return_dates.json")
        today = date.today()
        year_key = str(today.year)
        periods = dates.get("return_periods", {}).get(year_key, {})
        month_key = f"{today.month:02d}"
        current = periods.get(month_key)
        lines = []
        for m in sorted(periods.keys()):
            p = periods[m]
            marker = " ◀ 이번 달" if m == month_key else ""
            lines.append(f"  {year_key}-{m}: {p['start']} ~ {p['end']}{marker}")
        current_info = f"\n\n이번 달({month_key}월) 반품 기간: {current['start']} ~ {current['end']}" if current else ""
        return {
            "missing_fields": [],
            "response": (
                f"반품 가능 기간 안내드립니다.{current_info}\n\n"
                f"■ {year_key}년 월별 반품 기간 (매월 2째 주 화~금):\n" + "\n".join(lines) +
                "\n\n반품 접수를 원하시면 말씀해 주세요."
            ),
            "validated": True,
        }
    return _set_handler_fields(Category.RETURN)


def product_handler(state: GraphState) -> dict:
    last_msg = state["messages"][-1]["content"]
    products = json.loads((DATA_DIR / "products.json").read_text(encoding="utf-8"))
    matched = [p for p in products if p["name"] in last_msg or p["id"] in last_msg]
    if matched:
        p = matched[0]
        return {
            "missing_fields": [],
            "response": (
                f"[{p['id']}] {p['name']}\n\n"
                f"■ 유형: {p['type']} | 교체 주기: {p['cycle']}\n"
                f"■ 색상: {p['color']}\n"
                f"■ 직경(DIA): {p['dia']} | BC: {p['bc']}\n"
                f"■ 포장 단위: {p['packing']}\n\n"
                f"{p['description']}\n\n"
                "추가 문의가 있으시면 말씀해 주세요."
            ),
            "validated": True,
        }
    keywords = ["투명", "컬러", "원데이", "먼슬리", "브라운", "그레이", "올리브", "라일락", "로즈", "앰버"]
    kw_matches = [kw for kw in keywords if kw in last_msg]
    if kw_matches:
        filtered = [p for p in products if any(kw in p["color"] or kw in p["type"] or kw in p["cycle"] for kw in kw_matches)]
        if filtered:
            lines = [f"• [{p['id']}] {p['name']} — {p['color']}, {p['cycle']}, {p['packing']}" for p in filtered]
            return {
                "missing_fields": [],
                "response": f"검색 결과 ({len(filtered)}건):\n\n" + "\n".join(lines) + "\n\n제품명을 말씀하시면 상세 정보를 안내드리겠습니다.",
                "validated": True,
            }
    lines = [f"• [{p['id']}] {p['name']} — {p['type']}, {p['cycle']}, {p['color']}" for p in products]
    return {
        "missing_fields": [],
        "response": "전체 제품 목록입니다:\n\n" + "\n".join(lines) + "\n\n제품명을 말씀하시면 상세 정보를 안내드리겠습니다.",
        "validated": True,
    }


def promo_handler(state: GraphState) -> dict:
    promos = _load_json("promotions.json")["promotions"]
    today = date.today()
    active = [
        p for p in promos
        if datetime.strptime(p["period"]["start"], "%Y-%m-%d").date() <= today <= datetime.strptime(p["period"]["end"], "%Y-%m-%d").date()
    ]
    summary = "\n".join(f"- {p['title']}: {p['description']} ({p['period']['start']}~{p['period']['end']})" for p in active)
    return {
        "missing_fields": [],
        "response": f"현재 진행 중인 프로모션입니다:\n{summary}" if active else "현재 진행 중인 프로모션이 없습니다.",
        "validated": True,
    }


def complaint_handler(state: GraphState) -> dict:
    result = _set_handler_fields(Category.COMPLAINT)
    if not state.get("consent_given"):
        result["response"] = (
            "불만 접수를 위해 개인정보 수집에 동의해 주셔야 합니다.\n\n"
            "■ 수집 항목: 고객명, 연락처\n"
            "■ 수집 목적: 불만 접수 및 처리 결과 회신\n"
            "■ 보유 기간: 처리 완료 후 1년\n\n"
            "동의하시겠습니까? (예/아니오)"
        )
    return result


def shipping_handler(state: GraphState) -> dict:
    return {
        "missing_fields": [],
        "response": (
            "배송 안내드립니다.\n\n"
            "■ 평일 오후 3시 이전 주문: 익영업일 도착\n"
            "■ 평일 오후 3시 이후 주문: 2영업일 후 도착\n"
            "■ 공휴일은 영업일에서 제외됩니다.\n\n"
            "추가 배송 관련 문의가 있으시면 말씀해 주세요."
        ),
        "validated": True,
    }


def other_handler(state: GraphState) -> dict:
    last_msg = state["messages"][-1]["content"]
    response = _llm_call(
        "You are a helpful B2B customer service agent for an optics/lens company. Answer in Korean.",
        last_msg,
    )
    return {"missing_fields": [], "response": response, "validated": True}


def collect_fields(state: GraphState) -> dict:
    if state.get("response"):
        return {}
    last_msg = state["messages"][-1]["content"]
    category = Category(state["category"])
    required = REQUIRED_FIELDS.get(category, [])
    collected = dict(state.get("collected_fields") or {})

    still_missing = [f for f in required if f not in collected]
    if still_missing:
        fields_json = json.dumps(dict.fromkeys(still_missing), ensure_ascii=False)
        extraction_prompt = (
            f"Extract these fields from the user message: {still_missing}.\n"
            f"Return ONLY a JSON object like {fields_json}.\n"
            "Fill in values found in the message. Use null for fields NOT mentioned.\n"
            "No markdown, no explanation, just the JSON object."
        )
        raw = _llm_call(extraction_prompt, last_msg)
        raw = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            extracted = json.loads(raw)
            for k, v in extracted.items():
                if v is not None:
                    collected[k] = str(v)
        except json.JSONDecodeError:
            pass

    missing = [f for f in required if f not in collected]
    return {"collected_fields": collected, "missing_fields": missing}


def validate_fields(state: GraphState) -> dict:
    if state.get("missing_fields"):
        return {}
    category = Category(state["category"])
    collected = state.get("collected_fields") or {}

    if category == Category.RETURN:
        ret_qty = collected.get("반품 수량", "0")
        alt_qty = collected.get("대체 수량", "0")
        if ret_qty != alt_qty:
            return {
                "validated": False,
                "response": f"반품 수량({ret_qty})과 대체 수량({alt_qty})이 일치하지 않습니다. 확인 후 다시 알려주세요.",
            }
        dates = _load_json("return_dates.json")
        today = date.today()
        year_key = str(today.year)
        month_key = f"{today.month:02d}"
        period = dates.get("return_periods", {}).get(year_key, {}).get(month_key)
        if period:
            start = datetime.strptime(period["start"], "%Y-%m-%d").date()
            end = datetime.strptime(period["end"], "%Y-%m-%d").date()
            if not (start <= today <= end):
                return {
                    "validated": False,
                    "response": f"현재 반품 가능 기간이 아닙니다. 이번 달 반품 기간: {period['start']} ~ {period['end']}",
                }

    return {"validated": True}


def generate_response(state: GraphState) -> dict:
    if state.get("response"):
        return {}
    missing = state.get("missing_fields", [])
    if missing:
        fields_str = ", ".join(missing)
        return {"response": f"다음 정보를 추가로 알려주세요: {fields_str}"}

    category = Category(state["category"])
    collected = state.get("collected_fields") or {}
    fields_summary = "\n".join(f"- {k}: {v}" for k, v in collected.items())

    prompts_by_category = {
        Category.ORDER: f"주문 접수가 완료되었습니다.\n\n{fields_summary}\n\n확인 후 처리하겠습니다.",
        Category.RETURN: f"반품/대체주문 접수가 완료되었습니다.\n\n{fields_summary}\n\n반품 기간 내 처리됩니다.",
        Category.PRODUCT: f"상품 문의를 확인했습니다.\n\n{fields_summary}\n\n상세 정보를 확인 후 안내드리겠습니다.",
        Category.COMPLAINT: f"불만 접수가 완료되었습니다.\n\n{fields_summary}\n\n담당자가 확인 후 연락드리겠습니다.",
    }
    return {"response": prompts_by_category.get(category, f"접수 완료.\n{fields_summary}")}


# ── Routing ────────────────────────────────────────────────────────


_HANDLER_MAP = {
    Category.ORDER.value: order_handler,
    Category.RETURN.value: return_handler,
    Category.PRODUCT.value: product_handler,
    Category.PROMOTION.value: promo_handler,
    Category.COMPLAINT.value: complaint_handler,
    Category.SHIPPING.value: shipping_handler,
    Category.OTHER.value: other_handler,
}


# ── Helpers ────────────────────────────────────────────────────────


def _set_handler_fields(category: Category) -> dict:
    required = REQUIRED_FIELDS.get(category, [])
    return {"missing_fields": list(required)}


# ── Routing functions ─────────────────────────────────────────────


def _route_category(state: GraphState) -> str:
    cat = state.get("category", "")
    if cat in _HANDLER_MAP:
        return cat
    return Category.OTHER.value


def _should_collect(state: GraphState) -> str:
    if state.get("response"):
        return "generate_response"
    return "collect_fields"


def _should_validate(state: GraphState) -> str:
    if state.get("missing_fields"):
        return "generate_response"
    return "validate_fields"


# ── LangGraph StateGraph ─────────────────────────────────────────


def _build_graph() -> StateGraph:
    g = StateGraph(GraphState)

    g.add_node("parse_intent", parse_intent)
    for name, handler in _HANDLER_MAP.items():
        g.add_node(name, handler)
    g.add_node("collect_fields", collect_fields)
    g.add_node("validate_fields", validate_fields)
    g.add_node("generate_response", generate_response)

    g.set_entry_point("parse_intent")
    g.add_conditional_edges("parse_intent", _route_category, {v: v for v in _HANDLER_MAP})
    for name in _HANDLER_MAP:
        g.add_conditional_edges(name, _should_collect, {
            "collect_fields": "collect_fields",
            "generate_response": "generate_response",
        })
    g.add_conditional_edges("collect_fields", _should_validate, {
        "validate_fields": "validate_fields",
        "generate_response": "generate_response",
    })
    g.add_edge("validate_fields", "generate_response")
    g.add_edge("generate_response", END)

    return g


_compiled = _build_graph().compile()


class Workflow:
    """LangGraph-backed workflow with the same .invoke() interface."""

    def invoke(self, state: GraphState) -> GraphState:
        if not state.get("category"):
            result = _compiled.invoke(dict(state))
            return GraphState(**result)

        # Multi-turn: category already set, skip parse_intent
        handler = _HANDLER_MAP.get(state.get("category", ""), other_handler)
        partial = handler(state)
        merged = {**state, **partial}
        if not merged.get("response"):
            merged = {**merged, **collect_fields(GraphState(**merged))}
        if not merged.get("missing_fields"):
            merged = {**merged, **validate_fields(GraphState(**merged))}
        merged = {**merged, **generate_response(GraphState(**merged))}
        return GraphState(**merged)


workflow = Workflow()
