# AI Friendly Document Agent

Confluence 문서를 AI-readable 관점으로 평가하고, 수정 제안과 재평가 흐름을 제공하는 Agent 프로젝트입니다.

초보자와 여러 개발자가 함께 수정해도 전체 프로그램이 쉽게 깨지지 않도록 `frontend`, `backend`, `worker`, `tests`, `Docs`를 분리합니다.

## 폴더 구조

```text
AIF0529/
├─ frontend/                 # 화면만 수정하는 곳
├─ backend/                  # API 서버와 Agent 핵심 로직
├─ worker/                   # 오래 걸리는 평가 Job 처리
├─ tests/                    # 자동 테스트
├─ data/                     # 실행 중 생성/관리되는 JSON 데이터
└─ Docs/                     # 요구사항과 목업 문서
```

## 어디를 수정해야 하나요?

```text
화면 문구/레이아웃 수정       -> frontend/
API 응답 형식 수정            -> backend/app/main.py
평가 흐름 수정                -> backend/app/services/evaluation_service.py
Confluence URL 변환 수정      -> backend/app/services/confluence_service.py
LLM 호출 방식 수정            -> backend/app/llm_client.py
프롬프트 수정                 -> backend/app/prompts/*.md
환경변수/API Key 수정         -> .env
Admin 사용자 관리             -> data/admin_users.json
Admin 설정 저장 방식 수정     -> backend/app/repositories/admin_repository.py
Worker 처리 방식 수정         -> worker/evaluation_worker.py
```

## 실행 방법

1. `.env.example`을 복사해서 `.env`를 만듭니다.
2. 실제 실행 전에 테스트를 먼저 실행합니다.

```powershell
python -m pytest tests
```

3. 아래 명령으로 서버를 실행합니다.

```powershell
python backend/app/main.py
```

4. 브라우저에서 접속합니다.

```text
http://localhost:8000
```

## 테스트는 언제 실행하나요?

아래 상황에서는 먼저 테스트를 실행하는 것을 권장합니다.

```text
서버를 실행하기 전
코드를 수정한 직후
다른 사람이 수정한 코드를 받은 직후
Confluence URL 변환, Chunk 분할, LLM 평가 흐름을 수정한 직후
```

테스트 명령어:

```powershell
python -m pytest tests
```

테스트가 실패하면 서버를 실행하기 전에 실패 메시지를 먼저 확인하세요.

## 로그 저장 위치

서버와 Worker 로그는 콘솔에 출력되고, 동시에 일자별 파일에도 저장됩니다.

```text
logs/app_YYMMDD.log
```

예시:

```text
logs/app_260601.log
```

## Admin 기능

Admin 화면은 목업 기준으로 아래 기능을 제공합니다.

```text
Dashboard 지표 조회
최근 평가 이력 조회
평가 기준 목록 조회/수정
프롬프트 목록 조회/수정
시스템 설정 조회/수정
모델 목록 조회/수정
전체 평가 이력 조회
Admin 권한 체크
```

Admin API:

```text
GET  /api/admin/dashboard
GET  /api/admin/settings
POST /api/admin/settings
GET  /api/admin/criteria
POST /api/admin/criteria
GET  /api/admin/prompts
POST /api/admin/prompts
GET  /api/admin/models
POST /api/admin/models
GET  /api/admin/history
```

## Admin 권한 관리

Admin 권한은 AD에서 role을 받아 판단하지 않습니다. 현재 MVP에서는 `data/admin_users.json` 파일을 DB처럼 사용해서 직접 관리합니다.

현재 등록된 Admin:

```text
hyojina.kim
```

예시:

```json
{
  "admins": [
    {
      "user_id": "hyojina.kim",
      "name": "hyojina.kim",
      "active": true
    }
  ]
}
```

Admin 사용자를 추가하거나 비활성화하려면 `data/admin_users.json`만 수정하세요. 운영 DB로 바꿀 때는 `backend/app/repositories/admin_user_repository.py`를 먼저 수정하면 됩니다.

일반 사용자는 화면 상단의 Admin 메뉴가 보이지 않습니다. 화면 노출 여부는 `/api/me`의 `is_admin` 값으로 판단하고, 실제 Admin API 접근은 backend에서 다시 한 번 `data/admin_users.json` 기준으로 차단합니다.

일반 사용자에게는 상단 화면 흐름 메뉴를 보여주지 않습니다. 사용자는 Main 화면에서 `평가 시작`을 누르면 자동으로 평가중 화면으로 이동하고, 평가가 끝나면 최종결과 화면으로 이동합니다. 최종결과 화면에서 `새로 평가하기`를 누르면 다시 Main 화면으로 돌아갑니다.

## 현재 구현 상태

- 목업 기반 정적 화면 제공
- 평가 Job 생성 API 제공
- Confluence URL을 내부 mirror URL로 변환
- 프롬프트 파일 로딩
- LLM 호출 모듈 분리
- LLM API 키가 없을 때도 동작하는 Mock 평가
- Worker에서 pending Job 처리 가능
- JSON 파일 기반 간이 저장소 제공
- Admin Dashboard, 평가 기준 관리, 프롬프트 관리, 시스템 설정, 모델 설정, 전체 평가 이력 API 제공
- Admin 사용자 직접 관리용 `data/admin_users.json` 제공

## 협업 안전 규칙

- 요청받지 않은 폴더는 수정하지 않습니다.
- 프롬프트는 코드에 직접 쓰지 않고 `backend/app/prompts/`만 수정합니다.
- API 키, 사내 URL, 비밀번호는 코드에 직접 쓰지 않고 `.env`만 수정합니다.
- Admin 사용자는 `data/admin_users.json`에서만 관리합니다.
- 기능을 바꾸면 `tests/`에 있는 테스트를 실행합니다.
