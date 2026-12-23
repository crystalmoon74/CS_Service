"use client";

import { useCallback, useEffect, useRef, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "";

/* ── Types ─────────────────────────────────────────────────────── */

interface Message {
  role: "user" | "bot";
  content: string;
  category?: string;
  missingFields?: string[];
  validated?: boolean;
  ts?: string;
}

interface ChatResponse {
  session_id: string;
  category: string | null;
  response: string;
  missing_fields: string[];
  validated: boolean;
}

/* ── Category ──────────────────────────────────────────────────── */

const CAT: Record<string, { icon: string; color: string; bg: string }> = {
  주문:        { icon: "🛒", color: "#2563eb", bg: "#eff6ff" },
  "반품/대체주문": { icon: "🔄", color: "#ea580c", bg: "#fff7ed" },
  상품문의:     { icon: "🔍", color: "#059669", bg: "#ecfdf5" },
  "프로모션/행사": { icon: "✨", color: "#7c3aed", bg: "#f5f3ff" },
  불만처리:     { icon: "⚠️", color: "#dc2626", bg: "#fef2f2" },
  배송:        { icon: "🚚", color: "#0891b2", bg: "#ecfeff" },
  기타:        { icon: "💬", color: "#6b7280", bg: "#f9fafb" },
};

const QUICK_ACTIONS = [
  { emoji: "🛒", label: "렌즈 주문", text: "렌즈 주문하고 싶습니다", desc: "원데이·먼슬리 렌즈 주문" },
  { emoji: "🔍", label: "상품 조회", text: "어떤 렌즈 제품이 있나요?", desc: "전체 카탈로그 조회" },
  { emoji: "✨", label: "프로모션", text: "이번 달 프로모션 알려주세요", desc: "진행 중인 할인·행사" },
  { emoji: "🚚", label: "배송 안내", text: "배송 며칠 걸리나요?", desc: "배송 정책 확인" },
];

function ts() {
  return new Date().toLocaleTimeString("ko-KR", { hour: "2-digit", minute: "2-digit" });
}

/* ── App ───────────────────────────────────────────────────────── */

export default function Home() {
  const [msgs, setMsgs] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState("");
  const [category, setCategory] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    setSessionId(crypto.randomUUID());
  }, []);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [msgs, loading]);

  useEffect(() => {
    if (!loading) inputRef.current?.focus();
  }, [loading]);

  const send = useCallback(async (text?: string) => {
    const msg = (text ?? input).trim();
    if (!msg || loading || !sessionId) return;
    setInput("");
    if (inputRef.current) { inputRef.current.style.height = "auto"; }
    setMsgs(p => [...p, { role: "user", content: msg, ts: ts() }]);
    setLoading(true);
    try {
      let res: Response | null = null;
      for (let attempt = 0; attempt < 3; attempt++) {
        try {
          res = await fetch(`${API}/chat`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ session_id: sessionId, message: msg }),
          });
          if (res.ok) break;
          if (res.status === 502 || res.status === 503) {
            if (attempt === 0) setMsgs(p => [...p, { role: "bot", content: "서버를 깨우는 중입니다. 잠시만 기다려 주세요...", ts: ts() }]);
            await new Promise(r => setTimeout(r, 5000));
            continue;
          }
          break;
        } catch {
          if (attempt === 0) setMsgs(p => [...p, { role: "bot", content: "서버를 깨우는 중입니다. 잠시만 기다려 주세요...", ts: ts() }]);
          await new Promise(r => setTimeout(r, 5000));
        }
      }
      if (!res || !res.ok) throw new Error("fetch failed");
      const d: ChatResponse = await res.json();
      setCategory(d.category);
      setMsgs(p => [
        ...p.filter(m => m.content !== "서버를 깨우는 중입니다. 잠시만 기다려 주세요..."),
        { role: "bot", content: d.response, category: d.category ?? undefined, missingFields: d.missing_fields, validated: d.validated, ts: ts() },
      ]);
    } catch {
      setMsgs(p => [
        ...p.filter(m => m.content !== "서버를 깨우는 중입니다. 잠시만 기다려 주세요..."),
        { role: "bot", content: "서버 연결에 실패했습니다. 잠시 후 다시 시도해 주세요.", ts: ts() },
      ]);
    } finally {
      setLoading(false);
    }
  }, [input, loading, sessionId]);

  const reset = () => {
    fetch(`${API}/sessions/${sessionId}`, { method: "DELETE" }).catch(() => {});
    setMsgs([]);
    setCategory(null);
    setSessionId(crypto.randomUUID());
  };

  const onKey = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); }
  };

  const cat = category ? CAT[category] ?? CAT["기타"] : null;

  return (
    <div className="flex h-screen" style={{ background: "var(--bg)" }}>
      {/* ── Main chat area ── */}
      <div className="flex-1 flex flex-col min-w-0">

        {/* Top bar */}
        <header className="shrink-0 h-16 flex items-center justify-between px-6"
          style={{ borderBottom: "1px solid var(--border)", background: "var(--bg)" }}>
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-xl flex items-center justify-center text-lg"
              style={{ background: "var(--accent)", color: "#fff" }}>
              <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M2.036 12.322a1.012 1.012 0 0 1 0-.639C3.423 7.51 7.36 4.5 12 4.5c4.638 0 8.573 3.007 9.963 7.178.07.207.07.431 0 .639C20.577 16.49 16.64 19.5 12 19.5c-4.638 0-8.573-3.007-9.963-7.178Z" />
                <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z" />
              </svg>
            </div>
            <div>
              <h1 className="text-[15px] font-semibold" style={{ color: "var(--fg)" }}>렌즈 아카이브</h1>
              <p className="text-[11px]" style={{ color: "var(--fg-subtle)" }}>B2B 고객 응대 · AI 어시스턴트</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            {cat && (
              <span className="inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium"
                style={{ background: cat.bg, color: cat.color }}>
                <span>{cat.icon}</span> {category}
              </span>
            )}
            <button onClick={reset} className="rounded-lg px-3 py-1.5 text-xs font-medium transition hover:opacity-80"
              style={{ color: "var(--fg-muted)", border: "1px solid var(--border)" }}>
              + 새 대화
            </button>
          </div>
        </header>

        {/* Messages */}
        <div ref={scrollRef} className="flex-1 overflow-y-auto scrollbar-thin">
          <div className="mx-auto max-w-[680px] px-5 py-8">

            {/* Empty state */}
            {msgs.length === 0 && (
              <div className="animate-fade-up">
                {/* Hero */}
                <div className="text-center pt-10 pb-10">
                  <div className="mx-auto mb-5 h-[72px] w-[72px] rounded-2xl flex items-center justify-center"
                    style={{ background: "linear-gradient(135deg, var(--accent) 0%, #40916c 100%)", boxShadow: "0 8px 32px rgba(45,106,79,0.25)" }}>
                    <svg className="h-9 w-9 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.4}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M2.036 12.322a1.012 1.012 0 0 1 0-.639C3.423 7.51 7.36 4.5 12 4.5c4.638 0 8.573 3.007 9.963 7.178.07.207.07.431 0 .639C20.577 16.49 16.64 19.5 12 19.5c-4.638 0-8.573-3.007-9.963-7.178Z" />
                      <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z" />
                    </svg>
                  </div>
                  <h2 className="text-[22px] font-bold mb-1" style={{ color: "var(--fg)" }}>
                    안녕하세요!
                  </h2>
                  <p className="text-sm" style={{ color: "var(--fg-muted)" }}>
                    렌즈 아카이브 고객 서비스입니다. 무엇을 도와드릴까요?
                  </p>
                </div>

                {/* Quick action cards */}
                <div className="grid grid-cols-2 gap-3">
                  {QUICK_ACTIONS.map(({ emoji, label, text, desc }) => (
                    <button key={text} onClick={() => send(text)}
                      className="group flex flex-col items-start rounded-2xl p-4 text-left transition-all duration-200 hover:scale-[1.02]"
                      style={{
                        background: "var(--bg-subtle)",
                        border: "1px solid var(--border)",
                        boxShadow: "var(--shadow-sm)",
                      }}
                      onMouseEnter={e => {
                        e.currentTarget.style.boxShadow = "var(--shadow-md)";
                        e.currentTarget.style.borderColor = "var(--accent)";
                      }}
                      onMouseLeave={e => {
                        e.currentTarget.style.boxShadow = "var(--shadow-sm)";
                        e.currentTarget.style.borderColor = "var(--border)";
                      }}>
                      <span className="text-2xl mb-2">{emoji}</span>
                      <span className="text-[13px] font-semibold mb-0.5" style={{ color: "var(--fg)" }}>{label}</span>
                      <span className="text-[11px]" style={{ color: "var(--fg-subtle)" }}>{desc}</span>
                    </button>
                  ))}
                </div>

                {/* Product showcase */}
                <div className="mt-8 rounded-2xl p-5" style={{ background: "var(--bg-subtle)", border: "1px solid var(--border)" }}>
                  <div className="flex items-center justify-between mb-3">
                    <span className="text-xs font-semibold" style={{ color: "var(--fg-muted)" }}>인기 제품</span>
                    <button onClick={() => send("어떤 렌즈 제품이 있나요?")}
                      className="text-[11px] font-medium transition hover:opacity-70"
                      style={{ color: "var(--accent)" }}>
                      전체 보기 →
                    </button>
                  </div>
                  <div className="grid grid-cols-5 gap-2">
                    {[
                      { name: "누벨리안 클리어", tag: "원데이", color: "#a7f3d0" },
                      { name: "세린보 오트", tag: "컬러", color: "#fde68a" },
                      { name: "모렌비 코코아", tag: "컬러", color: "#d4a574" },
                      { name: "루멜로 슬레이트", tag: "컬러", color: "#94a3b8" },
                      { name: "네리벨 라일락", tag: "컬러", color: "#c4b5fd" },
                    ].map(p => (
                      <button key={p.name} onClick={() => send(`${p.name} 제품 정보 알려주세요`)}
                        className="flex flex-col items-center gap-1.5 rounded-xl p-2 transition hover:opacity-80"
                        style={{ background: "var(--bg)" }}>
                        <div className="h-10 w-10 rounded-full" style={{ background: `radial-gradient(circle at 35% 35%, ${p.color}88, ${p.color})`, boxShadow: `0 2px 8px ${p.color}40` }} />
                        <span className="text-[10px] font-medium text-center leading-tight truncate w-full" style={{ color: "var(--fg)" }}>{p.name}</span>
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* Message list */}
            <div className="space-y-5">
              {msgs.map((m, i) => (
                <div key={i} className={`flex gap-3 animate-fade-up ${m.role === "user" ? "flex-row-reverse" : ""}`}
                  style={{ animationDelay: `${(i % 3) * 50}ms` }}>

                  {/* Avatar */}
                  {m.role === "bot" ? (
                    <div className="shrink-0 mt-1 h-8 w-8 rounded-xl flex items-center justify-center"
                      style={{ background: "var(--accent)", color: "#fff" }}>
                      <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8}>
                        <path strokeLinecap="round" strokeLinejoin="round" d="M2.036 12.322a1.012 1.012 0 0 1 0-.639C3.423 7.51 7.36 4.5 12 4.5c4.638 0 8.573 3.007 9.963 7.178.07.207.07.431 0 .639C20.577 16.49 16.64 19.5 12 19.5c-4.638 0-8.573-3.007-9.963-7.178Z" />
                        <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z" />
                      </svg>
                    </div>
                  ) : (
                    <div className="shrink-0 mt-1 h-8 w-8 rounded-xl flex items-center justify-center text-xs font-semibold"
                      style={{ background: "var(--bg-muted)", color: "var(--fg-muted)" }}>나</div>
                  )}

                  {/* Bubble */}
                  <div className={`flex flex-col max-w-[75%] ${m.role === "user" ? "items-end" : "items-start"}`}>
                    <div className="rounded-2xl px-4 py-3 text-[13.5px] leading-relaxed whitespace-pre-wrap"
                      style={m.role === "user"
                        ? { background: "var(--user-bubble)", color: "var(--user-text)", borderBottomRightRadius: 6 }
                        : { background: "var(--bot-bubble)", color: "var(--fg)", border: "1px solid var(--border)", borderBottomLeftRadius: 6 }
                      }>
                      {m.content}
                    </div>

                    {/* Validated badge */}
                    {m.role === "bot" && m.validated && (
                      <div className="mt-1.5 ml-1 inline-flex items-center gap-1 rounded-full px-2.5 py-0.5"
                        style={{ background: "var(--accent-light)", color: "var(--accent)" }}>
                        <svg className="h-3 w-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
                          <path strokeLinecap="round" strokeLinejoin="round" d="m4.5 12.75 6 6 9-13.5" />
                        </svg>
                        <span className="text-[11px] font-semibold">처리 완료</span>
                      </div>
                    )}

                    {/* Missing fields */}
                    {m.role === "bot" && m.missingFields && m.missingFields.length > 0 && (
                      <div className="mt-1.5 ml-1 flex flex-wrap gap-1.5">
                        {m.missingFields.map(f => (
                          <span key={f} className="inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium"
                            style={{ background: "#fef3c7", color: "#92400e", border: "1px solid #fde68a" }}>
                            <span className="inline-block h-1.5 w-1.5 rounded-full" style={{ background: "#f59e0b" }} />
                            {f}
                          </span>
                        ))}
                      </div>
                    )}

                    <span className="mt-1 text-[10px] px-1" style={{ color: "var(--fg-subtle)" }}>{m.ts}</span>
                  </div>
                </div>
              ))}

              {/* Loading */}
              {loading && (
                <div className="flex gap-3 animate-fade-up">
                  <div className="shrink-0 mt-1 h-8 w-8 rounded-xl flex items-center justify-center"
                    style={{ background: "var(--accent)", color: "#fff" }}>
                    <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M2.036 12.322a1.012 1.012 0 0 1 0-.639C3.423 7.51 7.36 4.5 12 4.5c4.638 0 8.573 3.007 9.963 7.178.07.207.07.431 0 .639C20.577 16.49 16.64 19.5 12 19.5c-4.638 0-8.573-3.007-9.963-7.178Z" />
                      <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z" />
                    </svg>
                  </div>
                  <div className="rounded-2xl px-4 py-3"
                    style={{ background: "var(--bot-bubble)", border: "1px solid var(--border)", borderBottomLeftRadius: 6 }}>
                    <div className="flex gap-1.5 items-center h-5">
                      {[0, 1, 2].map(n => (
                        <div key={n} className="h-2 w-2 rounded-full"
                          style={{ background: "var(--fg-subtle)", animation: `dot-pulse 1.4s ease-in-out ${n * 0.16}s infinite` }} />
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Input */}
        <div className="shrink-0 px-5 pb-5 pt-2">
          <div className="mx-auto max-w-[680px]">
            <div className="flex items-end gap-2 rounded-2xl px-4 py-3 transition-all"
              style={{
                background: "var(--bg-subtle)",
                border: "1px solid var(--border)",
                boxShadow: "var(--shadow-sm)",
              }}>
              <textarea ref={inputRef} value={input}
                onChange={e => setInput(e.target.value)}
                onKeyDown={onKey}
                placeholder="메시지를 입력하세요..."
                disabled={loading}
                rows={1}
                className="flex-1 resize-none bg-transparent text-[14px] outline-none placeholder:opacity-40 disabled:opacity-40"
                style={{ color: "var(--fg)", maxHeight: 120, lineHeight: "1.5" }}
                onInput={e => {
                  const t = e.currentTarget;
                  t.style.height = "auto";
                  t.style.height = Math.min(t.scrollHeight, 120) + "px";
                }}
              />
              <button onClick={() => send()} disabled={loading || !input.trim()}
                className="shrink-0 h-9 w-9 rounded-xl flex items-center justify-center transition-all disabled:opacity-20"
                style={{ background: "var(--accent)", color: "#fff" }}>
                <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M6 12 3.269 3.125A59.769 59.769 0 0 1 21.485 12 59.768 59.768 0 0 1 3.27 20.875L5.999 12Zm0 0h7.5" />
                </svg>
              </button>
            </div>
            <p className="mt-2 text-center text-[10px]" style={{ color: "var(--fg-subtle)" }}>
              렌즈 아카이브 CS · LangGraph · GPT-4o
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
