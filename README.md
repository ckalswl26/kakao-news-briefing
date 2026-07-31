# 카카오 뉴스 브리핑 — 무료 개인용 MVP

RSS 뉴스에서 관심 키워드 기사를 모아 중복을 제거하고, 외부 유료 AI 없이 간단히 요약해 카카오톡 **나와의 채팅**으로 보냅니다.

## 동작 구조

1. Django 관리자 계정으로 웹 대시보드 로그인
2. 카카오 OAuth 연결 (`talk_message` 동의)
3. RSS + 키워드 설정
4. 헤더 1건과 기사별 메시지를 나와의 채팅으로 발송
5. 별도 `run_scheduler` 프로세스가 매일 설정 시각 이후 미발송 건을 실행

카카오 기본 텍스트 템플릿은 메시지당 최대 200자이므로 기사마다 한 메시지로 보냅니다. 기본 5개 기사라면 하루 6건입니다.

## 1. 카카오 개발자 설정

카카오디벨로퍼스에서 애플리케이션을 만들고 아래 항목을 설정합니다.

- **카카오 로그인 활성화**
- **동의항목**: `카카오톡 메시지 전송(talk_message)`
- **Redirect URI**: `http://127.0.0.1:8000/kakao/callback/`
- **제품 링크 관리 > 웹 도메인**: `http://127.0.0.1:8000`

기사 원문 버튼은 등록된 `PUBLIC_BASE_URL/out/`을 거쳐 이동합니다. 카카오 메시지 링크는 등록된 도메인만 허용되기 때문입니다.
- **REST API 키**, **클라이언트 시크릿** 확인

신규 REST API 키는 클라이언트 시크릿이 활성화된 경우가 있으므로 `.env`에 함께 넣는 편이 안전합니다.

## 2. 로컬 실행

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Windows PowerShell: Copy-Item .env.example .env
```

`.env`에 카카오 키를 입력한 뒤:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

브라우저에서 `http://127.0.0.1:8000`을 열고 관리자 계정으로 로그인합니다. 휴대전화에서 원문 버튼까지 사용하려면 `PUBLIC_BASE_URL`을 휴대전화가 접근 가능한 배포 주소로 바꾸고 카카오 제품 링크 관리에도 같은 도메인을 등록해야 합니다.

## 3. 자동 발송 스케줄러

웹 서버와 별도 터미널에서 실행합니다.

```bash
python manage.py run_scheduler
```

한 번만 즉시 확인:

```bash
python manage.py run_scheduler --once
```

강제 발송 테스트:

```bash
python manage.py send_daily_briefing --username YOUR_USERNAME --force
```

## 4. Docker Compose

```bash
cp .env.example .env
# .env 편집

docker compose run --rm web python manage.py createsuperuser
docker compose up --build
```

`web`과 `scheduler`가 함께 실행됩니다.

## 5. Vercel 배포 (PC를 꺼도 매일 자동 발송)

PC나 별도 서버 없이, Vercel의 무료 Cron으로 매일 정해진 시각에 `/api/cron/daily/`를 호출해 발송합니다.
Vercel이 `manage.py`와 `WSGI_APPLICATION`을 자동으로 인식해 Django를 서버리스 함수로 배포하므로 `vercel.json`에는 `crons` 설정만 있으면 됩니다 (별도 진입점 파일이나 rewrites 불필요).

1. **무료 Postgres 준비** — Vercel 서버리스는 파일시스템이 요청마다 초기화되어 SQLite를 쓸 수 없습니다. [Neon](https://neon.tech) 또는 Supabase에서 무료 Postgres 프로젝트를 만들고 connection string을 받아둡니다 (`DATABASE_URL`).
2. **GitHub에 push** — Vercel은 Git 연동 배포가 기본입니다. 이 저장소를 GitHub에 올립니다.
3. **Vercel에서 New Project** — 해당 저장소를 선택하고 Framework Preset은 `Other`로 둡니다.
4. **환경변수 등록** (Vercel 프로젝트 Settings > Environment Variables):
   - `.env`에 있던 항목 전부 (`DJANGO_SECRET_KEY`, `KAKAO_REST_API_KEY`, `KAKAO_CLIENT_SECRET`)
   - `DJANGO_DEBUG=false`
   - `DJANGO_ALLOWED_HOSTS=<프로젝트>.vercel.app`
   - `PUBLIC_BASE_URL=https://<프로젝트>.vercel.app`
   - `KAKAO_REDIRECT_URI=https://<프로젝트>.vercel.app/kakao/callback/`
   - `DATABASE_URL` — 1번에서 받은 Postgres connection string
   - `CRON_SECRET` — 직접 생성한 임의의 긴 문자열 (Vercel이 자체 cron 요청에 `Authorization: Bearer <CRON_SECRET>` 헤더를 자동으로 붙여줍니다)
5. **Deploy** 클릭.
6. **카카오 디벨로퍼스 재등록** — Redirect URI와 웹 도메인을 `https://<프로젝트>.vercel.app` 기준으로 4번의 값과 동일하게 다시 등록합니다.
7. **원격 DB 마이그레이션** — 로컬에서 `DATABASE_URL`을 배포용 Postgres로 잠깐 설정한 뒤 한 번만 실행합니다.
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```
8. 배포된 도메인에 관리자 계정으로 로그인 → 카카오 연결 → 브리핑 설정 저장.
9. 이후 Vercel Cron이 매일 01:45 UTC(한국시간 10:45)에 자동으로 발송합니다. 시각을 바꾸려면 `vercel.json`의 `crons[0].schedule`을 수정하고 다시 배포합니다.

> Vercel Python 런타임이 지원하는 버전이 아닐 경우 빌드가 실패할 수 있습니다. 실패하면 `.python-version`을 `3.12`로 낮추고 재배포하세요.

## 무료 범위와 주의사항

- 카카오톡 메시지 전송 무료 일간 쿼터 내에서 동작합니다.
- 동일 발신자/수신자 조합은 일 20건 제한이 있으므로 기사 수를 10개 이하로 제한했습니다.
- 이 프로젝트는 기사 전문을 저장하거나 재배포하지 않고 RSS 제목·설명·원문 링크만 사용합니다.
- ‘나에게 보내기’는 나와의 채팅에 메시지를 남기지만 일반 메시지처럼 푸시 알림이 울리지 않을 수 있습니다.
- Vercel(Hobby)+Neon/Supabase 무료 티어 조합이면 이 프로젝트 트래픽 기준으로 서버 비용 0원입니다. PC를 꺼두거나 스케줄러를 계속 켜둘 필요가 없습니다.
- 배포 없이 0원을 유지하고 싶다면 개인 PC/라즈베리파이/NAS에서 `run_scheduler`를 켜두는 3번 방식을 대신 사용하세요.

## 이후 확장

- Ollama 로컬 LLM 요약
- 언론사별 RSS 추가
- 같은 사건 기사 군집화 고도화
- 중요도 점수와 관점 비교
- 이메일·웹 푸시 동시 발송
