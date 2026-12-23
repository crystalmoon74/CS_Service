"""Quick chat endpoint test across all 6 categories."""

import json
import httpx

BASE = "http://127.0.0.1:8000"

tests = [
    ("test-order", "주문", "ClearVision 렌즈 -2.50 도수로 30박스 주문하고 싶습니다"),
    ("test-return", "반품/대체주문", "주문번호 ORD-2026-1234 건 반품 접수하려고요. 5박스 반품하고 EcoLens로 5박스 대체 주문합니다"),
    ("test-product", "상품문의", "블루라이트 차단 렌즈 종류가 어떤 게 있나요?"),
    ("test-promo", "프로모션/행사", "이번 달 프로모션 뭐 있나요?"),
    ("test-complaint", "불만처리", "지난번 배송된 렌즈에 스크래치가 있어서 클레임 걸려고요"),
    ("test-other", "기타", "영업시간이 어떻게 되나요?"),
]


def run():
    client = httpx.Client(timeout=60)
    for sid, expected, msg in tests:
        print(f"\n{'='*60}")
        print(f"[{expected}] {msg[:40]}...")
        resp = client.post(f"{BASE}/chat", json={"session_id": sid, "message": msg})
        data = resp.json()
        match = "OK" if data.get("category") == expected else f"MISMATCH (got: {data.get('category')})"
        print(f"  Category: {data.get('category')} [{match}]")
        print(f"  Response: {data.get('response', '')[:120]}")
        print(f"  Missing:  {data.get('missing_fields', [])}")
        print(f"  Valid:    {data.get('validated', False)}")


if __name__ == "__main__":
    run()
