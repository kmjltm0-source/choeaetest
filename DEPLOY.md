# 최애테스트 — 배포 절차서 (choeaetest.cv)

작성: 2026-12-10. 상태: 배포 준비 완료, GitHub 업로드·호스팅 가입 전 (사용자 승인 대기).
앱: Python 3.12 + Flask 3.1 + SQLite. 도메인: choeaetest.cv (ola.cv 등록 완료, 첫 해 $0.00).

## 비용 정리

| 항목 | 비용 |
|---|---|
| GitHub 저장소 (공개) | $0 |
| Render 웹 서비스 (무료 플랜) | $0 |
| 도메인 choeaetest.cv (1년) | 첫 해 $0.00 (HAXIN26 적용), 갱신 $10/년 |
| AdSense 신청·사용 | $0 (수익 발생 시 $100부터 지급) |

## 0. 배포 전 확인된 사항 (2026-12-10 실측)

- gunicorn 23.0.0으로 로컬 기동 테스트 통과: 홈 200, 테스트 상세 200, 개인정보처리방침 200.
- 빈 DB 기동 시 시드 테스트 10개·결과 220개 자동 입력 확인 (무료 티어 임시 디스크 대응).
- 관리자 로그인: 환경변수 `ADMIN_PASSWORD`로만 로그인됨. 미설정 시 로그인 불가(안전하게 실패).
- 코드·문서 전수 스캔 완료: 비밀값·개인정보 없음 (업로드 대상 기준).
- 도메인 DNS는 이미 해석됨 (placeholder IP 응답). 활성화 완료(~05:57 KST) 후 DNS 변경.

## 1. GitHub 업로드 (사용자가 파일 목록 승인 후)

저장소: 새로 만들기 (이름 제안: `choeaetest`, 공개). GitHub 계정은 기존 `kmjltm0-source` 사용.

```bash
cd ~/workspace/gaeyou-test
git init
git add -A
git commit -m "최애테스트 v1: Flask 테스트 플랫폼 (choeaetest.cv 배포용)"
git branch -M main
git remote add origin https://github.com/kmjltm0-source/choeaetest.git
git push -u origin main
```

업로드 파일 목록 (총 23개, 약 59KB) — 아래 2절 참조. 업로드 제외: `.venv/`(22MB),
`__pycache__/`·`*.pyc`, `data/app.db`(운영 DB는 배포 후 자동 생성·시드),
`PLAN-AND-BUILD.md`(내부 보고서, 로컬 전용).

## 2. GitHub 업로드용 파일 목록 (승인용)

| 파일 | 용량 | 내용 |
|---|---|---|
| `.gitignore` | 47 B | .venv·DB·캐시 제외 |
| `Procfile` | 68 B | gunicorn 실행 명령 |
| `README.md` | 1,334 B | 실행·기능 설명 |
| `app/__init__.py` | 1,013 B | 앱 팩토리 + 빈 DB 자동 시드 |
| `app/admin.py` | 2,724 B | 관리자 (비밀번호 로그인) |
| `app/db.py` | 1,867 B | SQLite 스키마 |
| `app/filters.py` | 466 B | 금지어 필터, 동물 프로필 12종 |
| `app/routes.py` | 9,301 B | 홈·상세·플레이·댓글·만들기·검색 |
| `app/seed.py` | 23,826 B | 시드 테스트 10개 × 결과 220개 (오리지널 문구) |
| `config.py` | 1,108 B | 환경변수 설정 (비밀값 하드코딩 없음) |
| `render.yaml` | 813 B | Render Blueprint 선언 |
| `requirements.txt` | 30 B | Flask 3.1.3, gunicorn 23.0.0 |
| `run.py` | 441 B | 로컬 실행 진입점 |
| `runtime.txt` | 14 B | python-3.12.3 |
| `static/style.css` | 3,239 B | 모바일 우선 스타일 |
| `templates/admin.html` | 2,124 B | 관리자 화면 |
| `templates/base.html` | 1,005 B | 기본 레이아웃 |
| `templates/create.html` | 1,446 B | 테스트 만들기 폼 |
| `templates/home.html` | 2,290 B | 홈 (무작위·인기·신규) |
| `templates/list.html` | 824 B | 목록/검색 결과 |
| `templates/privacy.html` | 1,520 B | 개인정보처리방침 |
| `templates/test.html` | 3,668 B | 테스트 상세·결과·댓글 |

## 3. Render 가입 (사용자 직접 — 구글 로그인·폰 승인 필요)

1. https://render.com 접속 → "Get Started" → **Google로 계속하기** → 사용자 구글 계정 선택.
2. 폰에 뜨는 Google 로그인 확인에서 "예" 탭 (필요 시).
3. 무료 플랜은 카드 등록이 필요 없다. 결제 정보를 묻는 화면이 나오면 중단하고 보고할 것.

## 4. 웹 서비스 생성 (두 가지 방법 중 하나)

### 방법 A. Blueprint (권장 — render.yaml 그대로 사용)

1. Render 대시보드 → "New +" → "Blueprint" → GitHub 계정 연결 → 저장소 `choeaetest` 선택.
2. `render.yaml`이 감지되면 서비스명 `choeaetest`, 플랜 Free 확인 후 "Apply".
3. 환경변수 입력 화면에서 아래 5절 값을 입력한다.

### 방법 B. 수동 생성

1. "New +" → "Web Service" → 저장소 `choeaetest` 선택.
2. 설정값:
   - Name: `choeaetest`
   - Region: Singapore (한국에서 가장 가까움)
   - Branch: `main`
   - Runtime: `Python 3`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn run:app --bind 0.0.0.0:$PORT --workers 1 --timeout 60`
   - Plan: **Free**
3. "Create Web Service" → 첫 배포 시작 (2~3분 소요).

## 5. 환경변수 설정 (Render 대시보드 → 서비스 → Environment)

| 변수 | 값 | 비고 |
|---|---|---|
| `SECRET_KEY` | 자동 생성 (Blueprint `generateValue`) 또는 직접 입력한 긴 무작위 문자열 | 세션 서명용. 수동 생성 시 "Generate" 버튼 사용 |
| `ADMIN_PASSWORD` | **사용자가 직접 정해서 입력** | 관리자(`/admin`) 로그인 비밀번호. 채팅·코드에 적지 말 것 |
| `CONTACT_EMAIL` | 제안값: 사용자 이메일 (사용자 확정 후 입력) | 푸터·개인정보처리방침에 표시됨 |
| `ADSENSE_CLIENT_ID` | 비워둠 | AdSense 승인 후 `ca-pub-...` 입력 |
| `ADSENSE_SLOT_RESULT` | 비워둠 | 승인 후 슬롯 ID 입력 |
| `ADSENSE_SLOT_LIST` | 비워둠 | 승인 후 슬롯 ID 입력 |

환경변수를 바꾼 뒤에는 "Manual Deploy" → "Deploy latest commit"으로 재배포한다.

## 6. 배포 확인 (체크리스트)

1. Render가 준 임시 주소(`https://choeaetest.onrender.com`) 접속 — 홈 200 확인.
2. 홈에 "오늘의 무작위 테스트" 표시 + 인기/신규 목록 확인.
3. 테스트 1개 열어 이름 입력 → 결과 표시 확인.
4. `/create`에서 테스트 1개 만들어보기 (결과 10개 이상) — 만들기는 로그인 없이 됨.
5. `/admin` 접속 → 5절에서 정한 비밀번호로 로그인 → 대시보드 표시 확인.
6. `/privacy.html` 접속 → 연락처 표시 확인.

## 7. 커스텀 도메인 연결 (도메인 활성화 후)

전제: choeaetest.cv 활성화 완료(~05:57 KST) 및 DNS 전파 확인 후 진행.

1. Render 서비스 → Settings → Custom Domains → "Add Custom Domain" → `choeaetest.cv` 입력.
2. Render가 보여주는 CNAME 대상(예: `choeaetest.onrender.com`)을 복사한다.
3. ola.cv 대시보드 → 도메인 관리 → DNS 설정:
   - `CNAME @ → <Render CNAME 대상>` 추가 (기존 placeholder 레코드 교체).
   - ola.cv 최상위(@)에 CNAME을 못 넣으면 `www` 호스트로 연결하거나 ola.cv 안내를 확인할 것.
4. DNS 전파 대기 (최대 6~24시간, 보통 수십 분).
5. https://choeaetest.cv 접속 확인. Render가 자동으로 HTTPS 인증서를 발급한다.

## 8. AdSense 신청 (배포 후, 사용자 직접)

1. https://www.google.com/adsense/ 접속 → 사용자 구글 계정으로 가입.
2. 사이트 `https://choeaetest.cv` 등록 → 소유권 확인 코드 안내대로 진행.
3. 심사 (수일~2주) → 승인되면 AdSense 대시보드에서 클라이언트 ID(`ca-pub-...`)와 슬롯 ID 확인.
4. Render 환경변수에 `ADSENSE_CLIENT_ID`·슬롯 ID 입력 → 재배포 → 광고 표시 확인.
5. 수익은 월 잔액 $100부터 다음 달 21~26일경 은행 송금으로 지급.

## 9. 무료 플랜 한계 (알려진 제약 — 미리 확인)

- **슬립**: 15분 무접속 시 서비스가 잠들고, 다음 접속 때 기동까지 30~50초 걸린다 (무료 플랜 정상 동작).
- **임시 디스크**: 무료 플랜은 디스크가 저장되지 않는다. 재배포·재시작 시 SQLite DB가 초기화되고, 기동 시 시드 테스트 10개가 자동 복원된다. **주의: 이용자가 사이트에서 만든 테스트·댓글은 재배포 시 사라진다.** 오래 유지하려면 나중에 Postgres 무료 티어로 교체 (Render Postgres 무료: 90일 후 만료, 이후 유료 — 교체 시점에 다시 검토).
- **월 750시간**: 무료 인스턴스 시간 한도 내 (1개 서비스 상시 기동 기준 충분).
- **빌드 시간**: 월 500분 무료 빌드 시간.

## 10. 이후 할 일 (배포 후)

- 카카오톡 공유: 카카오 개발자 SDK 앱키 발급 후 공유 버튼 연결 (지금은 링크 복사·X·스레드만 있음).
- 시드 테스트 추가: 원하는 주제가 있으면 결과 문구 20개씩 추가.
- 트래픽이 늘면 Postgres 교체 + Render 유료 플랜 검토 (그때 비용 고지 후 결정).
