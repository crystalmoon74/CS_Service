"""Multi-turn conversation tests."""

import httpx

BASE = "http://127.0.0.1:8000"
c = httpx.Client(timeout=60)


def chat(sid: str, msg: str) -> dict:
    r = c.post(f"{BASE}/chat", json={"session_id": sid, "message": msg})
    return r.json()


def test_order_multiturn():
    print("\n=== Test: 주문 멀티턴 ===")
    r1 = chat("mt-order", "렌즈 주문하고 싶습니다")
    print(f"Turn 1: {r1['response'][:100]}")
    print(f"  Missing: {r1['missing_fields']}")

    r2 = chat("mt-order", "ClearVision 렌즈, -2.50, 30박스")
    print(f"Turn 2: {r2['response'][:100]}")
    print(f"  Valid: {r2['validated']}")


def test_complaint_consent():
    print("\n=== Test: 불만처리 동의 흐름 ===")
    r1 = chat("mt-complaint", "배송된 렌즈 품질이 너무 안 좋아요")
    print(f"Turn 1: {r1['response'][:80]}...")

    r2 = chat("mt-complaint", "예")
    print(f"Turn 2 (동의): {r2['response'][:100]}")
    print(f"  Missing: {r2['missing_fields']}")

    r3 = chat("mt-complaint", "김철수, 010-1234-5678, 렌즈 코팅 벗겨짐")
    print(f"Turn 3: {r3['response'][:100]}")
    print(f"  Valid: {r3['validated']}")


def test_promo_single():
    print("\n=== Test: 프로모션 (단일 턴 완결) ===")
    r = chat("mt-promo", "12월 프로모션 알려주세요")
    lines = r["response"].split("\n")
    print(f"Response ({len(lines)} lines): {lines[0]}")
    for line in lines[1:4]:
        print(f"  {line}")
    if len(lines) > 4:
        print(f"  ... +{len(lines)-4} more")
    print(f"  Valid: {r['validated']}")


if __name__ == "__main__":
    test_order_multiturn()
    test_complaint_consent()
    test_promo_single()
    print("\n=== All multi-turn tests done ===")
