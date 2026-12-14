from pathlib import Path

FRONTEND_SRC = Path(__file__).resolve().parent.parent / "frontend" / "src"


def test_AC_002_01_form_submits_reservation_and_navigates():
    app_src = (FRONTEND_SRC / "App.jsx").read_text(encoding="utf-8")
    form_src = (FRONTEND_SRC / "pages" / "ReservationFormPage.jsx").read_text(encoding="utf-8")
    status_src = (FRONTEND_SRC / "pages" / "ReservationStatusPage.jsx").read_text(encoding="utf-8")
    api_src = (FRONTEND_SRC / "api.js").read_text(encoding="utf-8")

    # 예약 입력 화면(SCR-002)에 필요한 입력 항목과 제출 폼이 존재한다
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

    # 제출 시 api.createReservation 호출 후 성공하면 onDone(date)로 완료를 알린다
    submit_pos = form_src.index("async function handleSubmit")
    create_pos = form_src.index("await api.createReservation(", submit_pos)
    done_pos = form_src.index("onDone(date);", create_pos)
    assert submit_pos < create_pos < done_pos
    for key in ("room", "date", "start_time", "end_time", "reserver_name", "cancel_password", "purpose"):
        assert key in form_src[create_pos:done_pos]

    # API 클라이언트는 POST /api/reservations 로 저장하고 GET /api/reservations 로 조회한다
    assert "jsonPost('/api/reservations', payload)" in api_src
    assert "`/api/reservations?date=${encodeURIComponent(date)}`" in api_src

    # App은 예약 완료 시 저장한 날짜로 상태를 갱신하고 예약 현황 화면('status')으로 이동한다
    assert "useState('status')" in app_src
    assert "onReserve={() => setPage('form')}" in app_src
    assert "setDate(savedDate);" in app_src
    assert "setPage('status');" in app_src

    # 예약 현황 화면(SCR-001)은 날짜 변경/이동 시 목록을 조회해 예약 시간·예약자·목적을 표시한다
    assert "api.fetchReservations(date)" in status_src
    assert "setData(result);" in status_src
    assert "[date, reloadKey]" in status_src
    assert "{item.start_time}" in status_src
    assert "{item.end_time}" in status_src
    assert "{item.reserver_name}" in status_src
    assert "{item.purpose}" in status_src
