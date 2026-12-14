import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORM_SRC = ROOT / "frontend" / "src" / "pages" / "ReservationFormPage.jsx"
STATUS_SRC = ROOT / "frontend" / "src" / "pages" / "ReservationStatusPage.jsx"
APP_SRC = ROOT / "frontend" / "src" / "App.jsx"
API_SRC = ROOT / "frontend" / "src" / "api.js"


def test_AC_002_01_form_page_submits_and_navigates_to_status():
    form_text = FORM_SRC.read_text(encoding="utf-8")
    status_text = STATUS_SRC.read_text(encoding="utf-8")
    app_text = APP_SRC.read_text(encoding="utf-8")
    api_text = API_SRC.read_text(encoding="utf-8")

    assert "onSubmit={handleSubmit}" in form_text
    for field_id in (
        'id="room"',
        'id="date"',
        'id="start-time"',
        'id="end-time"',
        'id="reserver-name"',
        'id="cancel-password"',
        'id="purpose"',
    ):
        assert field_id in form_text
    assert 'type="submit"' in form_text

    create_match = re.search(
        r"await\s+api\.createReservation\(\s*\{(.*?)\}\s*\);",
        form_text,
        re.DOTALL,
    )
    assert create_match is not None
    payload_block = create_match.group(1)
    for key in (
        "room",
        "date",
        "start_time",
        "end_time",
        "reserver_name",
        "cancel_password",
        "purpose",
    ):
        assert key in payload_block

    assert form_text.index("await api.createReservation") < form_text.index("onDone(date)")

    assert "useState('status')" in app_text
    assert "onReserve={() => setPage('form')}" in app_text
    on_done_match = re.search(
        r"onDone=\{\(savedDate\)\s*=>\s*\{(.*?)\}\}",
        app_text,
        re.DOTALL,
    )
    assert on_done_match is not None
    on_done_body = on_done_match.group(1)
    assert "setDate(savedDate)" in on_done_body
    assert "setPage('status')" in on_done_body

    assert "api.fetchReservations(date)" in status_text
    assert "item.start_time" in status_text
    assert "item.end_time" in status_text
    assert "item.reserver_name" in status_text
    assert "room.count" in status_text

    assert "export function createReservation" in api_text
    assert "jsonPost('/api/reservations', payload)" in api_text
    assert "export function fetchReservations" in api_text
    assert "/api/reservations?date=" in api_text
