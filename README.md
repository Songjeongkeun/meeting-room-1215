# 회의실 예약 서비스

오르빗팀(김하나, 이두리)의 사내 회의실 예약 웹 서비스입니다. 직원이 빈 회의실을 바로 찾아 예약하게 해서, 공유 엑셀에서 생기던 중복 예약(지난달 12건)을 없애는 것이 목표입니다. 로그인, 반복 예약, 외부 손님 예약은 범위 밖입니다.

## 구현한 기능

| ID | 이름 | 설명 |
| --- | --- | --- |
| FEAT-001 | 예약 현황 보기 | 날짜를 고르면 그날의 A/B/C 회의실별 예약 시간·예약자 이름·건수를 보여 주고, 예약자 이름 아래에 회의 목적(입력한 경우만)을 보여 줍니다. 예약이 없으면 "예약이 없습니다"를 보여 줍니다. |
| FEAT-002 | 회의실 예약 | 09:00~18:00, 30분 단위로 예약합니다. 회의 목적은 선택 입력(30자 이하)입니다. 같은 회의실에서 시간이 겹치면 저장하지 않으며(끝 시간과 시작 시간이 같으면 허용), 겹침 확인과 저장은 하나의 SQLite 쓰기 트랜잭션입니다. |
| FEAT-003 | 예약 취소 | 예약할 때 정한 숫자 4자리 비밀번호(해시로 저장)가 맞으면 '취소됨'으로 바꿉니다. 기록은 남고 그 시간은 다시 예약할 수 있습니다. |

## 기술 스택

- 백엔드: Python, FastAPI
- 화면: React (Vite)
- 데이터베이스: SQLite

## 폴더 구조

```
.
├── Dockerfile                  # React 빌드 + FastAPI 서버 (다단계)
├── requirements.txt
├── pytest.ini
├── app/                        # FastAPI 서버
│   ├── main.py                 # 앱 생성, /health, /version, 정적 파일
│   ├── routers/reservations.py # 예약 조회·생성·취소 API
│   ├── schemas.py              # 요청 검증, 응답 모델
│   ├── service.py              # 겹침 판정·저장·취소
│   ├── repository.py           # SQLite 접근
│   ├── password_hasher.py      # 비밀번호 해시
│   └── db.py
├── tests/                      # 백엔드 테스트 (pytest)
└── frontend/                   # React 화면
    └── src/
        ├── App.jsx
        ├── api.js
        ├── styles.css
        └── pages/              # ReservationStatusPage(SCR-001), ReservationFormPage(SCR-002)
```

## 설치·실행

Docker로 실행(권장):

```bash
docker build -t meeting-room .
docker run --rm -p 8000:8000 -e GIT_SHA=local meeting-room
```

Docker 없이 실행:

```bash
cd frontend
npm install
npm run build
cd ..
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

접속 주소: http://localhost:8000 (서버 시작 시 같은 주소를 출력합니다.)
상태 확인: http://localhost:8000/health

## 테스트 실행

```bash
# 백엔드 (저장소 최상위, 네트워크 불필요)
python -m pytest
```

테스트 이름에 완료 조건 ID(AC-001-01 등)가 들어 있습니다.

## 환경변수

| 이름 | 설명 |
| --- | --- |
| DB_PATH | SQLite 파일 경로 (없으면 기본값 사용) |
| STATIC_DIR | 빌드된 화면 폴더 경로 (없으면 frontend/dist) |
| GIT_SHA | /version이 돌려주는 빌드 식별값 |
| PORT | 시작 시 출력하는 접속 주소의 포트 (기본 8000) |

## 아직 정해지지 않은 사항 (코드에 TODO(결정 필요)로 표시)

- 지난 날짜·시간 예약 허용 여부 (현재 제한 없음)
- 취소 비밀번호 연속 오류 시 시도 제한 (현재 없음)
- 이미 지난 예약의 취소 허용 여부 (현재 제한 없음)
