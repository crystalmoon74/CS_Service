# Decision Log — 사용자 요청 및 의사결정 기록

## 2026-12-23

### D-001: PRD 작성
- **요청**: B2B 광학 렌즈 고객 서비스 챗봇 PRD 작성
- **결정**: LLM + Decisions API 아키텍처, 6개 범주 분류, OpenAI GPT-4o 사용
- **산출물**: Claude Doc PRD (artifact ID: 5e70ec76-2d03-4a15-aa9f-ec446fdba484)

### D-002: 평가 데이터셋 분리
- **요청**: 평가 데이터를 tuning과 holdout으로 분리
- **결정**: tuning 20건 / holdout 15건 분리, holdout은 프롬프트 튜닝 시 참조 금지

### D-003: OpenAI API 전환
- **요청**: Anthropic → OpenAI API로 변경
- **결정**: GPT-4o 사용, OpenAI Chat Completions API

### D-004: 불만처리 개인정보 동의 추가
- **요청**: 불만처리 시 개인정보 수집 동의 프로세스 추가
- **결정**: GDPR/개인정보보호법 준수, 고객명/연락처 수집 전 동의 필수

### D-005: DLL 정책 우회 (Phase 1)
- **상황**: Windows Smart App Control이 C 확장 DLL 차단 (LangGraph, OpenAI SDK, scikit-learn)
- **결정**: 순수 Python 대안 사용 — httpx 직접 호출, 순수 Python Workflow 클래스
- **해소**: Smart App Control 해제 후 모든 패키지 정상 동작 (D-008)

### D-006: 반품 가능 기간 분류 변경
- **요청**: "반품 가능 기간이 언제인가요?" → 반품/대체주문으로 분류 (기타 아님)
- **결정**: 반품 관련 정책 질문도 반품/대체주문 범주에 포함
- **반영**: v3 프롬프트, holdout 레이블 수정

### D-007: 배송 카테고리 추가
- **요청**: "납기/배송" 관련 문의에 대한 별도 라우트 필요
- **결정**: 7번째 범주 "배송" 추가, 배송 정책 기반 자동 응답
- **배송 정책**: 
  1. 평일 오후 3시 이전 주문 → 익영업일 도착 (시간 미명시)
  2. 평일 오후 3시 이후 주문 → 2영업일 후 도착
  3. 공휴일 제외
- **반영**: models.py, graph.py, classifier.py, 프롬프트 v3, 데이터셋 확장

### D-008: Smart App Control 해제
- **요청**: scikit-learn 사용을 위해 Windows 정책 해제 방법 안내
- **결정**: Smart App Control 끔 (비가역적, Windows 재설치 필요)
- **결과**: scikit-learn, OpenAI SDK, LangGraph 모두 정상 동작

### D-009: 로그 체계 구축
- **요청**: 단계별 평가 결과/수정 사항 로그 기록, 사용자 추가 요청/결정 사항 로그 기록
- **결정**: logs/eval_log.md (평가 결과), logs/decision_log.md (의사결정 기록) 생성
- **용도**: 최종 보고서 작성 시 참조

### D-010: LangGraph 마이그레이션
- **요청**: Smart App Control 해제 후 LangGraph StateGraph로 마이그레이션
- **변경 내용**:
  1. 순수 Python Workflow → LangGraph StateGraph 기반으로 전환
  2. 12개 노드: __start__, parse_intent, 7개 핸들러(주문/반품/상품/프로모션/불만/배송/기타), collect_fields, validate_fields, generate_response
  3. 조건부 엣지: parse_intent→카테고리별 핸들러, 핸들러→collect/response, collect→validate/response
  4. 멀티턴 대화: category 설정 시 parse_intent 건너뛰고 핸들러→collect→validate→response 직접 실행
- **테스트 결과**: 멀티턴(주문/불만처리/프로모션) 3건, 배송 단일턴, 반품 기간 문의 모두 통과

### D-011: UI 아티팩트 디자인 리뉴얼
- **요청**: 채팅 UI를 아티팩트 스타일로 변경
- **변경 내용**:
  1. 사이드바 추가: 대화 목록, 새 대화 버튼, 브랜드(OpticsCS)
  2. 헤더 개선: 카테고리 아이콘 뱃지, 연결 상태 표시
  3. 환영 화면: 그라디언트 아이콘, 4개 카테고리별 제안 카드 (2×2 그리드)
  4. 메시지 버블: 봇 아바타 아이콘, 사용자 아바타, 타임스탬프
  5. 필드 뱃지: 아이콘 포함 pill 스타일, "처리 완료" 뱃지 개선
  6. 풋터: 버전/기술 스택 표시 (OpticsCS v3 · LangGraph · GPT-4o)
- **브라우저 테스트**: 주문 멀티턴 2턴 완료 확인

### D-012: UI 최신 트렌드 반영 + 제품 카탈로그 연동
- **요청**: 최신 챗봇 UI 트렌드 반영, 제품 카탈로그(products.txt) 연동
- **참고**: jform.co.kr 챗봇 화면 20선, lens-catalog-test-kr 카탈로그 사이트
- **UI 변경**:
  1. 색상 체계: 블루→딥그린(#2d6a4f) 광학 브랜드 톤
  2. 사이드바 제거 → 싱글 패널 중심 레이아웃 (최신 트렌드)
  3. CSS 변수 기반 라이트/다크 모드
  4. fadeUp 애니메이션, 호버 카드 효과
  5. 제품 쇼케이스: 렌즈 색상 원형 아이콘 5개, 클릭 시 상세 조회
  6. 브랜드명: "OpticsCS" → "렌즈 아카이브"
- **백엔드 변경**:
  1. app/data/products.json: 10개 제품 카탈로그 (products.txt 기반)
  2. product_handler: 제품명 매칭→상세 정보, 키워드 필터링, 전체 목록 반환
- **테스트**: 전체 카탈로그 조회, 세린보 오트 상세 조회, eval F1=1.0000 유지

### D-013: Public 배포 (GitHub Pages + Render)
- **요청**: 완성된 챗봇을 Public 사이트에 배포
- **검토 옵션**: 아티팩트 임베딩, GitHub Pages 단독, Vercel+Supabase, GitHub Pages+Render
- **결정**: GitHub Pages (프론트엔드 정적 호스팅) + Render (FastAPI 백엔드)
- **이유**: 무료 티어, Python 백엔드 그대로 유지, 코드 변경 최소화
- **변경 내용**:
  1. next.config.ts: 프로덕션 시 `output: 'export'`, basePath 지원, 개발 시 rewrites 유지
  2. page.tsx: `NEXT_PUBLIC_API_URL` 환경변수로 API 주소 분리
  3. requirements.txt: Render 배포용 패키지 목록
  4. render.yaml: Render 서비스 설정 (uvicorn, 환경변수)
  5. .github/workflows/deploy-pages.yml: GitHub Actions → Pages 자동 배포
  6. .gitignore: Python/Node/IDE 파일 제외
- **아키텍처**: Browser → GitHub Pages (정적 프론트) → Render (FastAPI 백엔드) → OpenAI API
