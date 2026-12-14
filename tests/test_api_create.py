import sqlite3

import pytest

DATE = "2026-12-14"


def payload(**over):
    body = {"room": "A회의실", "date": DATE, "start_time": "10:00", "end_time": "11:00",
            "reserver_name": "홍길동", "cancel_password": "1234"}
    body.update(over)
    return body


def post(client, **over):
    return client.post("/api/reservations", json=payload(**over))


def room_a(client):
    data = client.get("/api/reservations", params={"date": DATE}).json()
    return data["rooms"][0]


def test_AC_002_01_booking_free_slot_appears_in_status(client):
    res = post(client, purpose="주간 업무 회의")
    assert res.status_code == 201
    body = res.json()
    assert body == {"id": body["id"], "room": "A회의실", "date": DATE,
                    "start_time": "10:00", "end_time": "11:00", "reserver_name": "홍길동",
                    "purpose": "주간 업무 회의", "status": "예약됨"}
    assert "1234" not in res.text and "password" not in res.text
    assert [i["id"] for i in room_a(client)["reservations"]] == [body["id"]]


@pytest.mark.parametrize("start,end", [
    ("10:00", "11:00"), ("10:30", "11:30"), ("09:30", "10:30"),
    ("10:30", "11:00"), ("09:00", "12:00"),
])
def test_AC_002_02_overlap_is_409_and_not_saved(client, start, end):
    assert post(client).status_code == 201
    res = post(client, start_time=start, end_time=end, reserver_name="다른사람")
    assert res.status_code == 409
    assert res.json()["message"] == "이미 예약된 시간입니다"
    items = room_a(client)["reservations"]
    assert len(items) == 1 and items[0]["reserver_name"] == "홍길동"


def test_AC_002_02_double_submit_and_other_room(client):
    assert post(client).status_code == 201
    assert post(client).status_code == 409
    assert room_a(client)["count"] == 1
    assert post(client, room="B회의실").status_code == 201


def test_AC_002_03_touching_reservations_are_saved(client):
    assert post(client, start_time="10:00", end_time="11:00").status_code == 201
    assert post(client, start_time="11:00", end_time="12:00").status_code == 201
    assert post(client, start_time="09:00", end_time="10:00").status_code == 201
    assert [i["start_time"] for i in room_a(client)["reservations"]] == ["09:00", "10:00", "11:00"]


def test_AC_002_04_purpose_is_optional(client):
    omitted = post(client)
    assert omitted.status_code == 201 and omitted.json()["purpose"] is None
    for i, value in enumerate([None, "", "   "]):
        res = post(client, start_time=f"{12 + i}:00", end_time=f"{13 + i}:00", purpose=value)
        assert res.status_code == 201
        assert res.json()["purpose"] is None
    assert all(i["purpose"] is None for i in room_a(client)["reservations"])


def test_AC_002_04_purpose_30_chars_saved_31_rejected(client):
    ok = post(client, purpose="가" * 30)
    assert ok.status_code == 201 and ok.json()["purpose"] == "가" * 30
    res = post(client, start_time="12:00", end_time="13:00", purpose="가" * 31)
    assert res.status_code == 422
    assert res.json()["message"] == "회의 목적은 30자 이하로 입력해 주세요"
    assert room_a(client)["count"] == 1


def test_end_not_after_start_is_422(client):
    for start, end in [("11:00", "10:00"), ("10:00", "10:00")]:
        res = post(client, start_time=start, end_time=end)
        assert res.status_code == 422
        assert res.json()["message"] == "끝 시간은 시작 시간보다 늦어야 합니다"
    assert room_a(client)["count"] == 0


@pytest.mark.parametrize("over", [
    {"start_time": "08:30"}, {"end_time": "18:30"}, {"start_time": "10:15"},
    {"room": "D회의실"}, {"reserver_name": ""}, {"reserver_name": "가" * 21},
    {"cancel_password": "123"}, {"cancel_password": "12a4"}, {"date": "2026-02-30"},
])
def test_invalid_input_is_422(client, over):
    res = post(client, **over)
    assert res.status_code == 422
    assert res.json()["message"] == "입력 내용을 확인해 주세요"
    assert res.json()["errors"]
    assert room_a(client)["count"] == 0


def test_storage_failure_is_500_and_rolled_back(client, monkeypatch):
    import app.repository as repository

    def boom(*args, **kwargs):
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(repository, "insert", boom)
    res = post(client, purpose="목적")
    assert res.status_code == 500
    assert res.json()["message"] == "저장에 실패했습니다. 다시 시도해 주세요"
    monkeypatch.undo()
    assert room_a(client)["count"] == 0
