"""FastAPI server for B2B customer service chatbot."""

from __future__ import annotations

import logging
import uuid

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.graph import workflow
from app.models import Category, ChatRequest, ChatResponse, GraphState

logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)

app = FastAPI(title="B2B Customer Service Chatbot", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

sessions: dict[str, GraphState] = {}


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    session_id = req.session_id or str(uuid.uuid4())
    state = sessions.get(session_id, GraphState(
        messages=[], category="", collected_fields={},
        missing_fields=[], validated=False, consent_given=False, response="",
    ))

    state["messages"] = state.get("messages", []) + [{"role": "user", "content": req.message}]
    state["response"] = ""

    prev_done = state.get("validated") and not state.get("missing_fields")

    if state.get("category") and state["category"] != "":
        if prev_done:
            state["category"] = ""
            state["collected_fields"] = {}
            state["missing_fields"] = []
            state["validated"] = False
            state["consent_given"] = False
        else:
            category = state["category"]
            cat_enum = Category(category)
            if cat_enum == Category.COMPLAINT and not state.get("consent_given"):
                if req.message.strip() in ("예", "네", "동의", "동의합니다", "yes"):
                    state["consent_given"] = True
                else:
                    state["response"] = "개인정보 수집 동의가 필요합니다. 동의하시겠습니까? (예/아니오)"
                    sessions[session_id] = state
                    return ChatResponse(
                        session_id=session_id, category=category,
                        response=state["response"], missing_fields=[], validated=False,
                    )

    result = workflow.invoke(state)
    sessions[session_id] = result

    return ChatResponse(
        session_id=session_id,
        category=result.get("category"),
        response=result.get("response", ""),
        missing_fields=result.get("missing_fields", []),
        validated=result.get("validated", False),
    )


@app.get("/sessions/{session_id}")
async def get_session(session_id: str):
    state = sessions.get(session_id)
    if not state:
        return {"error": "Session not found"}
    return {
        "session_id": session_id,
        "category": state.get("category"),
        "collected_fields": state.get("collected_fields"),
        "missing_fields": state.get("missing_fields"),
        "validated": state.get("validated"),
    }


@app.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    sessions.pop(session_id, None)
    return {"status": "deleted"}


@app.get("/health")
async def health():
    return {"status": "ok"}
