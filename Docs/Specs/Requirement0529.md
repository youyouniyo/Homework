# Confluence AI Readability 평가 Agent 상세 설계

## 1. 개요

이 문서는 사용자가 Confluence page URL을 입력하면 해당 문서를 읽어와 AI-readable한 문서인지 평가하고, 수정이 필요한 문구와 AI추천 문구를 제안하는 Agent 서비스의 상세 설계를 정의한다.

서비스의 핵심 목표는 다음과 같다.

- Confluence 문서를 사람이 아닌 AI Agent도 안정적으로 이해할 수 있는 형태인지 평가한다.
- Admin이 평가 기준을 버전 단위로 관리할 수 있게 한다.
- Evaluator 역할의 3개 LLM이 독립적으로 평가하고, Aggregator(최종 LLM)가 Evaluator의
  결과를 참고하여 최종 점수 및 평가를 한다.
- 결과 화면에서 원문 구조를 최대한 유지하면서 수정 필요 문구를 하이라이트한다.
- 사용자가 AI추천 문구를 preview에 반영하거나 원복할 수 있게 한다.
- 수정 반영한 결과를 토대로 결과 화면에서 재평가를 진행 할 수 있고, 재 평가시 기존 평가방법과
  동일하게 Evaluator 역할의 3개 LLM이 독립적으로 평가하고, Aggregator(최종 LLM)가 Evaluator의 결과를 참고하여 최종 점수 및 평가를 한다.
- 사용자의 반영/원복 상태, 평가 이력, 모델별 평가 결과를 저장한다.

초기 구현은 내부 사용을 전제로 하며, Confluence 직접 수정 기능은 포함하지 않는다.

### 초기 MVP 범위

초기 MVP에는 다음 기능을 포함한다.

- Confluence URL 기반 문서 수집
- AI-readable 평가 실행
- 3개 Evaluator LLM과 1개 Aggregator LLM 기반 평가
- 긴 문서 chunk 평가
- 평가 결과 화면
- AI추천 문구 반영/원복
- HTML 우선 본문 Copy
- 수정된 preview 재평가
- 일반 사용자 본인 평가 이력 조회
- 평가 당시 sanitized HTML 스냅샷 기반 과거 결과 재현
- Admin Dashboard
- 평가 기준 버전 관리
- 프롬프트 버전 관리
- Admin 시스템 설정
- Evaluator/Aggregator 모델 목록 관리
- Admin 전체 평가 이력 조회
- SAML 기반 AD 인증

초기 MVP에서 제외하는 기능은 다음과 같다.

- Confluence 직접 업데이트
- Confluence short link 지원
- Admin 사용자/권한 관리 화면
- PostgreSQL 이전
- 평가 기준 import/export
- Slack 또는 Teams 알림
- 평가 결과 PDF/HTML 내보내기
- 평가 결과 확정
- 후기 작성
- 포인트 지급

## 2. 주요 사용자와 권한

### 일반 사용자

일반 사용자는 다음 기능을 사용할 수 있다.

- 본인의 과거 평가 이력 조회 (Conflence 문서 Title, URL, 평가 날짜, 문서 평가 등급)
- Confluence page URL 입력
- 평가 요청
- 평가중 화면 확인
- 최종결과 화면 확인
- AI추천 문구 반영/원복
- 본문 Copy
- 재평가

### Admin

Admin은 다음 기능을 사용할 수 있다.

- Admin Dashboard 조회
- 평가 기준 관리
- 평가 이력 전체 조회
- 시스템 설정 조회
- 평가 프롬프트 관리


권한 판단은 애플리케이션에서 수행한다.

- `role = user`: 본인 계정의 과거 평가 이력 조회, Main, 평가중, 최종결과 화면 접근 가능
- `role = admin`: 일반 사용자 기능 + Admin Dashboard, 평가 기준 관리, 평가 이력, 시스템 설정 접근 가능

모든 Admin API는 `role == admin` 검증을 반드시 수행한다.

## 3. 전체 화면 흐름

서비스의 기본 사용자 흐름은 다음과 같다.

1. 사용자가 Main 화면에 접속한다
2. 평가가 필요한 Confluence page URL을 입력 하거나 또는 이전에 평가한 문서의 평가 결과를 선택 할 수 있다.
3. 이전에 평가한 문서의 평가 결과를 선택 하는 경우, 이전 평가 결과를 불러 온다.
3. Confluence page URL을 입력 하고 `평가 시작` 버튼을 클릭한다.
4. 평가 Job이 생성된다.
5. 사용자는 별도 평가중 화면으로 이동한다.
6. 서버는 Confluence 페이지를 읽고, 문서 구조를 분석하고, 여러 LLM 평가를 수행한다.
7. 평가가 완료되면 최종결과 화면으로 이동한다.
8. 사용자는 수정 제안을 검토하고, AI추천 문구를 반영하거나 원복한다.
9. 사용자는 본문 Copy를 통해 수정된 preview 본문을 복사할 수 있다.
10. 사용자는 수정된 Preview를 다시 평가 진행 할 수 있다.
11. 재평가는 새로운 평가 Job으로 생성하며, 원본 평가 결과와 연결하여 이력을 보존한다.
12. 최초 평가와 재평가는 동일한 최종결과 화면을 사용한다.
13. 재평가 결과가 이전 평가보다 하락한 경우 동일 화면 안에서 하락 사유를 함께 표시한다.

Admin 흐름은 다음과 같다.

1. Admin이 Admin Dashboard에 접근한다.
2. 운영 지표, 최근 평가 이력, 운영 알림을 확인한다.
3. 평가 기준 관리, 평가 이력, 시스템 설정 화면으로 이동한다.
4. 평가 기준은 버전 단위로 관리한다.
5. 평가에 사용된 기준 버전은 수정하거나 삭제할 수 없다.
6. 변경이 필요하면 기존 버전을 복제해 새 버전을 만든다.
7. 평가에 필요한 프롬프트를 버전 단위로 관리 한다.

## 4. Main 화면 설계

Main 화면은 사용자 진입 화면이다.

### 사용자 인사 영역

Main 화면 최상단에는 SAML/AD 인증으로 확인된 사용자 이름을 기반으로 별도 인사 영역을 표시한다.
이 영역은 URL 입력 영역과 분리하여 화면 중앙에 배치한다.
우측 상단에는 사용자 정보 패널을 별도로 표시하지 않는다.

예상 안내 문구:
```text
안녕하세요. ***(사용자 이름)님
```


### 상단 URL 입력 영역

상단에는 사용자가 Confluence page URL을 입력할 수 있는 입력칸을 둔다.
서비스명과 URL 입력 영역은 중앙 정렬한다.

구성 요소:

- 서비스명: `AI Friendly Document Agent`
- 화면 제목: `Confluence 문서 AI-readable 평가`
- Confluence URL 입력칸
- `평가 시작` 버튼
- 지원 URL 안내
- 예상 소요 시간 안내

`평가 시작` 버튼은 파란색 primary action으로 표시한다.

예상 안내 문구:

```text
Confluence page URL을 입력하면 문서 구조와 표현을 분석합니다.
예상 소요 시간: 약 30초-2분
```

### 하단 이전 평가 이력 조회 화면

URL 입력 영역 아래에는 로그인한 사용자 기준으로 이전 평가 했던 이력의 화면을 보여준다.

출력될 내용:

- COnfluence 페이지 Title
- Confluence URL
- 평가일
- 문서 평가 최종 점수


Main 화면에는 평가 결과 요약 홍보 패널을 두지 않는다.

## 5. 평가중 화면 설계

평가 시작 후 사용자는 별도 평가중 화면으로 이동한다.
재시도 가능한 오류가 발생하는 경우 최대 2회 자동 Re-try 한다.

### 목적

평가가 오래 걸릴 수 있으므로 사용자가 현재 진행 상황을 이해하고 기다릴 수 있게 한다.

### 화면 구성

문구:
```text
평가중입니다

Confluence 문서를 읽고 AI-readable 기준으로 분석하고 있습니다.
여러 LLM이 독립적으로 평가한 뒤, Aggregator LLM이 한번 더 검토합니다.

```

만약 재시도 가능한 오류가 발생하여 자동 Re-try 하는 경우
```text
평가중입니다

평가중 에러가 발생하여 다시 Re-try 합니다.

```


표시 정보:

- 평가 대상 페이지 이름
- 평가 대상 URL
- 진행률 bar
- 진행률
- 예상 잔여 시간
- 사용자가 이해하기 쉬운 현재 진행 상태 문구
- 단계별 상태
- `평가 취소` 버튼
- `재시도` 버튼

평가 대상 페이지 이름과 URL은 status bar 위에 표시한다.
진행률 bar는 단일 bar 형태로 표시하고, 진행 중인 느낌이 나도록 차분한 gradient를 사용할 수 있다.
status bar 하단 중앙에는 회전하는 spinner 또는 유사한 진행 indicator를 표시한다.
진행률과 예상 잔여 시간은 status bar 하단 우측에 한 줄로 표시한다.
기술 상태값(`evaluating_models` 등)은 전면 문구로 노출하지 않고, 사용자가 이해하기 쉬운 문장으로 설명한다.
Retry가 발생하거나 발생 가능한 경우에도 별도 박스가 아니라 현재 상태 문구 안에서 자연스럽게 안내한다.

### 평가 상태값

평가 Job 상태는 다음 값을 사용한다.

- `queued`: 평가 대기
- `fetching_confluence`: Confluence 페이지 불러오는 중
- `parsing_document`: 문서 구조 분석 중
- `evaluating_models`: 여러 LLM 독립 평가 중
- `aggregating`:  Aggregator 판정 중
- `completed`: 평가 완료
- `retrying`: 재시도 가능한 오류 발생 후 자동 재시도 중
- `failed`: 평가 실패
- `cancelled`: 평가 취소

자동 재시도 대상:

- Confluence API timeout
- 일시적 네트워크 오류
- LLM rate limit
- LLM timeout
- structured output 검증 실패

자동 재시도 제외 대상:

- Confluence 인증 실패
- Confluence 페이지 접근 권한 없음
- Confluence 페이지 없음
- LLM API key 오류
- 사용자가 취소한 평가

## 6. 최종결과 화면 설계

최종결과 화면은 평가 리포트와 문서 리뷰 기능을 함께 제공한다.
최초 평가 결과와 재평가 결과는 별도 화면으로 분리하지 않고 동일한 화면 구조를 사용한다.
재평가 결과인 경우에만 이전 평가 대비 변화 정보를 조건부로 표시한다.

### 상단 액션 영역

상단 오른쪽에는 `새 평가 시작하기` 버튼을 둔다.

동작:

- Main 화면으로 이동
- 기존 평가 결과와 반영/원복 상태는 DB에 유지
- URL 입력칸은 비워진 상태로 시작

### 상단 결과 요약 영역

최종결과 화면 전체는 하나의 report shell 레이아웃으로 감싸 리포트처럼 보이게 구성한다.
상단에는 문서 전체 평가 요약 카드와 평가 항목별 등급 카드를 배치한다.
문서 전체 평가 요약 카드의 가로 폭을 평가 항목별 등급 카드보다 넓게 둔다.

왼쪽 카드: `문서 전체 평가 요약`

- 문서 제목
- 평가 기준 버전
- 평가 완료 시각
- AI-readable 판정
- 3-5줄 전체 평가 요약
- 평가결과 등급
- 수정 제안 건수
- 주요 리스크
- 재평가 여부
- 이전 평가 대비 등급 변화

문서 전체 평가 요약 카드에서는 평가 요약 문장을 먼저 표시한다.
그 아래에 `평가결과`와 `수정 제안` 정보를 배치한다.
평가결과 등급은 모서리가 살짝 둥근 네모 박스 안에 크게 표시한다.
예상 표시 형식:

```text
평가결과
B 등급
```

수정 제안 정보는 등급 박스 옆에 표시하며, 수정 제안 건수와 주요 리스크를 함께 보여준다.

오른쪽 카드: `평가 항목별 점수표`

- 평가항목명
- 등급
- 재평가인 경우 이전 등급 대비 변화

평가 항목별 등급 영역은 문서 전체 평가 요약보다 좁은 가로 폭으로 표시한다.
평가 항목별 등급에는 색상 배지를 사용하지 않고 일반 텍스트 등급으로 표시한다.
점수는 화면에 도출하지 않고 A~E 등급만 노출 한다. 점수 및 각 Evaluator 모델 별 점수, Aggregator 판정 상세는 기본 화면에 바로 노출하지 않는다. 필요 시 Admin 평가 이력 상세에서 조회한다.

### 재평가 비교 영역

재평가 결과인 경우 최종결과 화면 안에 이전 평가 대비 변화 영역을 표시한다.
최초 평가 결과인 경우 이 영역은 표시하지 않는다.

표시 항목:

- 이전 전체 등급
- 재평가 전체 등급
- 등급 상승/유지/하락 여부
- 항목별 등급 변화
- 하락한 평가항목 목록
- 하락 사유
- 추천 다음 조치

재평가 결과가 이전 평가보다 낮아진 경우:

- 화면에서 `재평가 결과가 이전 평가보다 낮아졌습니다` 안내를 표시한다.
- 하락한 평가항목별로 하락 사유를 표시한다.
- 하락 사유는 Aggregator 또는 비교 분석 step이 생성한다.
- 사용자는 기존 최종결과 화면의 제안 카드에서 특정 제안을 원복할 수 있다.
- 재평가 결과는 실패로 처리하지 않고 정상 평가 결과로 저장한다.

### Confluence page preview 영역

왼쪽 본문 영역에는 Confluence 원문을 복사한 preview를 표시한다.

요구사항:

- 평가 결과 화면은 평가 당시 저장한 sanitized HTML 스냅샷을 기준으로 preview를 재현한다.
- 과거 평가 이력을 다시 열 때도 Confluence 최신 원문을 다시 조회하지 않고, 저장된 스냅샷을 사용한다.
- Confluence 원문 구조를 최대한 유지하고, Confluence 페이지 느낌이 나게 구성한다.
- 제목, 폰트 크기, 표, 이미지, 목록 구조를 최대한 유지한다.
- Preview화면 밖으로 글이나 표가 표시 되지 않도록 한다.
  넘어가는 경우 Preview에서 줄바꿈을 한다
- 수정이 필요한 문구는 노란색 하이라이트로 표시한다.
- AI추천 문구를 반영한 경우 파란색 하이라이트로 변경한다.
- 선택 중인 문구는 outline 등으로 강조할 수 있다.
- `본문 Copy` 버튼은 `Confluence page preview` 영역의 우측 상단에 배치한다.

`본문 Copy` 버튼 동작:

- 현재 preview에 반영된 본문 내용을 클립보드에 복사한다.
- 복사 포맷은 HTML을 우선 사용하여 제목, 표, 목록, 링크 구조를 최대한 유지한다.
- 브라우저 또는 권한 문제로 HTML 복사가 실패하면 plain text로 fallback 복사한다.
- 사용자는 복사한 내용을 Confluence에 직접 붙여넣어 반영한다.
- 이 서비스는 Confluence 원문을 직접 업데이트하지 않는다.

하이라이트 문구 클릭 동작:

- 문구 수정 제안이 있는 패널들 중에서 관련 카드로 자동 스크롤한다.

### 오른쪽 문구별 수정 제안 패널

오른쪽 패널에는 문서 위치 순서대로 수정 제안을 표시한다.
수정 제안이 많아져도 preview와 함께 보기 쉽도록 `compact 목록 + 선택 상세` 구조로 구성한다.

초기 버전에서는 필터, 검색, 평가항목별 그룹핑을 제공하지 않는다.

목록 구성:

- 제안 순번
- 평가항목 또는 짧은 분류명
- 저장 상태
- 수정 대상 문구의 짧은 preview

선택 상세 구성:

- 수정 대상 문구
- 평가항목
- 평가 내용
- 분석결과
- AI추천
- `반영하기` 버튼
- `원복하기` 버튼
- 저장 상태

목록/상세 동작:

- 우측 목록 row를 클릭하면 같은 패널의 상세 내용이 선택된 제안 기준으로 변경된다.
- 우측 목록 row를 클릭하면 해당 문구가 있는 preview 위치로 부드럽게 자동 스크롤한다.
- preview의 하이라이트 문구를 클릭하면 관련 우측 목록 row가 선택되고, 상세 내용도 함께 변경된다.
- 선택 중인 preview 문구와 우측 목록 row는 시각적으로 강조한다.

### 반영/원복 동작

`반영하기` 클릭 시:

- preview의 해당 문구가 AI추천 문구로 변경된다.
- 하이라이트 색상이 파란색으로 변경된다.
- 제안 상태가 `applied`로 변경된다.
- 변경 상태를 즉시 DB에 자동 저장한다.
- 새로고침 또는 화면 이탈 후 재접속해도 저장된 반영 상태를 유지한다.
- `suggestion_actions`에 `apply` 이력을 기록한다.
- 저장 성공 시 상태 카운트를 갱신한다.
- `반영하기` 버튼은 파란색 primary action으로 표시한다.

`원복하기` 클릭 시:

- preview의 해당 문구가 원문으로 복구된다.
- 하이라이트 색상이 노란색으로 변경된다.
- 제안 상태가 `reverted` 또는 `pending`으로 변경된다.
- 변경 상태를 즉시 DB에 자동 저장한다.
- 새로고침 또는 화면 이탈 후 재접속해도 저장된 원복 상태를 유지한다.
- `suggestion_actions`에 `revert` 이력을 기록한다.

자동 저장 실패 시:

- UI 상태를 이전 상태로 되돌린다.
- 해당 카드에 오류 메시지를 표시한다.
- `다시 시도` 버튼을 제공한다.


## 7. Admin Dashboard 설계

Admin Dashboard는 운영 현황을 한 화면에서 보여주고 각 관리 화면으로 이동하는 허브 역할을 한다.

### 상단 지표

상단에는 다음 운영 지표를 표시한다.

- 오늘 평가 문서 수
- 일일 평가자수
- 평균 평가 완료 시간
- 오늘 평가 실패 건수
- 평균 점수
- AI추천용어 적용율
- LLM간 평가 일치율(등급 기준)
- 문서 평가 점수 표준 편차
- 문서 평가 점수 포화도
- 활성 기준 버전

`일일 평가자수`는 오늘 평가를 수행한 고유 사용자 수이다.

`AI추천용어 적용율`은 전체 AI추천 중 사용자가 `반영하기`로 적용한 비율이다.


### 관리 진입 카드

Dashboard에는 다음 관리 진입 카드를 둔다.

- 평가 기준 관리
- 프롬프트 관리
- 평가 이력
- 시스템 설정

### 프롬프트 관리

Admin은 Evaluator와 Aggregator가 사용하는 프롬프트를 버전 단위로 관리한다.

프롬프트 버전 정책:

- 활성 프롬프트 버전은 역할별로 하나만 존재한다.
- 프롬프트 역할은 `evaluator`, `aggregator`, `comparison`으로 구분한다.
- 평가 실행 시 사용된 프롬프트 버전 ID를 결과에 저장한다.
- 평가에 한 번이라도 사용된 프롬프트 버전은 수정하거나 삭제할 수 없다.
- 프롬프트 변경이 필요하면 기존 버전을 복제해서 새 버전을 만든다.
- 더 이상 사용하지 않는 프롬프트 버전은 보관 처리한다.
- Admin은 draft 프롬프트 버전이 검증을 통과하면 바로 활성 버전으로 배포할 수 있다.
- 프롬프트 버전 활성화 시 같은 역할의 기존 active 버전은 자동으로 archived 또는 locked 처리한다.
- 활성화 전에는 필수 입력 변수와 structured output 요구사항을 검증한다.

### 시스템 설정

Admin은 운영 중 조정이 필요한 평가 설정과 LLM 모델 목록을 관리할 수 있다.

Admin UI에서 수정 가능한 설정:

- 기본 불일치 threshold
- 평가항목별 개별 threshold
- A~E 등급 경계값
- 최종 점수 기본값: 평균 또는 중앙값
- LLM timeout
- LLM retry 횟수
- chunk 최대 token 수
- LLM raw response 저장 여부
- LLM raw response 보관기간
- Evaluator 모델 목록
- Aggregator 모델
- Comparison 모델
- 모델별 활성/비활성 상태

chunk 최대 token 수:

- 기본값은 `6000` tokens로 한다.
- Admin 시스템 설정에서 변경할 수 있다.
- 최소값은 `1000`, 최대값은 현재 활성 Evaluator 모델 context 한도를 넘지 않도록 검증한다.
- chunk 최대 token 수는 문서 분할 기준으로 사용하며, prompt와 structured output 여유 token을 고려해 설정한다.

LLM raw response 저장 설정:

- 기본값은 `off`로 한다.
- Admin 시스템 설정에서 `on/off`를 변경할 수 있다.
- `off`인 경우 `parsed_response`만 저장하고 `raw_response`는 저장하지 않는다.
- `on`인 경우 `raw_response`를 저장하되 Admin만 조회할 수 있다.
- raw response 보관기간은 Admin 시스템 설정에서 관리한다.
- 보관기간이 지난 raw response는 삭제 또는 마스킹한다.
- 일반 사용자는 raw response를 조회할 수 없다.

Admin UI에서 수정하지 않는 설정:

- `OPENAI_API_KEY`
- LLM API base URL
- Confluence 인증 정보
- SAML/AD 인증 설정

API key와 외부 연동 인증 정보는 환경변수 또는 배포 설정으로만 관리한다.

### 최근 평가 이력

최근 평가 목록을 간략히 표시한다.

표시 항목:

- 문서명
- 점수
- 등급
- 상태
- 날짜
- 평가 요청자

### 운영 알림

운영 알림에는 다음 정보를 표시한다.

- 최근 실패 평가
- 기준 버전 상태
- LLM 모델 상태
- Confluence 연결 상태

## 8. 평가 기준 관리 설계

평가 기준은 버전 단위로 관리한다.

### 기준 버전 정책

- 활성 기준 버전은 하나만 존재한다.
- 평가 실행 시 사용된 기준 버전 ID를 결과에 저장한다.
- 평가에 한 번이라도 사용된 기준 버전은 수정할 수 없다.
- 평가에 사용된 기준 버전은 삭제할 수 없다.
- 기준 변경이 필요하면 기존 버전을 복제해서 새 버전을 만든다.
- 더 이상 사용하지 않는 기준 버전은 보관 처리한다.
- Admin은 draft 기준 버전이 검증을 통과하면 바로 활성 버전으로 배포할 수 있다.
- 기준 버전 활성화 시 기존 active 버전은 자동으로 archived 또는 locked 처리한다.
- 가중치 검증을 통과해야 활성 버전으로 배포할 수 있다.

### 평가 기준 구조

평가 기준은 다음 계층으로 구성된다.

- 평가 기준 버전
- 평가항목
- 평가내용
- 평가내용별 가중치

한 평가항목 안의 평가내용별 가중치 합계는 100%여야 한다.

### 다중 LLM 평가 설정

Admin은 다중 LLM 평가 설정을 관리할 수 있다.

설정 항목:

- 기본 불일치 threshold
- 평가항목별 개별 threshold
- 최종 점수 기본값: 평균 또는 중앙값
- 재판정 방식: Evaluator LLM간 불일치 항목만 Aggregator 재판정
- A~E 등급 경계값

초기 정책:

- 기본 최종 점수는 평균/중앙값 기반으로 계산한다.
- Evaluator LLM 모델 간 점수 차이가 Admin threshold 이상이면 Aggregator가 해당 항목을 재판정한다.
- A~E 등급은 Admin이 설정한 등급 경계값을 기준으로 산출한다.
- 등급 경계값은 서로 겹치지 않아야 하며, 0-100 전체 구간을 빠짐없이 포함해야 한다.

## 9. 평가 이력 관리

일반 사용자는 본인이 요청한 평가 이력 목록을 조회할 수 있다.

Admin은 전체 평가 이력을 조회할 수 있다.

평가 이력에서 조회할 수 있는 정보:

- 평가 요청 일시
- 요청 사용자
- Confluence URL
- 문서 제목
- 평가 기준 버전
- 프롬프트 버전
- 전체 점수
- 전체 등급
- 평가 상태
- 사용된 LLM 모델 목록
- 각 Evaluator LLM별 평가 결과
- Aggregator 재판정 항목
- 실패 사유
- 모델별 parsed response
- 모델별 raw response 저장이 활성화된 경우 제한 접근
- 최종 결과
- 제안 반영/원복 상태

## 10. 사용자 인증

사내 SAML 기반 AD 인증 규격에 따라 Main 접속 시 인증 처리하고, 각 페이지에 세션을 유지 한다.

사용자 식별 정책:

- 애플리케이션의 주 사용자 식별자는 AD의 `employee_id`를 사용한다.
- SAML assertion에서 `employee_id`를 필수 attribute로 수신한다.
- `employee_id`가 없는 사용자는 로그인은 실패 처리하고 관리자 문의 메시지를 표시한다.
- SAML `NameID`, AD `objectGUID`, `sAMAccountName`, email, name은 사용자 매핑과 감사 추적을 위해 함께 저장한다.
- email과 name은 변경 가능한 프로필 정보로 취급하고, 평가 이력의 소유권 판단에는 사용하지 않는다.
- 동일 `employee_id` 사용자가 재로그인하면 SAML attribute 기준으로 email, name, 부서 등 프로필 정보를 갱신한다.
- Admin 권한은 초기 버전에서 DB의 `users.role` 값을 기준으로 판단한다.

필수 SAML attribute:

- `employee_id`
- `email`
- `name`

권장 SAML attribute:

- `saml_name_id`
- `ad_object_guid`
- `sam_account_name`
- `department`

## 11. Confluence 연동

Confluence 문서 수집은 Python 패키지 `atlassian-python-api`를 사용한다.

환경변수:

- `CONFLUENCE_INTERNAL_BASE_URL`

Confluence 인증 정책:

- Confluence API 호출 시 username은 SAML/AD로 인증된 사용자의 ID를 사용한다.
- 기본 username은 `users.employee_id`를 사용한다.
- 사내 Confluence 인증 정책상 다른 AD 속성이 필요한 경우 `sam_account_name`을 username으로 매핑할 수 있도록 adapter에서 구성 가능하게 한다.
- Confluence password는 username과 동일한 값으로 인증 adapter에서 `confluence_password` 변수로 구성한다.
- `confluence_username`과 `confluence_password`를 조합해 Confluence API를 호출한다.
- password 값은 로그, LLM prompt, raw response에 포함하지 않는다.

Confluence URL 변환 정책:

- 사용자가 입력한 Confluence URL은 그대로 API 호출에 사용하지 않는다.
- 서버는 입력 URL에서 page ID 또는 page 식별 정보를 추출한다.
- API 호출 시 입력 URL의 scheme/host는 사내 mirror Confluence host로 변환한다.
- 입력 URL의 path/query는 page 식별을 위해 그대로 유지한다.
- 입력 URL의 fragment는 API 호출에 사용하지 않는다.
- mirror host는 `CONFLUENCE_INTERNAL_BASE_URL`에 정의한다.
- 입력 host 값과 관계없이 API 호출 base URL은 항상 `CONFLUENCE_INTERNAL_BASE_URL`을 사용한다.
- 변환된 내부 URL이 허용된 Confluence 내부 호스트가 아니면 평가 Job을 생성하지 않는다.

URL 변환 예시:

```text
입력 URL: http://confluence.com/space/page
내부 접근 URL: http://mirror-confluence.com/space/page
```

변환 규칙:

- `http://confluence.com` 부분을 `CONFLUENCE_INTERNAL_BASE_URL` 값으로 치환한다.
- `/space/page` path는 유지한다.
- query string이 있는 경우 query string도 유지한다.
- fragment(`#...`)는 제거한다.
- 입력 host가 달라도 path/query만 추출하고 base URL은 동일하게 `CONFLUENCE_INTERNAL_BASE_URL`을 사용한다.

인증 예시:

```python
from atlassian import Confluence
import os

confluence_username = current_user.employee_id
confluence_password = confluence_username
confluence_base_url = os.environ["CONFLUENCE_INTERNAL_BASE_URL"]

confluence = Confluence(
    url=confluence_base_url,
    username=confluence_username,
    password=confluence_password,
)
```

Confluence Cloud 환경에서는 `confluence_password`에 실제 비밀번호 대신 Atlassian API Token을 넣을 수 있다.

문서 수집 흐름:

1. 사용자가 Confluence page URL을 입력한다.
2. 서버가 URL에서 page ID 또는 page 식별 정보를 추출한다.
3. 서버가 입력 URL의 scheme/host를 사내 mirror Confluence host 기준 URL로 변환한다.
4. Confluence API로 페이지 본문을 조회한다.
5. 원문 HTML 또는 storage format은 preview 보존용으로 저장한다.
6. LLM 평가용으로는 HTML에서 텍스트, 제목 구조, 표, 목록, 링크 정보를 추출한다.
7. 문서가 LLM context 한도를 초과할 수 있는 경우 섹션 단위 chunk로 분리하여 평가한다.

지원 URL 형식:

- `pageId` 기반 URL: `/pages/viewpage.action?pageId=...`
- pretty URL: `/spaces/{spaceKey}/pages/{pageId}/{pageTitle}`

초기 버전에서는 Confluence short link와 기타 리다이렉트 URL은 지원하지 않는다.

## 12. LangGraph 평가 파이프라인

평가 파이프라인은 LangGraph로 구현한다.

LLM 호출은 LangChain을 사용한다.

LLM 응답 검증은 Pydantic structured output을 사용한다.

### 그래프 흐름

```text
START
→ create_job
→ fetch_confluence_page
→ parse_document
→ split_document_chunks
→ load_active_criteria
→ run_parallel_llm_evaluations
→ merge_chunk_evaluations
→ compare_model_scores
→ needs_aggregation?
  → yes: run_aggregator
  → no: calculate_final_scores
→ compare_with_previous_result?
→ generate_final_suggestions
→ save_evaluation_result
→ needs_retry_evaluation?
  → yes: retry_evaluation?
  → no: END
```

### Node 역할

`create_job`

- `evaluation_jobs` 생성
- 상태를 `queued`로 저장

`fetch_confluence_page`

- 인증 adapter에서 구성한 `confluence_username`, `confluence_password`로 Confluence 인증
- 사용자가 입력한 page URL에서 page ID 또는 page 식별 정보 추출
- 입력 URL을 사내 Confluence 내부 호스트 주소로 변환한 뒤 문서 조회
- 상태를 `fetching_confluence`로 저장

`parse_document`

- preview용 원문 HTML 저장
- preview 재현용 sanitized HTML 스냅샷 저장
- LLM 입력용 정규화 텍스트와 문서 구조 추출
- 상태를 `parsing_document`로 저장

`split_document_chunks`

- 문서 길이가 설정된 chunk 기준을 초과하면 제목/섹션 구조 기준으로 chunk를 생성
- chunk 크기는 LLM 입력용 정규화 텍스트의 token 수 기준으로 판단
- 한 섹션이 최대 token 수를 초과하면 paragraph, table, list 단위로 추가 분할
- 각 chunk에는 원문 위치, heading, section, order 정보를 포함
- 표나 목록은 가능한 한 같은 chunk 안에 유지
- 각 chunk에는 `token_count`를 저장

`load_active_criteria`

- 활성 기준 버전 조회
- 평가항목, 평가내용, 가중치, threshold 로드
- 활성 프롬프트 버전 조회

`run_parallel_llm_evaluations`

- 여러 LLM이 같은 문서 또는 같은 chunk와 같은 기준으로 독립 평가
- 모델별 parsed response 저장
- LLM raw response는 Admin 시스템 설정에서 저장이 활성화된 경우에만 제한적으로 저장
- 상태를 `evaluating_models`로 저장

`merge_chunk_evaluations`

- chunk별 평가 결과를 문서 전체 평가 결과로 병합
- chunk별 제안은 문서 원문 위치 순서대로 정렬
- 전체 점수는 chunk의 `token_count` 기준 길이 가중 평균과 평가항목 가중치를 함께 고려하여 산출
- 병합 결과에도 모델별 근거와 chunk 출처를 보존

`compare_model_scores`

- 평가항목별 평균, 중앙값, 편차 계산
- Admin threshold 초과 항목 식별

`run_aggregator`

- 편차가 큰 항목만 Aggregator가 재판정
- 재판정 이유 저장
- 상태를 `aggregating`으로 저장

`calculate_final_scores`

- 편차가 작으면 평균/중앙값 기반으로 최종 점수 산출

`compare_with_previous_result`

- 재평가 Job인 경우 원본 평가 결과와 재평가 결과를 비교
- 전체 등급 변화와 평가항목별 등급 변화를 계산
- 재평가 결과가 하락한 평가항목을 식별
- 재평가 결과가 이전 평가보다 하락한 항목이 있는 경우에만 별도 comparison LLM chain을 호출한다.
- comparison LLM chain은 하락 사유와 추천 다음 조치를 생성한다.
- comparison LLM chain 호출 또는 structured output 검증이 실패해도 재평가 결과는 실패 처리하지 않는다.
- comparison LLM chain 실패 시 규칙 기반 fallback 메시지를 하락 사유로 저장한다.
- 재평가 결과가 상승 또는 유지된 경우에는 comparison LLM chain을 호출하지 않고 규칙 기반 비교 결과만 저장한다.
- 비교 결과와 하락 사유를 최종결과 화면에서 사용할 수 있도록 저장

`generate_final_suggestions`

- 모델별 제안 병합
- 같은 원문 문구에 대한 중복 제안 병합
- 문서 위치 순서대로 정렬

`save_evaluation_result`

- 평가 결과, 항목별 점수, 최종 제안 저장
- 상태를 `completed`로 저장

`retry_evaluation`

- 제안 내용을 반영한 preview 본문을 기준으로 새로운 평가 Job을 생성하여 재평가 진행
- 새 Job은 원본 `evaluation_result_id`를 참조하여 최초 평가와 재평가 이력을 연결
 


### LangGraph State

```python
class EvaluationState(TypedDict):
    job_id: int
    user_id: int
    source_result_id: int | None
    confluence_url: str
    page_id: str | None
    document_title: str | None
    original_html: str | None
    normalized_text: str | None
    document_structure: dict | None
    document_chunks: list[dict]
    criteria_version_id: int | None
    evaluator_prompt_version_id: int | None
    aggregator_prompt_version_id: int | None
    criteria: dict | None
    model_results: list[dict]
    score_comparison: dict | None
    aggregation_required: bool
    aggregator_result: dict | None
    previous_result_comparison: dict | None
    final_result: dict | None
    error: str | None
```

## 13. LLM API 호출 설정

LLM API 호출은 LangChain을 통해 수행한다.

LLM API 호출 환경 변수는 'env'파일에서만 사용한다.
환경변수 명에는 모델명을 사용 하지 않는다.
 Eval_LLM_1 , Eval_LLM_2, Eval_LLM_3, Agge_LLM_1

평가 파이프라인은 LangGraph가 제어하고, 각 LLM 호출 Node는 LangChain chain으로 구성한다. LLM 응답은 Pydantic structured output으로 검증한다.

### 환경변수

초기 버전에서는 OpenAI 호환 API 사용을 기본으로 한다.

필수 환경변수:

```env
OPENAI_API_KEY=...
LLM_EVALUATION_MODELS=gpt-4.1,gpt-4.1-mini,o4-mini
LLM_AGGREGATOR_MODEL=gpt-4.1
LLM_COMPARISON_MODEL=gpt-4.1
LLM_TIMEOUT_SECONDS=120
LLM_MAX_RETRIES=2
LLM_TEMPERATURE=0
```

환경변수 설명:

- `OPENAI_API_KEY`: LLM API 호출용 key
- `LLM_EVALUATION_MODELS`: 독립 평가에 사용할 모델 목록
- `LLM_AGGREGATOR_MODEL`: Aggregator(최종 재판정 LLM)에 사용할 모델
- `LLM_COMPARISON_MODEL`: 재평가 하락 사유 분석에 사용할 모델
- `LLM_TIMEOUT_SECONDS`: LLM 호출 timeout
- `LLM_MAX_RETRIES`: LLM 호출 실패 시 재시도 횟수
- `LLM_TEMPERATURE`: 평가 일관성을 위한 temperature 값

초기 기본값:

- 평가 모델 수: 3개
- Aggregator 모델 수: 1개
- Comparison 모델 수: 1개
- temperature: `0`
- timeout: `120초`
- max retries: `2회`

운영 중 모델 목록, timeout, retry 횟수는 Admin 시스템 설정에서 변경할 수 있다.
환경변수의 모델 설정값은 초기 기본값 또는 시스템 설정이 비어 있을 때의 fallback으로 사용한다.

### 모델 역할

LLM 모델은 다음 역할로 나뉜다.

- `evaluator`: 문서와 평가 기준을 독립적으로 평가하는 모델
- `aggregator`: 모델 간 점수 차이가 큰 항목을 최종 재판정하는 모델
- `comparison`: 재평가 결과가 이전 평가보다 하락한 경우 하락 사유와 추천 다음 조치를 생성하는 모델

각 evaluator는 같은 문서와 같은 평가 기준을 입력받지만, 서로의 결과는 보지 않는다.

Aggregator는 다음 정보를 입력받는다.

- 원문 문서 구조
- 평가 기준
- 모델별 평가 결과
- 평균 점수
- 중앙값
- 점수 편차
- Admin threshold
- 모델별 평가 근거

### LangChain 호출 예시

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model=model_name,
    temperature=0,
    timeout=120,
    max_retries=2,
)

prompt = ChatPromptTemplate.from_messages([
    ("system", "You are an AI-readable document evaluator."),
    ("user", "Document:\n{document}\n\nCriteria:\n{criteria}")
])

chain = prompt | llm.with_structured_output(EvaluationResult)

result = chain.invoke({
    "document": normalized_document,
    "criteria": criteria_json,
})
```

Aggregator 호출 예시:

```python
aggregator_llm = ChatOpenAI(
    model=aggregator_model_name,
    temperature=0,
    timeout=120,
    max_retries=2,
)

aggregator_chain = aggregator_prompt | aggregator_llm.with_structured_output(AggregatedResult)

aggregator_result = aggregator_chain.invoke({
    "document": normalized_document,
    "criteria": criteria_json,
    "model_results": model_results,
    "score_comparison": score_comparison,
})
```

Comparison 호출 예시:

```python
comparison_llm = ChatOpenAI(
    model=comparison_model_name,
    temperature=0,
    timeout=120,
    max_retries=2,
)

comparison_chain = comparison_prompt | comparison_llm.with_structured_output(ResultComparison)

comparison_result = comparison_chain.invoke({
    "previous_result": previous_result_json,
    "current_result": current_result_json,
    "applied_suggestions": applied_suggestions_json,
    "criteria": criteria_json,
})
```

### Structured output 검증

LLM 응답은 반드시 Pydantic 모델로 검증한다.

검증 실패 시 처리:

1. 같은 모델로 1회 재시도한다.
2. 재시도 실패 시 해당 모델 결과를 `failed`로 저장한다.
3. 성공한 evaluator 수가 최소 기준 이상이면 평가를 계속한다.
4. 성공한 evaluator 수가 최소 기준 미만이면 평가 Job을 실패 처리한다.

초기 최소 기준:

- 평가 모델 3개 중 2개 이상 성공하면 평가 계속
- 1개 이하만 성공하면 평가 실패

### 호출 결과 저장

각 LLM 호출 결과는 `llm_model_results`에 저장한다.

저장 항목:

- 모델명
- 모델 역할
- parsed response
- raw response 저장이 활성화된 경우 raw response
- 호출 성공/실패 여부
- 실패 사유
- 호출 시작 시각
- 호출 종료 시각

raw response는 기본 저장하지 않는다. 디버깅과 품질 점검을 위해 Admin 시스템 설정에서 raw response 저장을 허용한 경우에만 저장하며, Admin만 접근할 수 있다.
raw response를 저장하는 경우에도 prompt 구성 단계에서 Confluence 인증 정보나 환경변수 값은 절대 포함하지 않고, 설정된 보관기간 이후 삭제 또는 마스킹한다.

### 실패와 재시도 정책

LLM API 호출 실패 유형:

- timeout
- rate limit
- API key 오류
- 모델 응답 형식 오류
- structured output 검증 실패

처리 정책:

- timeout 또는 일시적 오류는 `LLM_MAX_RETRIES`만큼 재시도한다.
- rate limit은 짧은 backoff 후 재시도한다.
- API key 오류는 재시도하지 않고 즉시 실패 처리한다.
- structured output 검증 실패는 같은 모델로 1회 재시도한다.
- Aggregator 실패 시 평균/중앙값 기반 결과를 fallback으로 사용하고, Admin 평가 이력에 Aggregator 실패를 기록한다.
- 자동 재시도 중에는 평가 Job 상태를 `retrying`으로 저장하고, 재시도 횟수와 마지막 실패 사유를 기록한다.

### 비용과 호출량 관리

평가 1회당 기본 LLM 호출 수:

- evaluator 모델 3회
- Aggregator 0-1회

Aggregator는 모든 평가에서 호출하지 않는다. Admin threshold 이상으로 모델 간 점수 차이가 발생한 항목이 있을 때만 호출한다.

추후 비용이 증가하면 다음 최적화를 고려한다.

- 평가 모델 수 축소
- 문서 길이에 따른 모델 선택
- 긴 문서 chunk 평가 최적화
- 동일 문서 재평가 cache
- Aggregator 호출 조건 강화

## 14. 다중 LLM 평가 전략

평가 품질을 높이기 위해 여러 LLM이 독립적으로 평가한다.

### 평가 방식

초기 방식은 Panel Review 방식으로 한다.

1. 여러 LLM이 서로의 결과를 보지 않고 독립 평가한다.
2. 시스템이 모델별 점수 차이와 제안을 비교한다.
3. 점수 차이가 threshold 이상인 항목은 Aggregator가 재판정한다.
4. 최종 결과에는 평균, 중앙값, 편차, Aggregator 재판정 여부를 저장한다.

### 점수 산출

- 각 모델은 평가항목별 0-100점 점수를 반환한다.
- 시스템은 평가항목별 평균과 중앙값을 계산한다.
- 기본 최종 점수는 중앙값을 우선 사용한다.
- 단, Admin 설정에 따라 평균을 기본값으로 사용할 수 있다.
- 점수 편차가 threshold 이상이면 Aggregator가 최종 점수를 재산정한다.
- 사용자에게는 점수가 아닌 A~E등급까지 분류하여 등급기준으로만 보여준다
- A~E 등급 경계값은 Admin 설정을 따른다.

### LLM 평가 응답 JSON

```json
{
  "model_name": "model_name",
  "evaluation_summary": "문서 전체 평가 요약",
  "overall_score": 72,
  "overall_grade": "B",
  "ai_readable_status": "needs_improvement",
  "criteria_results": [
    {
      "criteria_item_id": 1,
      "criteria_name": "구조 명확성",
      "score": 84,
      "grade": "A",
      "comment": "제목과 목록 구조는 비교적 명확합니다.",
      "details": [
        {
          "criteria_detail_id": 11,
          "score": 90,
          "weight": 40,
          "comment": "제목 계층이 논리적으로 구성되어 있습니다."
        }
      ]
    }
  ],
  "suggestions": [
    {
      "criteria_item_id": 2,
      "criteria_name": "맥락 충분성",
      "original_text": "적절히 확인하고 조치한다",
      "evaluation_content": "확인 대상과 조치 기준이 모호합니다.",
      "analysis_result": "AI가 입력값과 완료 조건을 구분하기 어렵습니다.",
      "recommended_text": "알림 ID, 오류율, 영향 API를 확인한 뒤 심각도 기준에 따라 조치한다.",
      "severity": "medium",
      "document_position_hint": {
        "heading": "API 장애 대응 절차",
        "section": "1. 장애 확인",
        "order": 1
      }
    }
  ]
}
```

### Aggregator 응답 JSON

```json
{
  "final_summary": "최종 평가 요약",
  "overall_score": 72,
  "overall_grade": "B",
  "ai_readable_status": "needs_improvement",
  "criteria_scores": [
    {
      "criteria_item_id": 2,
      "criteria_name": "맥락 충분성",
      "model_scores": [
        { "model_name": "model_a", "score": 68 },
        { "model_name": "model_b", "score": 82 },
        { "model_name": "model_c", "score": 60 }
      ],
      "average_score": 70,
      "median_score": 68,
      "score_spread": 22,
      "threshold": 15,
      "aggregator_used": true,
      "final_score": 66,
      "final_grade": "C",
      "aggregator_reason": "모델 간 편차가 threshold를 초과했고, 원문에서 전제 조건 누락이 명확하므로 낮은 점수에 가깝게 조정했습니다."
    }
  ],
  "final_suggestions": [
    {
      "source_model_names": ["model_a", "model_c"],
      "criteria_item_id": 2,
      "original_text": "적절히 확인하고 조치한다",
      "evaluation_content": "확인 대상과 조치 기준이 모호합니다.",
      "analysis_result": "절차 실행에 필요한 입력값과 완료 조건이 생략되어 있습니다.",
      "recommended_text": "알림 ID, 오류율, 영향 API를 확인한 뒤 심각도 기준에 따라 조치한다.",
      "severity": "medium",
      "document_position_hint": {
        "heading": "API 장애 대응 절차",
        "section": "1. 장애 확인",
        "order": 1
      }
    }
  ]
}
```

## 15. 데이터 모델

초기 버전은 SQLite를 사용한다.

단일 서버와 소규모 내부 사용을 전제로 빠르게 개발한다. 추후 사용량이 늘면 PostgreSQL로 이전할 수 있도록 RDB 호환적인 스키마를 유지한다.

### users

- `id`
- `employee_id`
- `saml_name_id`
- `ad_object_guid`
- `sam_account_name`
- `email`
- `name`
- `department`
- `role`: `user`, `admin`
- `status`: `active`, `inactive`
- `last_login_at`
- `created_at`
- `updated_at`

### criteria_versions

- `id`
- `version_name`
- `status`: `draft`, `active`, `archived`, `locked`
- `is_active`
- `locked_at`
- `published_at`
- `created_by`
- `created_at`
- `updated_at`

### criteria_items

- `id`
- `criteria_version_id`
- `name`
- `description`
- `display_order`
- `is_active`

### criteria_item_details

- `id`
- `criteria_item_id`
- `content`
- `weight`
- `display_order`
- `is_active`

### evaluation_jobs

- `id`
- `requested_by`
- `source_result_id`
- `evaluation_type`: `original`, `retry`
- `confluence_url`
- `confluence_page_id`
- `status`
- `criteria_version_id`
- `retry_count`
- `last_error_code`
- `started_at`
- `completed_at`
- `failed_reason`

### evaluation_results

- `id`
- `evaluation_job_id`
- `document_title`
- `original_html`
- `sanitized_html`
- `normalized_text`
- `chunking_used`
- `chunk_count`
- `evaluator_prompt_version_id`
- `aggregator_prompt_version_id`
- `overall_score`
- `overall_grade`
- `summary`
- `ai_readable_status`
- `is_retry_result`
- `previous_result_id`
- `grade_delta`
- `regression_detected`
- `regression_summary`
- `created_at`

### result_comparisons

- `id`
- `evaluation_result_id`
- `previous_result_id`
- `overall_previous_grade`
- `overall_current_grade`
- `overall_change`: `improved`, `unchanged`, `regressed`
- `regression_detected`
- `regression_reason`
- `recommended_next_action`
- `created_at`

### criteria_score_deltas

- `id`
- `result_comparison_id`
- `criteria_item_id`
- `previous_grade`
- `current_grade`
- `change`: `improved`, `unchanged`, `regressed`
- `regression_reason`
- `created_at`

### llm_model_results

- `id`
- `evaluation_result_id`
- `model_name`
- `model_role`
- `chunk_index`
- `raw_response`
- `raw_response_retention_until`
- `parsed_response`
- `created_at`

### document_chunks

- `id`
- `evaluation_result_id`
- `chunk_index`
- `heading`
- `section`
- `content`
- `normalized_text`
- `document_position`
- `token_count`
- `created_at`

### prompt_versions

- `id`
- `version_name`
- `role`: `evaluator`, `aggregator`, `comparison`
- `status`: `draft`, `active`, `archived`, `locked`
- `is_active`
- `system_prompt`
- `user_prompt_template`
- `required_variables`
- `structured_output_schema`
- `locked_at`
- `published_at`
- `created_by`
- `created_at`
- `updated_at`

### system_settings

- `id`
- `setting_key`
- `setting_value`
- `description`
- `updated_by`
- `created_at`
- `updated_at`

등급 경계값은 `system_settings`에 저장하며, 설정값은 JSON 구조로 관리한다.

### llm_model_settings

- `id`
- `model_name`
- `model_role`: `evaluator`, `aggregator`, `comparison`
- `display_order`
- `is_active`
- `timeout_seconds`
- `max_retries`
- `temperature`
- `created_at`
- `updated_at`

### criteria_scores

- `id`
- `evaluation_result_id`
- `criteria_item_id`
- `final_score`
- `final_grade`
- `average_score`
- `median_score`
- `score_spread`
- `threshold`
- `aggregator_used`
- `aggregator_reason`

### suggestions

- `id`
- `evaluation_result_id`
- `criteria_item_id`
- `original_text`
- `recommended_text`
- `current_text`
- `evaluation_content`
- `analysis_result`
- `document_position`
- `status`: `pending`, `applied`, `reverted`
- `created_at`
- `updated_at`

### suggestion_actions

- `id`
- `suggestion_id`
- `action`: `apply`, `revert`
- `before_text`
- `after_text`
- `acted_by`
- `acted_at`

## 16. 보안과 운영 정책

### Confluence 계정 정보

Confluence API 호출은 인증 adapter에서 구성한 username/password 변수를 사용한다.

- `confluence_username`
- `confluence_password`

Confluence username 매핑 우선순위:

1. `users.employee_id`
2. 사내 Confluence 인증 정책상 필요한 경우 `users.sam_account_name`

Confluence password 매핑:

- 인증 adapter에서 `confluence_password` 변수로 구성한다.
- 기본값은 `confluence_username`과 동일하게 설정한다.
- username이 `users.employee_id`이면 password도 `users.employee_id`를 사용한다.
- username이 `users.sam_account_name`이면 password도 `users.sam_account_name`을 사용한다.
- 환경변수명에 password 값을 직접 고정하지 않는다.

비밀번호는 로그에 출력하지 않는다.
사용자 ID와 비밀번호는 LLM prompt에 포함하지 않는다.

### Confluence 내부 호스트 변환

- 사용자가 입력한 Confluence URL의 host는 직접 신뢰하지 않는다.
- 서버는 입력 URL에서 page ID 또는 page 식별 정보만 추출한다.
- 실제 API 호출 base URL은 `CONFLUENCE_INTERNAL_BASE_URL` 환경변수 값을 사용한다.
- 입력 host와 관계없이 path/query만 유지하고 base URL은 항상 `CONFLUENCE_INTERNAL_BASE_URL`로 치환한다.
- 변환 결과가 허용된 사내 Confluence 내부 호스트가 아니면 요청을 거부한다.
- 변환 전 입력 URL과 변환 후 내부 URL은 감사 목적의 metadata로 저장할 수 있지만, 인증 정보는 포함하지 않는다.

### Admin 권한

초기 버전에서는 DB 직접 입력으로 Admin 권한을 관리한다.
초기 버전의 모든 Admin은 동일 권한을 가진다.
Admin은 Dashboard, 평가 기준 관리, 프롬프트 관리, 모델 설정, 시스템 설정, 전체 평가 이력에 접근할 수 있다.

사용자/권한 관리 화면은 이번 범위에서 제외한다.

### 평가 결과 접근

- 일반 사용자도 본인의 평가이력을 조회 할 수 있다
- Admin은 전체 평가 이력을 조회할 수 있다.
- 일반 사용자 이력 조회와 결과 화면 재현에는 sanitized `original_html`, `normalized_text`, parsed 평가 결과, 제안 반영/원복 상태를 사용한다.
- LLM raw response는 일반 사용자에게 노출하지 않는다.

### 원문과 LLM 응답 저장

- 과거 평가 결과 화면을 재현하기 위해 Confluence 원문은 sanitized HTML 형태로 저장한다.
- 과거 평가 이력을 다시 열 때는 평가 당시 저장된 sanitized HTML 스냅샷을 사용한다.
- 과거 평가 결과 화면 재현 시 Confluence 최신 원문을 다시 조회하지 않는다.
- LLM 평가용 정규화 텍스트와 문서 구조 정보는 저장한다.
- LLM raw response는 기본 저장하지 않는다.
- Admin 시스템 설정에서 raw response 저장을 활성화한 경우에도 Admin만 접근 가능하며, 보관기간 이후 삭제 또는 마스킹한다.
- 시스템 로그에는 Confluence 본문, LLM prompt, LLM raw response를 남기지 않는다.

### Confluence 직접 업데이트

초기 버전에서는 Confluence 페이지 직접 업데이트를 지원하지 않는다.

사용자는 `본문 Copy`로 수정된 preview 본문을 복사한 뒤 Confluence에 직접 반영해야 한다.

## 17. 에러 처리

### URL 형식 오류

- Main 화면에서 URL 형식을 검증한다.
- 잘못된 URL이면 평가 Job을 생성하지 않는다.

### Confluence 인증 실패

- 평가중 화면에서 실패 상태로 전환한다.
- 메시지: `Confluence 인증에 실패했습니다. 관리자에게 문의해주세요.`

### 페이지 접근 권한 없음

- 메시지: `해당 Confluence 페이지를 읽을 권한이 없습니다.`

### 페이지 없음

- 메시지: `입력한 URL에 해당하는 Confluence 페이지를 찾을 수 없습니다.`

### LLM 평가 실패

- 일부 모델만 실패한 경우, 성공한 모델 수가 최소 기준 이상이면 평가를 계속한다.
- 최소 기준 미만이면 평가 실패로 처리한다.

### Aggregator 실패

- Aggregator 실패 시 기본 평균/중앙값 기반 결과를 사용한다.
- Admin 이력에는 Aggregator 실패 로그를 남긴다.

### Comparison LLM 실패

- Comparison LLM 실패 시 재평가 결과는 실패 처리하지 않는다.
- 하락한 항목과 이전/현재 등급 변화는 그대로 저장한다.
- 하락 사유에는 규칙 기반 fallback 메시지를 저장한다.
- fallback 메시지: `하락 사유 생성에 실패했습니다. 하락한 평가항목과 변경된 제안 내용을 확인해주세요.`
- Admin 이력에는 Comparison LLM 실패 로그를 남긴다.

### 자동 저장 실패

- 반영/원복 자동 저장 실패 시 UI를 이전 상태로 되돌린다.
- 제안 카드에 오류 메시지와 `다시 시도` 버튼을 표시한다.

## 18. 시스템 개발 구조

초기 기술 스택:

- Backend: Python FastAPI
- Agent workflow: LangGraph
- LLM integration: LangChain
- Data validation: Pydantic
- Database: SQLite
- Frontend: React

Backend는 다음 계층으로 구성한다.

- API/Framework layer: FastAPI router, request/response schema, auth dependency
- Interface Adapters layer: DB repository, Confluence client, LLM client, SAML adapter
- Application layer: 평가 Job orchestration, Admin use case, 사용자 이력 use case
- Domain layer: 평가 기준, 프롬프트 버전, 평가 결과, 제안, 등급 산출 정책

Frontend는 다음 주요 영역으로 구성한다.

- Main 화면과 본인 평가 이력
- 평가중 화면
- 최종결과 화면
- Confluence page preview와 하이라이트 상호작용
- compact 목록 + 선택 상세 구조의 문구별 수정 제안 패널
- Admin Dashboard
- 평가 기준 관리
- 프롬프트 관리
- 시스템 설정과 모델 목록 관리
- Admin 평가 이력

Multi LLM으로부터 결과를 받아야 하는 경우 Backend에서 async 병렬 호출로 처리한다.
동시 접속 사용자 30명을 고려하여 평가 Job은 별도 worker 프로세스와 DB 기반 queue로 처리한다.

### 평가 Job 실행 구조

- FastAPI는 평가 Job 생성, 상태 조회, 결과 조회 API를 제공한다.
- 평가 요청 시 `evaluation_jobs`에 `queued` 상태의 Job을 생성한다.
- 별도 worker 프로세스는 DB에서 `queued` Job을 가져와 LangGraph 평가 파이프라인을 실행한다.
- worker는 단계별로 Job 상태, 진행률, retry 횟수, 마지막 오류를 DB에 저장한다.
- Frontend 평가중 화면은 polling 방식으로 Job 상태를 조회한다.
- polling 주기는 기본 2초로 한다.
- Job 상태가 `completed`, `failed`, `cancelled` 중 하나가 되면 polling을 중지한다.
- polling API 실패가 일시적으로 발생하면 화면에는 마지막으로 받은 상태를 유지하고, 짧은 안내 메시지를 표시한다.
- 서버 재시작 후에도 `queued`, `retrying`, 실행 중이던 Job을 기준으로 복구 가능하도록 설계한다.
- 초기 버전에서는 SQLite 기반 queue를 사용한다.
- 초기 MVP에서는 worker 1개만 실행한다.
- SQLite는 WAL mode를 사용하여 읽기/쓰기 동시성 리스크를 줄인다.
- worker N개 병렬 처리는 향후 구현 필요 항목으로 분리한다.
- 추후 PostgreSQL 이전 시 row locking 기반 worker N개 병렬 처리로 확장한다.

## 19. 주요 API 설계

초기 MVP에서는 다음 API를 제공한다.
상세 request/response schema는 구현 단계에서 Pydantic 모델로 정의한다.

### 사용자/인증 API

- `GET /api/me`: 현재 로그인 사용자 정보 조회
- `POST /api/auth/saml/callback`: SAML 인증 callback 처리
- `POST /api/logout`: 세션 종료

### 평가 API

- `POST /api/evaluations`: Confluence URL 기반 평가 Job 생성
- `POST /api/evaluations/{result_id}/retry`: 현재 preview 상태 기반 재평가 Job 생성
- `GET /api/evaluation-jobs/{job_id}`: 평가 Job 상태, 진행률, 오류 정보 조회
- `POST /api/evaluation-jobs/{job_id}/cancel`: 평가 Job 취소
- `GET /api/evaluation-results/{result_id}`: 평가 결과 상세 조회
- `GET /api/evaluation-results/{result_id}/comparison`: 재평가 비교 결과 조회
- `GET /api/my/evaluation-results`: 본인 평가 이력 목록 조회

### 제안/Preview API

- `PATCH /api/suggestions/{suggestion_id}/apply`: AI추천 문구 반영
- `PATCH /api/suggestions/{suggestion_id}/revert`: 제안 원복
- `GET /api/evaluation-results/{result_id}/preview`: 저장된 sanitized HTML preview 조회

### Admin API

모든 Admin API는 `role == admin` 검증을 수행한다.

- `GET /api/admin/dashboard`: 운영 지표와 알림 조회
- `GET /api/admin/evaluation-results`: 전체 평가 이력 목록 조회
- `GET /api/admin/evaluation-results/{result_id}`: Admin 평가 결과 상세 조회
- `GET /api/admin/criteria-versions`: 평가 기준 버전 목록 조회
- `POST /api/admin/criteria-versions`: 평가 기준 버전 생성
- `POST /api/admin/criteria-versions/{version_id}/clone`: 평가 기준 버전 복제
- `POST /api/admin/criteria-versions/{version_id}/activate`: 평가 기준 버전 활성화
- `GET /api/admin/prompt-versions`: 프롬프트 버전 목록 조회
- `POST /api/admin/prompt-versions`: 프롬프트 버전 생성
- `POST /api/admin/prompt-versions/{version_id}/clone`: 프롬프트 버전 복제
- `POST /api/admin/prompt-versions/{version_id}/activate`: 프롬프트 버전 활성화
- `GET /api/admin/settings`: 시스템 설정 조회
- `PATCH /api/admin/settings`: 시스템 설정 수정
- `GET /api/admin/llm-model-settings`: LLM 모델 설정 목록 조회
- `PATCH /api/admin/llm-model-settings`: LLM 모델 설정 수정

## 20. 시스템 로그 처리

- 시스템에서 발생하는 로그는 에러 핸들링을 위해 .log파일로 날짜 별로 생성 한다.
   파일 포맷 : Evaluation_log_YYMMDD.log
   로그 형식 : YYYY-MM-DD HH:MM:SS - LEVEL - JOB ID - message
   LEVEL 
    DEBUG : 상세한 디버깅 정보 (API URL, 페이로드 등)
    INFO : 일반적인 작업 정보 (평가시작/완료, 모델 호출 등)
    WARNING : 경고 메세지 (API키 없음, Timeout)
    ERROR : 오류 메세지 (API 호출 실패, 파싱 실패 등)


## 21. 추후 확장

추후 확장 후보:

- Confluence 직접 업데이트
- Confluence short link 지원
- 사용자별 평가 이력 화면
- Admin 사용자/권한 관리 화면
- Admin 역할 세분화
- PostgreSQL 이전
- worker N개 병렬 처리
- 평가 기준 import/export
- Specialist Agent 구조
- 문서 유형별 평가 기준 분리
- Slack 또는 Teams 알림
- 평가 결과 PDF/HTML 내보내기
- 평가 결과 확정
- 후기 작성
- 포인트 지급
