import sqlite3

import pytest

DATE = "2026-12-14"


def payload(**over):
    body = {
        "room": "A회의실", "date": DATE, "start_time": "10:00", "end_time": "11:00",
        "reserver_name": "홍길동", "cancel_password": "1234",
    }
    body.update(over)
    return body


def post(client, **over):
    return client.post("/api/reservations", json=payload(**over))


def room(client, date, name):
    data = client.get("/api/reservations", params={"date": date}).json()
    return next(r for r in data["rooms"] if r["room"] == name)


# ---- FEAT-001 ----

def test_AC_001_01_only_selected_date_is_listed(client):
    post(client, date="2026-12-14", reserver_name="김민지")
    post(client, date="2026-12-15", reserver_name="박준호")
    res = client.get("/api/reservations", params={"date": "2026-12-14"})
    assert res.status_code == 200
    body = res.json()
    assert body["date"] == "2026-12-14"
    assert [r["room"] for r in body["rooms"]] == ["A회의실", "B회의실", "C회의실"]
    a = body["rooms"][0]
    assert a["count"] == 1
    assert a["reservations"][0]["reserver_name"] == "김민지"
    assert set(a["reservations"][0]) == {"id", "start_time", "end_time", "reserver_name"}
    assert "박준호" not in res.text


def test_AC_001_02_date_without_reservations_is_empty(client):
    body = client.get("/api/reservations", params={"date": "2030-01-01"}).json()
    assert len(body["rooms"]) == 3
    assert all(r["count"] == 0 and r["reservations"] == [] for r in body["rooms"])


@pytest.mark.parametrize("params", [{}, {"date": "2026-13-40"}, {"date": "abc"}, {"date": "20261214"}])
def test_list_with_bad_date_is_422(client, params):
    res = client.get("/api/reservations", params=params)
    assert res.status_code == 422
    assert res.json()["message"] == "날짜 형식이 올바르지 않습니다"


# ---- FEAT-002 ----

def test_AC_002_01_booking_free_slot_returns_201_and_appears(client):
    res = post(client)
    assert res.status_code == 201
    body = res.json()
    assert body == {"id": body["id"], "room": "A회의실", "date": DATE,
                    "start_time": "10:00", "end_time": "11:00",
                    "reserver_name": "홍길동", "status": "예약됨"}
    assert "1234" not in res.text and "password" not in res.text
    items = room(client, DATE, "A회의실")["reservations"]
    assert [i["id"] for i in items] == [body["id"]]


@pytest.mark.parametrize("start,end", [
    ("10:00", "11:00"), ("10:30", "11:30"), ("09:30", "10:30"),
    ("10:30", "11:00"), ("09:00", "12:00"),
])
def test_AC_002_02_overlap_is_409_and_not_saved(client, start, end):
    assert post(client).status_code == 201
    res = post(client, start_time=start, end_time=end, reserver_name="다른사람")
    assert res.status_code == 409
    assert res.json()["message"] == "이미 예약된 시간입니다"
    items = room(client, DATE, "A회의실")["reservations"]
    assert len(items) == 1 and items[0]["reserver_name"] == "홍길동"


def test_AC_002_02_double_submit_creates_only_one(client):
    assert post(client).status_code == 201
    assert post(client).status_code == 409
    assert room(client, DATE, "A회의실")["count"] == 1


def test_AC_002_02_other_room_same_time_is_allowed(client):
    assert post(client).status_code == 201
    assert post(client, room="B회의실").status_code == 201


def test_AC_002_03_touching_reservations_are_201(client):
    assert post(client, start_time="10:00", end_time="11:00").status_code == 201
    assert post(client, start_time="11:00", end_time="12:00").status_code == 201
    assert post(client, start_time="09:00", end_time="10:00").status_code == 201
    items = room(client, DATE, "A회의실")["reservations"]
    assert [i["start_time"] for i in items] == ["09:00", "10:00", "11:00"]


def test_end_not_after_start_is_422_with_message(client):
    for start, end in [("11:00", "10:00"), ("10:00", "10:00")]:
        res = post(client, start_time=start, end_time=end)
        assert res.status_code == 422
        assert res.json()["message"] == "끝 시간은 시작 시간보다 늦어야 합니다"
    assert room(client, DATE, "A회의실")["count"] == 0


@pytest.mark.parametrize("over", [
    {"start_time": "08:30"}, {"end_time": "18:30"}, {"start_time": "10:15"},
    {"start_time": "9:00"}, {"room": "D회의실"}, {"reserver_name": ""},
    {"reserver_name": "   "}, {"reserver_name": "가" * 21},
    {"cancel_password": "123"}, {"cancel_password": "12345"},
    {"cancel_password": "12a4"}, {"date": "2026-02-30"},
])
def test_invalid_input_is_422(client, over):
    res = post(client, **over)
    assert res.status_code == 422
    body = res.json()
    assert body["message"] == "입력 내용을 확인해 주세요"
    assert body["errors"]
    assert room(client, DATE, "A회의실")["count"] == 0


def test_missing_field_is_422(client):
    body = payload()
    del body["reserver_name"]
    res = client.post("/api/reservations", json=body)
    assert res.status_code == 422


def test_name_of_20_chars_is_accepted(client):
    assert post(client, reserver_name="가" * 20).status_code == 201


def test_storage_failure_is_500_and_nothing_saved(client, monkeypatch):
    import app.repository as repository

    def boom(*args, **kwargs):
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(repository, "insert", boom)
    res = post(client)
    assert res.status_code == 500
    assert res.json()["message"] == "저장하지 못했습니다. 다시 시도해 주세요"
    monkeypatch.undo()
    assert room(client, DATE, "A회의실")["count"] == 0


# ---- FEAT-003 ----

def cancel(client, rid, pw="1234"):
    return client.post(f"/api/reservations/{rid}/cancel", json={"cancel_password": pw})


def test_AC_003_01_correct_password_removes_reservation(client, db_path):
    rid = post(client).json()["id"]
    res = cancel(client, rid)
    assert res.status_code == 200
    assert res.json() == {"id": rid, "status": "취소됨"}
    assert room(client, DATE, "A회의실")["reservations"] == []
    conn = sqlite3.connect(db_path)
    row = conn.execute("SELECT status, cancelled_at, password_hash FROM reservations WHERE id=?",
                       (rid,)).fetchone()
    conn.close()
    assert row[0] == "취소됨" and row[1] is not None and row[2] != "1234"
    # 취소된 시간은 다시 예약할 수 있다
    assert post(client, reserver_name="새예약").status_code == 201


def test_AC_003_02_wrong_password_is_403_and_reservation_stays(client):
    rid = post(client).json()["id"]
    res = cancel(client, rid, "0000")
    assert res.status_code == 403
    assert res.json()["message"] == "비밀번호가 맞지 않습니다"
    items = room(client, DATE, "A회의실")["reservations"]
    assert [i["id"] for i in items] == [rid]
    assert cancel(client, rid, "1234").status_code == 200  # 다시 입력하면 취소됨


def test_cancel_errors(client):
    assert cancel(client, 999).status_code == 404
    rid = post(client).json()["id"]
    for bad in ["12", "abcd", "12345"]:
        res = cancel(client, rid, bad)
        assert res.status_code == 422
        assert res.json()["message"] == "취소 비밀번호는 숫자 4자리입니다"
    res = client.post(f"/api/reservations/{rid}/cancel", json={})
    assert res.status_code == 422
    assert cancel(client, rid).status_code == 200
    again = cancel(client, rid)
    assert again.status_code == 409
    assert again.json()["message"] == "이미 취소된 예약입니다"


def test_cancel_storage_failure_keeps_state(client, monkeypatch):
    import app.repository as repository

    rid = post(client).json()["id"]

    def boom(*args, **kwargs):
        raise sqlite3.OperationalError("locked")

    monkeypatch.setattr(repository, "mark_cancelled", boom)
    res = cancel(client, rid)
    assert res.status_code == 500
    assert res.json()["message"] == "취소하지 못했습니다. 다시 시도해 주세요"
    monkeypatch.undo()
    assert room(client, DATE, "A회의실")["count"] == 1
