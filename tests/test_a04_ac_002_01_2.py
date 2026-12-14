from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "frontend" / "src"


def _read(rel_path: str) -> str:
    return (SRC_DIR / rel_path).read_text(encoding="utf-8")


def test_AC_002_01_form_submits_and_returns_to_status():
    app_src = _read("App.jsx")
    form_src = _read("pages/ReservationFormPage.jsx")
    status_src = _read("pages/ReservationStatusPage.jsx")
    api_src = _read("api.js")

    # SCR-002 예약 입력 화면에 필수 입력 항목(회의실, 날짜, 시작/끝 시간, 예약자 이름, 취소 비밀번호, 선택 회의 목적)과 제출 버튼이 있다.
    for field_id in (
        'id="room"',
        'id="date"',
        'id="start-time"',
        'id="end-time"',
        'id="reserver-name"',
        'id="cancel-password"',
        'id="purpose"',
    ):
        assert field_id in form_src
    assert 'onSubmit={handleSubmit}' in form_src
    assert 'type="submit"' in form_src
    assert "예약" in form_src

    # 폼 제출 시 POST /api/reservations API를 호출하고 성공 직후 onDone(date)으로 복귀한다.
    assert "export function createReservation(payload)" in api_src
    assert "jsonPost('/api/reservations', payload)" in api_src

    try_block = form_src[form_src.index("try {"):form_src.index("} catch (err)")]
    create_pos = try_block.index("await api.createReservation({")
    done_pos = try_block.index("onDone(date);")
    assert create_pos < done_pos
    for key in (
        "room,",
        "date,",
        "start_time: startTime,",
        "end_time: endTime,",
        "reserver_name: name.trim(),",
        "cancel_password: password,",
        "purpose:",
    ):
        assert key in try_block

    # App에서 예약 성공 콜백(onDone)으로 날짜를 갱신하고 예약 현황 화면('status')으로 전환한다.
    assert "useState('status')" in app_src
    assert "onReserve={() => setPage('form')}" in app_src
    on_done_block = app_src[app_src.index("onDone={(savedDate) => {"):]
    assert "setDate(savedDate);" in on_done_block
    assert "setPage('status');" in on_done_block

    # SCR-001 예약 현황 화면으로 돌아오면 GET /api/reservations를 호출해 저장된 예약을 화면에 표시한다.
    assert "export function fetchReservations(date)" in api_src
    assert "/api/reservations?date=" in api_src
    assert ".fetchReservations(date)" in status_src
    assert "setData(result);" in status_src
    assert "room.reservations.map((item)" in status_src
    assert "{item.start_time} – {item.end_time}" in status_src
    assert "{item.reserver_name}" in status_src
    assert "{item.purpose && (" in status_src
